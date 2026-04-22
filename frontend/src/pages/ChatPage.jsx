import { useState, useEffect, useRef } from "react"
import { api } from "../api"
import { Loading } from "../components/ui"

const ANALYSIS_PROMPTS = {
  ecommerce: ["分析当前账户ROI下滑的原因","哪些计划值得加大投放","笔记质量分析和优化建议","竞品对比，我们差在哪里","新计划搭建思路"],
  lead: ["开口成本为什么上涨了","哪个计划人群最精准","关键词还缺哪些高意向词","分析私信转化率低的原因","新计划搭建思路"],
  seeding: ["CPM超标的原因分析","给我一个出价调整方案","哪些笔记跑得好，为什么","本轮投放复盘总结","下一轮投放建议"],
}

const BASE = "http://127.0.0.1:8000"
const OLLAMA = "http://127.0.0.1:11434"

async function apiPost(path, body) {
  const r = await fetch(`${BASE}/api${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
  return r.json()
}
async function apiGet(path) {
  const r = await fetch(`${BASE}/api${path}`)
  return r.json()
}
async function apiDel(path) {
  await fetch(`${BASE}/api${path}`, { method: "DELETE" })
}

export default function ChatPage() {
  const [accounts, setAccounts] = useState([])
  const [selected, setSelected] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const [loadingHistory, setLoadingHistory] = useState(false)
  const [accountData, setAccountData] = useState({})
  const [loadingAccounts, setLoadingAccounts] = useState(true)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    api.getAccounts().then(data => {
      setAccounts(data)
      if (data.length > 0) setSelected(data[0].id)
      setLoadingAccounts(false)
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    loadHistory(selected)
    loadAccountData(selected)
  }, [selected])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, loading])

  const loadHistory = async (accountId) => {
    setLoadingHistory(true)
    setMessages([])
    try {
      const data = await apiGet(`/chat/history/${accountId}?limit=100`)
      setMessages(Array.isArray(data) ? data : [])
    } catch { setMessages([]) }
    finally { setLoadingHistory(false) }
  }

  const loadAccountData = async (accountId) => {
    if (accountData[accountId]) return
    try {
      const [notes, plans] = await Promise.all([
        api.getNotes(accountId, 20).catch(() => []),
        api.getPlans(accountId).catch(() => []),
      ])
      setAccountData(prev => ({ ...prev, [accountId]: { notes, plans } }))
    } catch {}
  }

  const currentAccount = accounts.find(a => a.id === selected)
  const currentData = accountData[selected]
  const quickPrompts = ANALYSIS_PROMPTS[currentAccount?.client_type] || ANALYSIS_PROMPTS.ecommerce

  const buildSystemContext = (account, data) => {
    if (!account) return ""
    const typeLabel = { ecommerce: "商消", lead: "客资", seeding: "种草" }[account.client_type] || ""
    const platformLabel = { juguang: "聚光", qianfan: "千帆" }[account.platform] || ""
    let ctx = `你是一名专业的小红书投流优化师，正在服务「${account.name}」账户。\n账户信息：\n- 平台：${platformLabel} | 类型：${typeLabel}\n- 余额警戒线：¥${account.balance_threshold}\n- 账户背景：${account.notes || "无"}\n`
    if (account.client_type === "ecommerce") ctx += `- ROI目标：${account.roi_target || "未设置"} | ROI容忍线：${account.roi_floor || "未设置"}\n`
    else if (account.client_type === "lead") ctx += `- 开口成本目标：¥${account.cost_per_lead_target || "未设置"} | 日预算：¥${account.daily_budget || "未设置"}\n`
    else if (account.client_type === "seeding") ctx += `- CPM目标：¥${account.cpm_target || "未设置"} | CPC目标：¥${account.cpc_target || "未设置"}\n`
    if (data?.plans?.length > 0) {
      const active = data.plans.filter(p => p.status === "active").slice(0, 8)
      if (active.length > 0) {
        ctx += `\n当前投放计划（${active.length}个）：\n`
        active.forEach(p => { ctx += `- ${p.plan_name}｜消耗¥${p.spend?.toFixed(0)||0}｜ROI:${p.roi||"—"}｜开口:${p.leads||0}｜开口成本:${p.cost_per_lead?"¥"+p.cost_per_lead.toFixed(2):"—"}\n` })
      }
    }
    if (data?.notes?.length > 0) {
      ctx += `\n近期笔记（${data.notes.length}条）：\n`
      data.notes.slice(0, 6).forEach(n => { ctx += `- ${n.title||n.note_id||"未命名"}｜消耗¥${n.spend?.toFixed(0)||0}｜CTR:${n.ctr||"—"}%｜ROI:${n.roi||"—"}\n` })
    }
    ctx += `\n请用中文回答，结合账户数据给出具体可操作建议，简洁直接。`
    return ctx
  }

  const sendMessage = async (text) => {
    if (!text.trim() || loading || !selected) return
    setInput("")
    const userMsg = { role: "user", content: text, time: new Date().toLocaleTimeString("zh-CN") }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)
    apiPost("/chat/message", { account_id: selected, role: "user", content: text }).catch(() => {})
    try {
      const systemCtx = buildSystemContext(currentAccount, currentData)
      const recentMsgs = [...messages.slice(-8), userMsg].map(m => ({ role: m.role, content: m.content }))
      const response = await fetch(`${OLLAMA}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model: "gemma3:4b", messages: [{ role: "system", content: systemCtx }, ...recentMsgs], stream: false, options: { temperature: 0.3, num_predict: 1500 } })
      })
      if (!response.ok) throw new Error(`Ollama错误 ${response.status}`)
      const data = await response.json()
      const aiContent = data.message?.content || "没有收到回复"
      const aiMsg = { role: "assistant", content: aiContent, time: new Date().toLocaleTimeString("zh-CN") }
      setMessages(prev => [...prev, aiMsg])
      apiPost("/chat/message", { account_id: selected, role: "assistant", content: aiContent }).catch(() => {})
    } catch (e) {
      setMessages(prev => [...prev, { role: "assistant", content: `连接失败：${e.message}\n\n请确认Ollama正在运行`, time: new Date().toLocaleTimeString("zh-CN"), isError: true }])
    } finally {
      setLoading(false)
      setTimeout(() => inputRef.current?.focus(), 100)
    }
  }

  const clearChat = async () => {
    if (!window.confirm("确认清空此账户的对话记录？")) return
    await apiDel(`/chat/history/${selected}`)
    setMessages([])
  }

  if (loadingAccounts) return <Loading />

  return (
    <div style={{ display: "flex", height: "calc(100vh - 48px)" }}>
      {/* 左侧账户列表 */}
      <div style={{ width: 200, flexShrink: 0, borderRight: "1px solid var(--color-border-tertiary)", display: "flex", flexDirection: "column", background: "var(--color-background-primary)" }}>
        <div style={{ padding: "12px 16px 8px", fontSize: 11, fontWeight: 500, color: "var(--color-text-tertiary)" }}>选择账户</div>
        <div style={{ flex: 1, overflowY: "auto" }}>
          {accounts.map(a => {
            const typeColor = { ecommerce: "#065F46", lead: "#1E40AF", seeding: "#5B21B6" }[a.client_type] || "#374151"
            return (
              <div key={a.id} onClick={() => setSelected(a.id)} style={{ padding: "10px 16px", cursor: "pointer", borderBottom: "1px solid var(--color-border-tertiary)", background: selected === a.id ? "var(--color-background-secondary)" : "transparent", borderLeft: selected === a.id ? `3px solid ${typeColor}` : "3px solid transparent" }}>
                <div style={{ fontSize: 13, fontWeight: selected === a.id ? 500 : 400, color: "var(--color-text-primary)", marginBottom: 2 }}>{a.name}</div>
                <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>
                  {{ juguang: "聚光", qianfan: "千帆" }[a.platform]} · {{ ecommerce: "商消", lead: "客资", seeding: "种草" }[a.client_type]}
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* 右侧聊天区 */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {currentAccount && (
          <div style={{ padding: "12px 20px", borderBottom: "1px solid var(--color-border-tertiary)", background: "var(--color-background-primary)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div>
              <span style={{ fontWeight: 500, fontSize: 14 }}>{currentAccount.name}</span>
              <span style={{ fontSize: 12, color: "var(--color-text-tertiary)", marginLeft: 12 }}>
                {currentData?.plans?.length || 0}个计划 · {currentData?.notes?.length || 0}条笔记
              </span>
            </div>
            <button onClick={clearChat} style={{ fontSize: 12, color: "var(--color-text-tertiary)", background: "none", border: "1px solid var(--color-border-secondary)", borderRadius: 6, padding: "4px 10px", cursor: "pointer" }}>清空对话</button>
          </div>
        )}

        <div style={{ flex: 1, overflowY: "auto", padding: "20px" }}>
          {loadingHistory && <div style={{ textAlign: "center", padding: 20, color: "var(--color-text-tertiary)", fontSize: 13 }}>加载历史记录...</div>}

          {!loadingHistory && messages.length === 0 && currentAccount && (
            <div style={{ textAlign: "center", padding: "40px 20px" }}>
              <div style={{ fontSize: 15, fontWeight: 500, marginBottom: 8 }}>你好！我是「{currentAccount.name}」的专属投流顾问</div>
              <div style={{ fontSize: 13, color: "var(--color-text-tertiary)", marginBottom: 24 }}>
                {currentData ? `已加载 ${currentData.plans?.length||0} 个计划、${currentData.notes?.length||0} 条笔记` : "正在加载账户数据..."}
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
                {quickPrompts.map((p, i) => (
                  <button key={i} onClick={() => sendMessage(p)} style={{ fontSize: 12, padding: "8px 14px", borderRadius: 20, border: "1px solid var(--color-border-secondary)", background: "var(--color-background-secondary)", color: "var(--color-text-secondary)", cursor: "pointer" }}>{p}</button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} style={{ display: "flex", flexDirection: msg.role === "user" ? "row-reverse" : "row", marginBottom: 16, gap: 10 }}>
              <div style={{ width: 32, height: 32, borderRadius: "50%", flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 13, fontWeight: 500, background: msg.role === "user" ? "#1E40AF" : "#065F46", color: "#fff" }}>
                {msg.role === "user" ? "我" : "AI"}
              </div>
              <div style={{ maxWidth: "75%" }}>
                <div style={{ padding: "10px 14px", borderRadius: 12, background: msg.role === "user" ? "#1E40AF" : msg.isError ? "#FEE2E2" : "var(--color-background-primary)", color: msg.role === "user" ? "#fff" : msg.isError ? "#991B1B" : "var(--color-text-primary)", border: msg.role === "assistant" ? "1px solid var(--color-border-tertiary)" : "none", fontSize: 13, lineHeight: 1.7, whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
                  {msg.content}
                </div>
                <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginTop: 4, textAlign: msg.role === "user" ? "right" : "left" }}>{msg.time}</div>
              </div>
            </div>
          ))}

          {loading && (
            <div style={{ display: "flex", gap: 10, marginBottom: 16 }}>
              <div style={{ width: 32, height: 32, borderRadius: "50%", background: "#065F46", color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 13 }}>AI</div>
              <div style={{ padding: "14px 18px", borderRadius: 12, background: "var(--color-background-primary)", border: "1px solid var(--color-border-tertiary)", display: "flex", alignItems: "center", gap: 6 }}>
                <span style={{ fontSize: 12, color: "var(--color-text-tertiary)", marginRight: 4 }}>思考中</span>
                {[0,1,2].map(i => <div key={i} style={{ width: 7, height: 7, borderRadius: "50%", background: "#065F46", opacity: 0.7, animation: `bounce 1.2s ${i*0.2}s ease-in-out infinite` }} />)}
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {messages.length > 0 && !loading && (
          <div style={{ padding: "8px 20px", borderTop: "1px solid var(--color-border-tertiary)", display: "flex", gap: 6, flexWrap: "wrap", background: "var(--color-background-primary)" }}>
            {quickPrompts.slice(0, 3).map((p, i) => (
              <button key={i} onClick={() => sendMessage(p)} style={{ fontSize: 11, padding: "4px 10px", borderRadius: 12, border: "1px solid var(--color-border-secondary)", background: "transparent", color: "var(--color-text-tertiary)", cursor: "pointer" }}>{p}</button>
            ))}
          </div>
        )}

        <div style={{ padding: "12px 20px", borderTop: "1px solid var(--color-border-tertiary)", background: "var(--color-background-primary)", display: "flex", gap: 10, alignItems: "flex-end" }}>
          <textarea ref={inputRef} value={input} onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(input) } }}
            placeholder="问我任何投流问题，Enter发送，Shift+Enter换行..." rows={2} disabled={loading}
            style={{ flex: 1, padding: "10px 14px", fontSize: 13, border: "1px solid var(--color-border-secondary)", borderRadius: 10, resize: "none", outline: "none", background: loading ? "var(--color-background-tertiary)" : "var(--color-background-secondary)", color: "var(--color-text-primary)", fontFamily: "inherit", lineHeight: 1.6 }} />
          <button onClick={() => sendMessage(input)} disabled={!input.trim() || loading}
            style={{ padding: "10px 20px", borderRadius: 10, border: "none", background: !input.trim() || loading ? "var(--color-border-secondary)" : "#1E40AF", color: "#fff", fontSize: 13, fontWeight: 500, cursor: !input.trim() || loading ? "not-allowed" : "pointer", flexShrink: 0 }}>
            {loading ? "..." : "发送"}
          </button>
        </div>
      </div>
      <style>{`@keyframes bounce { 0%,60%,100%{transform:translateY(0);opacity:.7} 30%{transform:translateY(-6px);opacity:1} }`}</style>
    </div>
  )
}
