// ── Card ─────────────────────────────────────────────────────────────────────
export function Card({ children, style = {} }) {
  return (
    <div style={{
      background: "var(--color-background-primary)",
      border: "1px solid var(--color-border-tertiary)",
      borderRadius: 12, padding: 20, ...style,
    }}>
      {children}
    </div>
  )
}

// ── Section title ─────────────────────────────────────────────────────────────
export function SectionTitle({ children, action }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
      <h2 style={{ fontSize: 15, fontWeight: 500, margin: 0, color: "var(--color-text-primary)" }}>
        {children}
      </h2>
      {action}
    </div>
  )
}

// ── Button ────────────────────────────────────────────────────────────────────
export function Btn({ children, onClick, variant = "primary", size = "md",
  disabled = false, loading = false, style = {} }) {
  const base = {
    display: "inline-flex", alignItems: "center", gap: 6,
    border: "none", borderRadius: 8, cursor: disabled || loading ? "not-allowed" : "pointer",
    fontWeight: 500, transition: "opacity 0.15s", opacity: disabled || loading ? 0.5 : 1,
    ...style,
  }
  const sizes = { sm: { padding: "5px 12px", fontSize: 12 }, md: { padding: "8px 16px", fontSize: 13 } }
  const variants = {
    primary: { background: "var(--color-text-primary)", color: "var(--color-background-primary)" },
    ghost: { background: "transparent", color: "var(--color-text-secondary)",
      border: "1px solid var(--color-border-secondary)" },
    danger: { background: "#FEE2E2", color: "#991B1B" },
  }
  return (
    <button onClick={disabled || loading ? undefined : onClick}
      style={{ ...base, ...sizes[size], ...variants[variant] }}>
      {loading ? "处理中..." : children}
    </button>
  )
}

// ── Badge / Tag ───────────────────────────────────────────────────────────────
const TAG_STYLES = {
  active:   { bg: "#D1FAE5", color: "#065F46" },
  paused:   { bg: "#FEF3C7", color: "#92400E" },
  ended:    { bg: "#F3F4F6", color: "#6B7280" },
  error:    { bg: "#FEE2E2", color: "#991B1B" },
  pending:  { bg: "#EDE9FE", color: "#5B21B6" },
  done:     { bg: "#D1FAE5", color: "#065F46" },
  running:  { bg: "#DBEAFE", color: "#1E40AF" },
  image:    { bg: "#F3F4F6", color: "#374151" },
  video:    { bg: "#EDE9FE", color: "#5B21B6" },
}
export function Tag({ label, type = "active" }) {
  const s = TAG_STYLES[type] || TAG_STYLES.active
  return (
    <span style={{
      display: "inline-block", padding: "2px 8px", borderRadius: 6,
      fontSize: 11, fontWeight: 500, background: s.bg, color: s.color,
    }}>{label}</span>
  )
}

// ── Stat block ────────────────────────────────────────────────────────────────
export function Stat({ label, value, sub, warn = false }) {
  return (
    <div>
      <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginBottom: 2 }}>{label}</div>
      <div style={{
        fontSize: 20, fontWeight: 500,
        color: warn ? "#EF4444" : "var(--color-text-primary)",
      }}>{value ?? "—"}</div>
      {sub && <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginTop: 1 }}>{sub}</div>}
    </div>
  )
}

// ── Empty state ───────────────────────────────────────────────────────────────
export function Empty({ text = "暂无数据" }) {
  return (
    <div style={{
      textAlign: "center", padding: "48px 0",
      color: "var(--color-text-tertiary)", fontSize: 13,
    }}>{text}</div>
  )
}

// ── Loading spinner ───────────────────────────────────────────────────────────
export function Loading() {
  return (
    <div style={{ textAlign: "center", padding: "48px 0", color: "var(--color-text-tertiary)", fontSize: 13 }}>
      加载中...
    </div>
  )
}

// ── Simple table ──────────────────────────────────────────────────────────────
export function Table({ cols, rows, onRow }) {
  return (
    <div style={{ overflowX: "auto" }}>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
        <thead>
          <tr>
            {cols.map((c) => (
              <th key={c.key} style={{
                textAlign: "left", padding: "8px 12px", fontSize: 11,
                color: "var(--color-text-tertiary)", fontWeight: 500,
                borderBottom: "1px solid var(--color-border-tertiary)",
              }}>{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}
              onClick={onRow ? () => onRow(row) : undefined}
              style={{
                cursor: onRow ? "pointer" : "default",
                borderBottom: "1px solid var(--color-border-tertiary)",
              }}
              onMouseEnter={(e) => onRow && (e.currentTarget.style.background = "var(--color-background-secondary)")}
              onMouseLeave={(e) => onRow && (e.currentTarget.style.background = "transparent")}
            >
              {cols.map((c) => (
                <td key={c.key} style={{ padding: "10px 12px", color: "var(--color-text-primary)" }}>
                  {c.render ? c.render(row[c.key], row) : (row[c.key] ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// ── Modal ─────────────────────────────────────────────────────────────────────
export function Modal({ open, onClose, title, children, width = 480, closeOnOverlay = true }) {
  if (!open) return null
  return (
    <div style={{
      position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)",
      display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000,
    }} onClick={closeOnOverlay ? onClose : undefined}>
      <div style={{
        background: "#ffffff",
        borderRadius: 14, padding: 24, width, maxWidth: "90vw",
        boxShadow: "0 8px 32px rgba(0,0,0,0.3)",
        color: "#1a1a1a",
      }} onClick={(e) => e.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 20 }}>
          <h3 style={{ margin: 0, fontSize: 15, fontWeight: 500 }}>{title}</h3>
          <button onClick={onClose} style={{ background: "none", border: "none", cursor: "pointer",
            fontSize: 18, color: "var(--color-text-tertiary)" }}>×</button>
        </div>
        {children}
      </div>
    </div>
  )
}

// ── Form field ────────────────────────────────────────────────────────────────
export function Field({ label, children, hint }) {
  return (
    <div style={{ marginBottom: 16 }}>
      <label style={{ display: "block", fontSize: 12, color: "var(--color-text-secondary)",
        marginBottom: 6, fontWeight: 500 }}>{label}</label>
      {children}
      {hint && <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", marginTop: 4 }}>{hint}</div>}
    </div>
  )
}

export function Input({ value, onChange, placeholder, type = "text", style = {} }) {
  return (
    <input type={type} value={value} onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      style={{
        width: "100%", padding: "8px 12px", fontSize: 13,
        background: "var(--color-background-secondary)",
        border: "1px solid var(--color-border-secondary)",
        borderRadius: 8, color: "var(--color-text-primary)",
        outline: "none", boxSizing: "border-box", ...style,
      }} />
  )
}

export function Textarea({ value, onChange, placeholder, rows = 4 }) {
  return (
    <textarea value={value} onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder} rows={rows}
      style={{
        width: "100%", padding: "8px 12px", fontSize: 13,
        background: "var(--color-background-secondary)",
        border: "1px solid var(--color-border-secondary)",
        borderRadius: 8, color: "var(--color-text-primary)",
        outline: "none", resize: "vertical", boxSizing: "border-box",
        fontFamily: "inherit",
      }} />
  )
}
