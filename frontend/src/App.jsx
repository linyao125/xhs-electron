import { useState, useEffect, useRef, useCallback } from "react"
import { Routes, Route, NavLink, useNavigate } from "react-router-dom"
import AccountsPage from "./pages/AccountsPage"
import MonitorPage from "./pages/MonitorPage"
import NotesPage from "./pages/NotesPage"
import PlansPage from "./pages/PlansPage"
import SummaryPage from "./pages/SummaryPage"
import AlertToast from "./components/AlertToast"

const NAV = [
  { to: "/", label: "账户总览", icon: "◈" },
  { to: "/monitor", label: "余额监控", icon: "◉" },
  { to: "/notes", label: "笔记分析", icon: "◧" },
  { to: "/plans", label: "计划优化", icon: "◫" },
  { to: "/summary", label: "汇总洞察", icon: "◈" },
]

export default function App() {
  const [alerts, setAlerts] = useState([])
  const wsRef = useRef(null)
  const reconnectTimer = useRef(null)

  const connectWS = useCallback(() => {
    const wsUrl = `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}/ws`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => {
      console.log("WS 已连接")
      // 心跳
      const ping = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send("ping")
      }, 30000)
      ws._pingInterval = ping
    }

    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data)
        if (msg.type === "alert") {
          setAlerts((prev) => [
            ...prev,
            { id: Date.now(), ...msg },
          ])
        }
      } catch {}
    }

    ws.onclose = () => {
      clearInterval(ws._pingInterval)
      // 5秒后重连
      reconnectTimer.current = setTimeout(connectWS, 5000)
    }
  }, [])

  useEffect(() => {
    connectWS()
    return () => {
      wsRef.current?.close()
      clearTimeout(reconnectTimer.current)
    }
  }, [connectWS])

  const dismissAlert = (id) => setAlerts((prev) => prev.filter((a) => a.id !== id))

  return (
    <div style={{ display: "flex", minHeight: "100vh", background: "var(--color-background-tertiary)" }}>
      {/* 左侧导航 */}
      <nav style={{
        width: 180, flexShrink: 0, background: "var(--color-background-primary)",
        borderRight: "1px solid var(--color-border-tertiary)",
        display: "flex", flexDirection: "column", padding: "24px 0",
      }}>
        <div style={{ padding: "0 20px 24px", fontSize: 14, fontWeight: 500, color: "var(--color-text-primary)" }}>
          投流助手
        </div>
        {NAV.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.to === "/"}
            style={({ isActive }) => ({
              display: "flex", alignItems: "center", gap: 10,
              padding: "10px 20px", fontSize: 13, textDecoration: "none",
              color: isActive ? "var(--color-text-primary)" : "var(--color-text-secondary)",
              background: isActive ? "var(--color-background-secondary)" : "transparent",
              borderLeft: isActive ? "2px solid var(--color-text-primary)" : "2px solid transparent",
            })}>
            <span>{n.icon}</span> {n.label}
          </NavLink>
        ))}
      </nav>

      {/* 主内容区 */}
      <main style={{ flex: 1, overflow: "auto", padding: 24 }}>
        <Routes>
          <Route path="/" element={<AccountsPage />} />
          <Route path="/monitor" element={<MonitorPage />} />
          <Route path="/notes" element={<NotesPage />} />
          <Route path="/plans" element={<PlansPage />} />
          <Route path="/summary" element={<SummaryPage />} />
        </Routes>
      </main>

      {/* 告警弹窗堆叠 */}
      <div style={{
        position: "fixed", top: 20, right: 20,
        display: "flex", flexDirection: "column", gap: 8, zIndex: 9999,
      }}>
        {alerts.map((a) => (
          <AlertToast key={a.id} alert={a} onDismiss={() => dismissAlert(a.id)} />
        ))}
      </div>
    </div>
  )
}
