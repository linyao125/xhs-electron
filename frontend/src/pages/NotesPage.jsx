import { useState, useEffect, useRef } from "react"
import { api } from "../api"
import { Card, SectionTitle, Btn, Tag, Table, Empty, Loading, Modal } from "../components/ui"

// 简易 Markdown 渲染（粗体、标题、列表）
function MdRender({ text }) {
  if (!text) return null
  const lines = text.split("\n")
  return (
    <div style={{ fontSize: 13, lineHeight: 1.8, color: "var(--color-text-primary)" }}>
      {lines.map((line, i) => {
        if (line.startsWith("### ")) return <h4 key={i} style={{ margin: "12px 0 4px", fontSize: 13, fontWeight: 500 }}>{line.slice(4)}</h4>
        if (line.startsWith("## ")) return <h3 key={i} style={{ margin: "16px 0 6px", fontSize: 14, fontWeight: 500 }}>{line.slice(3)}</h3>
        if (line.startsWith("# ")) return <h2 key={i} style={{ margin: "16px 0 8px", fontSize: 15, fontWeight: 500 }}>{line.slice(2)}</h2>
        if (line.startsWith("- ") || line.startsWith("* ")) {
          return <div key={i} style={{ paddingLeft: 16, position: "relative" }}>
            <span style={{ position: "absolute", left: 4 }}>·</span>
            {line.slice(2)}
          </div>
        }
        if (/^\d+\. /.test(line)) {
          const [num, ...rest] = line.split(". ")
          return <div key={i} style={{ paddingLeft: 20, position: "relative" }}>
            <span style={{ position: "absolute", left: 4, color: "var(--color-text-tertiary)" }}>{num}.</span>
            {rest.join(". ")}
          </div>
        }
        if (line.trim() === "") return <div key={i} style={{ height: 8 }} />
        return <div key={i}>{line.replace(/\*\*(.*?)\*\*/g, (_, m) => m)}</div>
      })}
    </div>
  )
}

