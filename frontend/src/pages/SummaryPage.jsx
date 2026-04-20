import { useState, useEffect, useRef } from "react"
import { api } from "../api"
import { Card, SectionTitle, Btn, Tag, Empty, Loading, Modal } from "../components/ui"

function MdRender({ text }) {
  if (!text) return null
  return (
    <div style={{ fontSize: 13, lineHeight: 1.9, color: "var(--color-text-primary)", whiteSpace: "pre-wrap" }}>
      {text}
    </div>
  )
}

const ANALYSIS_TYPES = [
  { key: "keyword_summary", label: "关键词总结", desc: "分析投放关键词覆盖、缺失高意向词、用户搜索路径" },
  { key: "audience_summary", label: "人群倾向", desc: "总结目标人群画像、高转化人群特征、优化建议" },
  { key: "note_optimize", label: "笔记优化", desc: "封面、视频、标题、整体投放策略" },
  { key: "plan_optimize", label: "计划优化", desc: "出价、人群、关键词、预算分配" },
]

export default function SummaryPage() {
  const [accounts, setAccounts] = useState([])
  const [selected, setSelected] = useState(null)
  const [analyses, setAnalyses] = useState({}) // { type: [analysis] }
  const [requesting, setRequesting] = useState({})
  const [reportModal, setReportModal] = useState(null)
  const pollRefs = useRef({})

  useEffect(() => {
    api.getAccounts().then((data) => {
      setAccounts(data)
      if (data.length > 0) setSelected(data[0].id)
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    loadAllAnalyses(selected)
  }, [selected])

  const loadAllAnalyses = async (id) => {
    const data = await api.listAnalyses(id, 50)
    const grouped = {}
    for (const t of ANALYSIS_TYPES) {
      grouped[t.key] = data.filter((a) => a.analysis_type === t.key)
    }
    setAnalyses(grouped)
  }

  const requestAnalysis = async (type) => {
    setRequesting((r) => ({ ...r, [type]: true }))
    try {
      await api.requestAnalysis(selected, type)
      clearInterval(pollRefs.current[type])
      pollRefs.current[type] = setInterval(async () => {
        const data = await api.listAnalyses(selected, 50)
        const grouped = {}
        for (const t of ANALYSIS_TYPES) {
          grouped[t.key] = data.filter((a) => a.analysis_type === t.key)
        }
        setAnalyses(grouped)
        const latest = grouped[type]?.[0]
        if (latest?.status === "done") {
          clearInterval(pollRefs.current[type])
          setRequesting((r) => ({ ...r, [type]: false }))
        }
      }, 5000)
    } catch (e) {
      alert(e.message)
      setRequesting((r) => ({ ...r, [type]: false }))
    }
  }

  useEffect(() => () => Object.values(pollRefs.current).forEach(clearInterval), [])

  const selectedAcct = accounts.find((a) => a.id === selected)

  return (
    <div style={{ display: "grid", gridTemplateColumns: "180px 1fr", gap: 16 }}>
      {/* 账户选择 */}
      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginBottom: 4, fontWeight: 500 }}>账户</div>
        {accounts.map((a) => (
          <div key={a.id} onClick={() => setSelected(a.id)}
            style={{
              padding: "9px 12px", borderRadius: 8, cursor: "pointer", fontSize: 13,
              background: selected === a.id ? "var(--color-background-primary)" : "transparent",
              border: selected === a.id ? "1px solid var(--color-border-secondary)" : "1px solid transparent",
            }}>
            {a.name}
          </div>
        ))}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        {/* 账户背景信息 */}
        {selectedAcct?.notes && (
          <Card style={{ padding: "14px 20px" }}>
            <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginBottom: 6, fontWeight: 500 }}>
              账户背景
            </div>
            <div style={{ fontSize: 13, color: "var(--color-text-secondary)", lineHeight: 1.7 }}>
              {selectedAcct.notes}
            </div>
            <div style={{ display: "flex", gap: 16, marginTop: 10 }}>
              {selectedAcct.cost_target && (
                <span style={{ fontSize: 12, color: "var(--color-text-tertiary)" }}>
                  客资成本目标 ¥{selectedAcct.cost_target}
                </span>
              )}
              {selectedAcct.roi_target && (
                <span style={{ fontSize: 12, color: "var(--color-text-tertiary)" }}>
                  ROI目标 {selectedAcct.roi_target}
                </span>
              )}
            </div>
          </Card>
        )}

        {/* 4种分析卡片 */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
          {ANALYSIS_TYPES.map((t) => {
            const list = analyses[t.key] || []
            const latest = list[0]
            const isReq = requesting[t.key]
            const isPending = latest?.status === "pending"

            return (
              <Card key={t.key}>
                <div style={{ marginBottom: 10 }}>
                  <div style={{ fontWeight: 500, fontSize: 14, marginBottom: 4 }}>{t.label}</div>
                  <div style={{ fontSize: 12, color: "var(--color-text-tertiary)", lineHeight: 1.5 }}>{t.desc}</div>
                </div>

                {latest && (
                  <div style={{ marginBottom: 10 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <Tag
                        label={latest.status === "done" ? "已完成" : latest.status === "pending" ? "等待中" : "处理中"}
                        type={latest.status === "done" ? "done" : latest.status === "pending" ? "pending" : "running"}
                      />
                      <span style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>
                        {new Date(latest.created_at).toLocaleString("zh-CN")}
                      </span>
                    </div>

                    {latest.status === "done" && latest.result && (
                      <div style={{
                        marginTop: 10, fontSize: 12, color: "var(--color-text-secondary)",
                        lineHeight: 1.6, maxHeight: 80, overflow: "hidden",
                        position: "relative",
                      }}>
                        {latest.result.slice(0, 200)}...
                        <div style={{
                          position: "absolute", bottom: 0, left: 0, right: 0, height: 32,
                          background: "linear-gradient(transparent, var(--color-background-primary))",
                        }} />
                      </div>
                    )}
                  </div>
                )}

                <div style={{ display: "flex", gap: 8, marginTop: 4 }}>
                  {latest?.status === "done" && (
                    <Btn size="sm" variant="ghost" onClick={() => setReportModal(latest)}>
                      查看完整报告
                    </Btn>
                  )}
                  <Btn size="sm" loading={isReq || isPending}
                    variant={latest?.status === "done" ? "ghost" : "primary"}
                    onClick={() => requestAnalysis(t.key)}>
                    {isReq || isPending ? "分析中..." : latest ? "重新分析" : "开始分析"}
                  </Btn>
                </div>
              </Card>
            )
          })}
        </div>

        {/* 历史分析列表 */}
        {Object.values(analyses).flat().length > 0 && (
          <Card>
            <SectionTitle>所有分析历史</SectionTitle>
            {Object.values(analyses).flat()
              .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
              .slice(0, 20)
              .map((a) => (
                <div key={a.id} style={{
                  display: "flex", justifyContent: "space-between", alignItems: "center",
                  padding: "8px 0", borderBottom: "1px solid var(--color-border-tertiary)",
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <Tag label={ANALYSIS_TYPES.find((t) => t.key === a.analysis_type)?.label || a.analysis_type}
                      type="active" />
                    <Tag label={a.status === "done" ? "完成" : a.status === "pending" ? "等待" : "处理中"}
                      type={a.status} />
                    <span style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>
                      {new Date(a.created_at).toLocaleString("zh-CN")}
                    </span>
                  </div>
                  {a.status === "done" && (
                    <Btn size="sm" variant="ghost" onClick={() => setReportModal(a)}>查看</Btn>
                  )}
                </div>
              ))}
          </Card>
        )}
      </div>

      {/* 报告全文弹窗 */}
      <Modal open={!!reportModal} onClose={() => setReportModal(null)}
        title={`${ANALYSIS_TYPES.find((t) => t.key === reportModal?.analysis_type)?.label || ""} 分析报告`}
        width={720}>
        <div style={{ maxHeight: "70vh", overflowY: "auto", paddingRight: 4 }}>
          <MdRender text={reportModal?.result} />
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 16 }}>
          <Btn size="sm" variant="ghost" onClick={() => {
            navigator.clipboard.writeText(reportModal?.result || "")
          }}>复制</Btn>
          <Btn size="sm" variant="ghost" onClick={() => {
            const blob = new Blob([reportModal?.result || ""], { type: "text/markdown" })
            const a = document.createElement("a")
            a.href = URL.createObjectURL(blob)
            a.download = `分析报告_${new Date().toLocaleDateString("zh-CN")}.md`
            a.click()
          }}>导出 .md</Btn>
        </div>
      </Modal>
    </div>
  )
}
