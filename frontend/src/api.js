const BASE = "/api"

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || "请求失败")
  }
  return res.json()
}

// ── 账户 ──────────────────────────────────────────────────────────────────────
export const api = {
  // 账户管理
  getAccounts: () => request("/accounts/"),
  createAccount: (data) => request("/accounts/", { method: "POST", body: JSON.stringify(data) }),
  updateAccount: (id, data) => request(`/accounts/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteAccount: (id) => request(`/accounts/${id}`, { method: "DELETE" }),

  // 抓取
  startScrape: (account_id, tasks) =>
    request("/scrape/start", { method: "POST", body: JSON.stringify({ account_id, tasks }) }),
  scrapeStatus: (account_id) => request(`/scrape/status/${account_id}`),
  balanceHistory: (account_id, limit = 30) =>
    request(`/scrape/balance-history/${account_id}?limit=${limit}`),

  // 笔记
  getNotes: (account_id, limit = 50) =>
    request(`/notes/${account_id}?limit=${limit}`),

  // 计划
  getPlans: (account_id) => request(`/plans/${account_id}`),

  // AI 分析
  requestAnalysis: (account_id, analysis_type, target_id = null) =>
    request("/analysis/request", {
      method: "POST",
      body: JSON.stringify({ account_id, analysis_type, target_id }),
    }),
  listAnalyses: (account_id, limit = 20) =>
    request(`/analysis/list/${account_id}?limit=${limit}`),

  // 告警
  getAlerts: (unread_only = false) =>
    request(`/alerts/?unread_only=${unread_only}`),
  markAlertRead: (id) => request(`/alerts/read/${id}`, { method: "POST" }),
  markAllRead: () => request("/alerts/read-all", { method: "POST" }),

  // 截屏
  screenshot: (account_id, target) =>
    fetch(`${BASE}/scrape/screenshot`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_id, target }),
    }).then((r) => r.blob()),
}