const NOTE_COLS = [
  { key: "title", label: "笔记标题", render: (v) => (
    <div style={{ maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{v || "—"}</div>
  )},
  { key: "note_type", label: "类型", render: (v) => v ? <Tag label={v === "video" ? "视频" : "图文"} type={v} /> : "—" },
  { key: "status", label: "状态", render: (v) => <Tag label={v || "—"} type={v === "active" ? "active" : "paused"} /> },
  { key: "spend", label: "消耗(¥)", render: (v) => v?.toFixed(2) ?? "—" },
  { key: "views", label: "展示量", render: (v) => v ? v.toLocaleString() : "—" },
  { key: "ctr", label: "点击率", render: (v) => v != null ? `${v.toFixed(2)}%` : "—" },
  { key: "leads", label: "客资数" },
  { key: "cost_per_lead", label: "客资成本(¥)", render: (v, row) => {
    const warn = v != null && row.cost_target && v > row.cost_target
    return <span style={{ color: warn ? "#EF4444" : "inherit", fontWeight: warn ? 500 : 400 }}>
      {v != null ? `¥${v.toFixed(2)}` : "—"}
    </span>
  }},
]

export default function NotesPage() {
  const [accounts, setAccounts] = useState([])
  const [selected, setSelected] = useState(null)
  const [notes, setNotes] = useState([])
  const [analyses, setAnalyses] = useState([])
  const [loadingNotes, setLoadingNotes] = useState(false)
  const [requesting, setRequesting] = useState(false)
  const [reportModal, setReportModal] = useState(null) // analysis object
  const pollRef = useRef(null)

  useEffect(() => {
    api.getAccounts().then((data) => {
      setAccounts(data)
      if (data.length > 0) setSelected(data[0].id)
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    setLoadingNotes(true)
    api.getNotes(selected).then((data) => {
      setNotes(data)
      setLoadingNotes(false)
    }).catch(() => setLoadingNotes(false))
    loadAnalyses(selected)
  }, [selected])

  const loadAnalyses = async (accountId) => {
    const data = await api.listAnalyses(accountId)
    setAnalyses(data.filter((a) => a.analysis_type === "note_optimize"))
  }

  const requestAnalysis = async () => {
    if (!selected) return
    setRequesting(true)
    try {
      await api.requestAnalysis(selected, "note_optimize")
      // 轮询直到done
      pollRef.current = setInterval(async () => {
        const data = await api.listAnalyses(selected)
        const filtered = data.filter((a) => a.analysis_type === "note_optimize")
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

  return (
    <div style={{ display: "grid", gridTemplateColumns: "180px 1fr", gap: 16 }}>
      {/* 账户列表 */}
      <AccountPicker accounts={accounts} selected={selected} onSelect={setSelected} />

      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        {/* 操作区 */}
        <Card style={{ padding: "14px 20px" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div>
              <span style={{ fontSize: 14, fontWeight: 500 }}>
                {selectedAcct?.name ?? "请选择账户"}
              </span>
              <span style={{ fontSize: 12, color: "var(--color-text-tertiary)", marginLeft: 10 }}>
                共 {notes.length} 条笔记
              </span>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              {latestAnalysis?.status === "done" && (
                <Btn size="sm" variant="ghost" onClick={() => setReportModal(latestAnalysis)}>
                  查看最新分析
                </Btn>
              )}
              <Btn size="sm" loading={requesting || latestAnalysis?.status === "pending"}
                onClick={requestAnalysis}>
                {requesting || latestAnalysis?.status === "pending" ? "AI分析中..." : "AI优化分析"}
              </Btn>
            </div>
          </div>
          {(requesting || latestAnalysis?.status === "pending") && (
            <div style={{ marginTop: 10, fontSize: 12, color: "var(--color-text-tertiary)" }}>
              分析任务已提交，等待本地AI处理（需保持本地客户端运行）...
            </div>
          )}
        </Card>

        {/* 笔记数据表格 */}
        <Card style={{ padding: 0, overflow: "hidden" }}>
          <div style={{ padding: "16px 20px 0" }}>
            <SectionTitle>笔记投放数据</SectionTitle>
          </div>
          {loadingNotes ? <Loading /> : notes.length === 0 ? (
            <Empty text="暂无笔记数据，请先抓取" />
          ) : (
            <Table cols={NOTE_COLS} rows={notes} />
          )}
        </Card>

        {/* 分析历史 */}
        {analyses.length > 0 && (
          <Card>
            <SectionTitle>分析历史</SectionTitle>
            {analyses.map((a) => (
              <div key={a.id} style={{
                display: "flex", justifyContent: "space-between", alignItems: "center",
                padding: "8px 0", borderBottom: "1px solid var(--color-border-tertiary)",
              }}>
                <div>
                  <Tag label={a.status === "done" ? "完成" : a.status === "pending" ? "等待" : "处理中"}
                    type={a.status === "done" ? "done" : a.status === "pending" ? "pending" : "running"} />
                  <span style={{ fontSize: 12, color: "var(--color-text-tertiary)", marginLeft: 10 }}>
                    {new Date(a.created_at).toLocaleString("zh-CN")}
                  </span>
                </div>
                {a.status === "done" && (
                  <Btn size="sm" variant="ghost" onClick={() => setReportModal(a)}>查看报告</Btn>
                )}
              </div>
            ))}
          </Card>
        )}
      </div>

      {/* 分析报告弹窗 */}
      <Modal open={!!reportModal} onClose={() => setReportModal(null)}
        title="笔记优化分析报告" width={680}>
        <div style={{ maxHeight: "65vh", overflowY: "auto", paddingRight: 4 }}>
          <MdRender text={reportModal?.result} />
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 16 }}>
          <Btn size="sm" variant="ghost" onClick={() => {
            const blob = new Blob([reportModal?.result || ""], { type: "text/markdown" })
            const a = document.createElement("a")
            a.href = URL.createObjectURL(blob)
            a.download = `笔记分析_${new Date().toLocaleDateString("zh-CN")}.md`
            a.click()
          }}>导出 .md</Btn>
        </div>
      </Modal>
    </div>
  )
}

function AccountPicker({ accounts, selected, onSelect }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
      <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginBottom: 4, fontWeight: 500 }}>账户</div>
      {accounts.map((a) => (
        <div key={a.id} onClick={() => onSelect(a.id)}
          style={{
            padding: "9px 12px", borderRadius: 8, cursor: "pointer", fontSize: 13,
            background: selected === a.id ? "var(--color-background-primary)" : "transparent",
            border: selected === a.id ? "1px solid var(--color-border-secondary)" : "1px solid transparent",
          }}>
          {a.name}
        </div>
      ))}
    </div>
  )
}
