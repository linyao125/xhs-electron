import { useEffect, useState } from "react"

const ALERT_COLORS = {
  low_balance: { bg: "#FEF3C7", border: "#F59E0B", text: "#92400E", label: "余额告警" },
  high_cost: { bg: "#FEE2E2", border: "#EF4444", text: "#991B1B", label: "成本告警" },
  low_roi: { bg: "#FEE2E2", border: "#EF4444", text: "#991B1B", label: "ROI告警" },
}

export default function AlertToast({ alert, onDismiss }) {
  const [visible, setVisible] = useState(false)
  const style = ALERT_COLORS[alert.alert_type] || ALERT_COLORS.low_balance

  useEffect(() => {
    // 入场动画
    requestAnimationFrame(() => setVisible(true))
    // 30秒自动消失
    const t = setTimeout(() => {
      setVisible(false)
      setTimeout(onDismiss, 300)
    }, 30000)
    return () => clearTimeout(t)
  }, [])

  return (
    <div style={{
      width: 320, padding: "14px 16px",
      background: style.bg,
      border: `1px solid ${style.border}`,
      borderRadius: 10,
      boxShadow: "0 4px 16px rgba(0,0,0,0.12)",
      transform: visible ? "translateX(0)" : "translateX(340px)",
      opacity: visible ? 1 : 0,
      transition: "transform 0.3s ease, opacity 0.3s ease",
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <div style={{ fontSize: 11, fontWeight: 500, color: style.border, marginBottom: 4 }}>
            {style.label}
          </div>
          <div style={{ fontSize: 13, color: style.text, lineHeight: 1.5 }}>
            {alert.message}
          </div>
          <div style={{ fontSize: 11, color: style.border, marginTop: 6 }}>
            当前：¥{alert.current_value?.toFixed(2)} · 警戒线：¥{alert.threshold_value?.toFixed(2)}
          </div>
        </div>
        <button onClick={onDismiss} style={{
          background: "none", border: "none", cursor: "pointer",
          color: style.text, fontSize: 16, padding: "0 0 0 8px", opacity: 0.6,
        }}>×</button>
      </div>
    </div>
  )
}
