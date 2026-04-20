import { useState, useEffect } from "react"
import { api } from "../api"
import { Card, SectionTitle, Btn, Tag, Empty, Loading, Stat } from "../components/ui"

export default function MonitorPage() {
  const [accounts, setAccounts] = useState([])
  const [selected, setSelected] = useState(null)
  const [history, setHistory] = useState([])
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.getAccounts().then((data) => {
      setAccounts(data)
      if (data.length > 0) setSelected(data[0].id)
      setLoading(false)
    })
    api.getAlerts().then(setAlerts)
  }, [])

  useEffect(() => {
    if (!selected) return
    api.balanceHistory(selected, 30).then(setHistory)
  }, [selected])

  const selectedAcct = accounts.find((a) => a.id === selected)
  const lastBalance = history[history.length - 1]
  const isLow = lastBalance && selectedAcct &&
    lastBalance.balance < selectedAcct.balance_threshold

  const unreadAlerts = alerts.filter((a) => !a.is_read)

  const markRead = async (id) => {
    await api.markAlertRead(id)
    setAlerts((prev) => prev.map((a) => a.id === id ? { ...a, is_read: true } : a))
  }

  const markAll = async () => {
    await api.markAllRead()
    setAlerts((prev) => prev.map((a) => ({ ...a, is_read: true })))
  }

  if (loading) return <Loading />

  return (
    <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", gap: 16, alignItems: "start" }}>
      {/* 左：账户选择列表 */}
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginBottom: 4, fontWeight: 500 }}>
          选择账户
        </div>
        {accounts.map((a) => (
          <div key={a.id}
            onClick={() => setSelected(a.id)}
            style={{
              padding: "10px 14px", borderRadius: 8, cursor: "pointer", fontSize: 13,
              background: selected === a.id ? "var(--color-background-primary)" : "transparent",
              border: selected === a.id
                ? "1px solid var(--color-border-secondary)"
                : "1px solid transparent",
              color: "var(--color-text-primary)",
            }}>
            <div style={{ fontWeight: selected === a.id ? 500 : 400 }}>{a.name}</div>
            <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginTop: 2 }}>
              警戒线 ¥{a.balance_threshold}
            </div>
          </div>
        ))}
      </div>

      {/* 右：图表和告警 */}
      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        {selectedAcct && (
          <Card>
            <SectionTitle action={
              <Btn size="sm" variant="ghost"
                onClick={() => api.startScrape(selected, ["balance"])
                  .then(() => api.balanceHistory(selected, 30).then(setHistory))}>
                刷新余额
              </Btn>
            }>
              {selectedAcct.name} · 余额走势
            </SectionTitle>

            {/* 统计数字 */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 16, marginBottom: 24 }}>
              <Stat
                label="当前余额"
                value={lastBalance ? `¥${lastBalance.balance.toFixed(2)}` : "—"}
                warn={isLow}
              />
              <Stat
                label="余额警戒线"
                value={`¥${selectedAcct.balance_threshold}`}
              />
              <Stat
                label="今日消耗"
                value={lastBalance?.daily_cost != null ? `¥${lastBalance.daily_cost.toFixed(2)}` : "—"}
              />
              <Stat
                label="状态"
                value={isLow ? "⚠ 余额不足" : "正常"}
                warn={isLow}
              />
            </div>

            {/* 简易折线图（SVG） */}
            {history.length > 1 ? (
              <BalanceChart history={history} threshold={selectedAcct.balance_threshold} />
            ) : (
              <Empty text="暂无余额历史，请先执行抓取" />
            )}
          </Card>
        )}

        {/* 告警历史 */}
        <Card>
          <SectionTitle action={
            unreadAlerts.length > 0
              ? <Btn size="sm" variant="ghost" onClick={markAll}>全部标记已读</Btn>
              : null
          }>
            告警记录
            {unreadAlerts.length > 0 && (
              <span style={{ marginLeft: 8, fontSize: 11, background: "#FEE2E2", color: "#991B1B",
                padding: "2px 7px", borderRadius: 10 }}>{unreadAlerts.length} 条未读</span>
            )}
          </SectionTitle>

          {alerts.length === 0 && <Empty text="暂无告警记录" />}
          {alerts.slice(0, 20).map((a) => (
            <div key={a.id} style={{
              display: "flex", justifyContent: "space-between", alignItems: "center",
              padding: "10px 0", borderBottom: "1px solid var(--color-border-tertiary)",
              opacity: a.is_read ? 0.5 : 1,
            }}>
              <div>
                <div style={{ fontSize: 13, color: "var(--color-text-primary)", marginBottom: 2 }}>
                  {!a.is_read && (
                    <span style={{ display: "inline-block", width: 6, height: 6, borderRadius: "50%",
                      background: "#EF4444", marginRight: 6, verticalAlign: "middle" }} />
                  )}
                  {a.message}
                </div>
                <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>
                  {new Date(a.created_at).toLocaleString("zh-CN")}
                </div>
              </div>
              {!a.is_read && (
                <Btn size="sm" variant="ghost" onClick={() => markRead(a.id)}>已读</Btn>
              )}
            </div>
          ))}
        </Card>
      </div>
    </div>
  )
}

