import { useState, useEffect, useRef } from "react"
import { api } from "../api"
import { Card, SectionTitle, Btn, Tag, Table, Empty, Loading, Modal } from "../components/ui"

function MdRender({ text }) {
  if (!text) return null
  return (
    <div style={{ fontSize: 13, lineHeight: 1.8, color: "var(--color-text-primary)", whiteSpace: "pre-wrap" }}>
      {text}
    </div>
  )
}

const PLAN_COLS = [
  { key: "plan_name", label: "计划名称", render: (v) => (
    <div style={{ maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{v || "—"}</div>
  )},
  { key: "status", label: "状态", render: (v) => (
    <Tag label={v === "active" ? "投放中" : v === "paused" ? "暂停" : v || "—"}
      type={v === "active" ? "active" : v === "paused" ? "paused" : "ended"} />
  )},
  { key: "budget", label: "日预算(¥)", render: (v) => v?.toFixed(0) ?? "—" },
  { key: "spend", label: "消耗(¥)", render: (v) => v?.toFixed(2) ?? "—" },
  { key: "leads", label: "客资数" },
  { key: "cost_per_lead", label: "客资成本(¥)", render: (v) => v != null ? `¥${v.toFixed(2)}` : "—" },
  { key: "roi", label: "ROI", render: (v) => v != null ? v.toFixed(2) : "—" },
  { key: "bid_type", label: "出价方式" },
  { key: "bid_price", label: "出价(¥)", render: (v) => v?.toFixed(2) ?? "—" },
]

export default function PlansPage() {
  const [accounts, setAccounts] = useState([])
  const [selected, setSelected] = useState(null)
  const [plans, setPlans] = useState([])
  const [analyses, setAnalyses] = useState([])
  const [loading, setLoading] = useState(false)
  const [requesting, setRequesting] = useState(false)
  const [reportModal, setReportModal] = useState(null)
  const [detailModal, setDetailModal] = useState(null)
  const pollRef = useRef(null)

  useEffect(() => {
    api.getAccounts().then((data) => {
      setAccounts(data)
      if (data.length > 0) setSelected(data[0].id)
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    setLoading(true)
    api.getPlans(selected).then((data) => {
      setPlans(data)
      setLoading(false)
    }).catch(() => setLoading(false))
    loadAnalyses(selected)
  }, [selected])

  const loadAnalyses = async (id) => {
    const data = await api.listAnalyses(id)
    setAnalyses(data.filter((a) => a.analysis_type === "plan_optimize"))
  }

  const requestAnalysis = async () => {
    setRequesting(true)
    try {
      await api.requestAnalysis(selected, "plan_optimize")
      pollRef.current = setInterval(async () => {
        const data = await api.listAnalyses(selected)
        const filtered = data.filter((a) => a.analysis_type === "plan_optimize")
        setAnalyses(filtered)
        if (filtered[0]?.status === "done") {
          clearInterval(pollRef.current)
          setRequesting(false)
        }
      }, 5000)
    } catch (e) {
      alert(e.message)
      setRequesting(false)
    }
  }

  useEffect(() => () => clearInterval(pollRef.current), [])

  const selectedAcct = accounts.find((a) => a.id === selected)
  const latestAnalysis = analyses[0]
  const activeCount = plans.filter((p) => p.status === "active").length
  const totalSpend = plans.reduce((s, p) => s + (p.spend || 0), 0)
  const totalLeads = plans.reduce((s, p) => s + (p.leads || 0), 0)

  return (
    <div style={{ display: "grid", gridTemplateColumns: "180px 1fr", gap: 16 }}>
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
        {/* 头部操作 */}
        <Card style={{ padding: "14px 20px" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div>
              <span style={{ fontSize: 14, fontWeight: 500 }}>{selectedAcct?.name ?? "请选择账户"}</span>
              <span style={{ fontSize: 12, color: "var(--color-text-tertiary)", marginLeft: 10 }}>
                {activeCount} 个计划投放中 · 共 {plans.length} 个
              </span>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              {latestAnalysis?.status === "done" && (
                <Btn size="sm" variant="ghost" onClick={() => setReportModal(latestAnalysis)}>查看分析</Btn>
              )}
              <Btn size="sm" loading={requesting || latestAnalysis?.status === "pending"}
                onClick={requestAnalysis}>
                {requesting || latestAnalysis?.status === "pending" ? "AI分析中..." : "AI优化分析"}
              </Btn>
            </div>
          </div>
        </Card>

        {/* 汇总数字 */}
        {plans.length > 0 && (
          <Card>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 16 }}>
              {[
                { label: "投放中计划", value: activeCount },
                { label: "总消耗", value: `¥${totalSpend.toFixed(2)}` },
                { label: "总客资", value: totalLeads },
                { label: "综合客资成本", value: totalLeads > 0 ? `¥${(totalSpend / totalLeads).toFixed(2)}` : "—",
                  warn: selectedAcct?.cost_target && totalLeads > 0 &&
                    (totalSpend / totalLeads) > selectedAcct.cost_target },
              ].map((s) => (
                <div key={s.label}>
                  <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginBottom: 2 }}>{s.label}</div>
                  <div style={{ fontSize: 20, fontWeight: 500, color: s.warn ? "#EF4444" : "var(--color-text-primary)" }}>
                    {s.value}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* 计划表格 */}
        <Card style={{ padding: 0, overflow: "hidden" }}>
          <div style={{ padding: "16px 20px 0" }}>
            <SectionTitle>计划列表</SectionTitle>
          </div>
          {loading ? <Loading /> : plans.length === 0 ? (
            <Empty text="暂无计划数据，请先抓取" />
          ) : (
            <Table cols={PLAN_COLS} rows={plans} onRow={(row) => setDetailModal(row)} />
          )}
        </Card>
      </div>

      {/* 计划详情 */}
      <Modal open={!!detailModal} onClose={() => setDetailModal(null)}
        title={detailModal?.plan_name || "计划详情"} width={560}>
        {detailModal && (
          <div style={{ fontSize: 13, display: "flex", flexDirection: "column", gap: 12 }}>
            <Section label="投放人群">
              {detailModal.target_audiences
                ? <pre style={{ margin: 0, fontSize: 12, whiteSpace: "pre-wrap",
                    color: "var(--color-text-secondary)" }}>
                    {JSON.stringify(detailModal.target_audiences, null, 2)}
                  </pre>
                : "暂无数据"}
            </Section>
            <Section label="关键词">
              {detailModal.keywords?.length > 0
                ? <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                    {detailModal.keywords.map((kw, i) => (
                      <Tag key={i} label={kw} type="active" />
                    ))}
                  </div>
                : "暂无关键词"}
            </Section>
          </div>
        )}
      </Modal>

      {/* 分析报告 */}
      <Modal open={!!reportModal} onClose={() => setReportModal(null)}
        title="计划优化分析报告" width={680}>
        <div style={{ maxHeight: "65vh", overflowY: "auto" }}>
          <MdRender text={reportModal?.result} />
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 16 }}>
          <Btn size="sm" variant="ghost" onClick={() => {
            const blob = new Blob([reportModal?.result || ""], { type: "text/markdown" })
            const a = document.createElement("a")
            a.href = URL.createObjectURL(blob)
            a.download = `计划分析_${new Date().toLocaleDateString("zh-CN")}.md`
            a.click()
          }}>导出 .md</Btn>
        </div>
      </Modal>
    </div>
  )
}

function Section({ label, children }) {
  return (
    <div>
      <div style={{ fontSize: 11, fontWeight: 500, color: "var(--color-text-tertiary)",
        marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>{label}</div>
      {children}
    </div>
  )
}