// 简易 SVG 折线图
function BalanceChart({ history, threshold }) {
  const W = 600, H = 160, PAD = { t: 12, r: 20, b: 28, l: 52 }
  const inner = { w: W - PAD.l - PAD.r, h: H - PAD.t - PAD.b }

  const values = history.map((r) => r.balance)
  const minV = Math.min(...values, threshold) * 0.9
  const maxV = Math.max(...values, threshold) * 1.1
  const range = maxV - minV || 1

  const toX = (i) => PAD.l + (i / (history.length - 1)) * inner.w
  const toY = (v) => PAD.t + inner.h - ((v - minV) / range) * inner.h

  const pts = history.map((r, i) => `${toX(i).toFixed(1)},${toY(r.balance).toFixed(1)}`).join(" ")
  const thY = toY(threshold).toFixed(1)

  return (
    <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{ display: "block" }}>
      {/* 警戒线 */}
      <line x1={PAD.l} y1={thY} x2={W - PAD.r} y2={thY}
        stroke="#EF4444" strokeWidth={1} strokeDasharray="4 3" />
      <text x={PAD.l - 4} y={thY} textAnchor="end" fontSize={10}
        fill="#EF4444" dominantBaseline="central">警戒</text>

      {/* 余额折线 */}
      <polyline points={pts} fill="none" stroke="var(--color-text-primary)" strokeWidth={1.5} strokeLinejoin="round" />

      {/* 数据点 */}
      {history.map((r, i) => (
        <circle key={i} cx={toX(i)} cy={toY(r.balance)} r={3}
          fill={r.balance < threshold ? "#EF4444" : "var(--color-text-primary)"} />
      ))}

      {/* X轴时间标签（每5个取一个） */}
      {history.map((r, i) => {
        if (i % 5 !== 0 && i !== history.length - 1) return null
        const d = new Date(r.recorded_at)
        const label = `${d.getMonth()+1}/${d.getDate()} ${d.getHours()}:${String(d.getMinutes()).padStart(2,"0")}`
        return (
          <text key={i} x={toX(i)} y={H - 4} textAnchor="middle"
            fontSize={9} fill="var(--color-text-tertiary)">{label}</text>
        )
      })}

      {/* Y轴余额标签 */}
      {[minV, (minV + maxV) / 2, maxV].map((v, i) => (
        <text key={i} x={PAD.l - 4} y={toY(v)} textAnchor="end"
          fontSize={10} fill="var(--color-text-tertiary)" dominantBaseline="central">
          {v >= 1000 ? `${(v / 1000).toFixed(1)}k` : v.toFixed(0)}
        </text>
      ))}
    </svg>
  )
}
