import { useState, useEffect } from "react"
import { api } from "../api"
import {
  Card, SectionTitle, Btn, Tag, Modal,
  Field, Input, Textarea, Empty, Loading,
} from "../components/ui"

const EMPTY_FORM = {
  name: "", platform: "juguang", client_type: "ecommerce",
  username: "", password: "",
  balance_threshold: 500,
  notes: "",
  competitor_keywords: "",
  // 商消
  roi_target: "", roi_floor: "",
  // 客资
  cost_per_lead_target: "", cost_per_lead_ceiling: "", daily_budget: "",
  // 种草
  cpm_target: "", cpc_target: "", interaction_cost_target: "",
}

const CLIENT_TYPE_LABEL = {
  ecommerce: "商消",
  lead: "客资",
  seeding: "种草",
}

const PLATFORM_LABEL = {
  juguang: "聚光",
  qianfan: "千帆",
}

export default function AccountsPage() {
  const [accounts, setAccounts] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editTarget, setEditTarget] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [scraping, setScraping] = useState({})
  const [error, setError] = useState("")

  const load = async () => {
    try {
      const data = await api.getAccounts()
      setAccounts(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    const timer = setInterval(load, 30000)
    return () => clearInterval(timer)
  }, [])

  const openCreate = () => {
    setEditTarget(null)
    setForm(EMPTY_FORM)
    setError("")
    setModalOpen(true)
  }

  const openEdit = (acct) => {
    setEditTarget(acct)
    setForm({
      name: acct.name, platform: acct.platform,
      client_type: acct.client_type,
      username: acct.username, password: "",
      balance_threshold: acct.balance_threshold,
      notes: acct.notes ?? "",
      competitor_keywords: (acct.competitor_keywords || []).join("，"),
      roi_target: acct.roi_target ?? "",
      roi_floor: acct.roi_floor ?? "",
      cost_per_lead_target: acct.cost_per_lead_target ?? "",
      cost_per_lead_ceiling: acct.cost_per_lead_ceiling ?? "",
      daily_budget: acct.daily_budget ?? "",
      cpm_target: acct.cpm_target ?? "",
      cpc_target: acct.cpc_target ?? "",
      interaction_cost_target: acct.interaction_cost_target ?? "",
    })
    setError("")
    setModalOpen(true)
  }

  const save = async () => {
    if (!form.name || !form.username) {
      setError("账户名和账号为必填项")
      return
    }
    setSaving(true)
    setError("")
    try {
      const kws = form.competitor_keywords
        ? form.competitor_keywords.split(/[，,、\n]/).map(s => s.trim()).filter(Boolean)
        : []
      const payload = {
        name: form.name,
        platform: form.platform,
        client_type: form.client_type,
        username: form.username,
        balance_threshold: Number(form.balance_threshold),
        notes: form.notes || null,
        competitor_keywords: kws.length ? kws : null,
        roi_target: form.roi_target ? Number(form.roi_target) : null,
        roi_floor: form.roi_floor ? Number(form.roi_floor) : null,
        cost_per_lead_target: form.cost_per_lead_target ? Number(form.cost_per_lead_target) : null,
        cost_per_lead_ceiling: form.cost_per_lead_ceiling ? Number(form.cost_per_lead_ceiling) : null,
        daily_budget: form.daily_budget ? Number(form.daily_budget) : null,
        cpm_target: form.cpm_target ? Number(form.cpm_target) : null,
        cpc_target: form.cpc_target ? Number(form.cpc_target) : null,
        interaction_cost_target: form.interaction_cost_target ? Number(form.interaction_cost_target) : null,
      }
      if (editTarget) {
        if (form.password) payload.password = form.password
        await api.updateAccount(editTarget.id, payload)
      } else {
        if (!form.password) { setError("密码为必填项"); setSaving(false); return }
        payload.password = form.password
        await api.createAccount(payload)
      }
      setModalOpen(false)
      load()
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (acct) => {
    if (!window.confirm(`确认删除账户「${acct.name}」？此操作不可恢复。`)) return
    try {
      await api.deleteAccount(acct.id)
      load()
    } catch (e) {
      alert(e.message)
    }
  }

  const handleScrape = async (acct, tasks) => {
    setScraping(s => ({ ...s, [acct.id]: true }))
    try {
      await api.startScrape(acct.id, tasks)
    } catch (e) {
      alert(e.message)
    } finally {
      setTimeout(() => setScraping(s => ({ ...s, [acct.id]: false })), 3000)
    }
  }

  const f = (k) => (v) => setForm(p => ({ ...p, [k]: v }))

  return (
    <div>
      <SectionTitle action={<Btn onClick={openCreate}>+ 添加账户</Btn>}>
        全部账户
      </SectionTitle>

      {loading && <Loading />}
      {!loading && accounts.length === 0 && <Empty text="还没有账户，点击右上角添加" />}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(320px,1fr))", gap: 14 }}>
        {accounts.map(acct => (
          <AccountCard key={acct.id} acct={acct}
            scraping={!!scraping[acct.id]}
            onEdit={() => openEdit(acct)}
            onDelete={() => handleDelete(acct)}
            onScrape={tasks => handleScrape(acct, tasks)} />
        ))}
      </div>

      <Modal open={modalOpen} onClose={() => {}} closeOnOverlay={false}
        title={editTarget ? `编辑：${editTarget.name}` : "添加账户"} width={540}>

        {error && (
          <div style={{
            background: "#FEE2E2", color: "#991B1B",
            padding: "8px 12px", borderRadius: 8, fontSize: 13, marginBottom: 16
          }}>{error}</div>
        )}

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0 12px" }}>

          <div style={{ gridColumn: "1/-1" }}>
            <Field label="账户名称">
              <Input value={form.name} onChange={f("name")} placeholder="如：品牌A聚光账户" />
            </Field>
          </div>

          <Field label="平台">
            <select value={form.platform} onChange={e => f("platform")(e.target.value)}
              style={selectStyle}>
              <option value="juguang">聚光</option>
              <option value="qianfan">千帆</option>
            </select>
          </Field>

          <Field label="客户类型">
            <select value={form.client_type} onChange={e => f("client_type")(e.target.value)}
              style={selectStyle}>
              <option value="ecommerce">商消（ROI）</option>
              <option value="lead">客资（开口成本）</option>
              <option value="seeding">种草（CPM/互动）</option>
            </select>
          </Field>

          <Field label="登录账号">
            <Input value={form.username} onChange={f("username")} placeholder="手机号/邮箱" />
          </Field>

          <Field label={editTarget ? "密码（不改留空）" : "登录密码"}>
            <Input value={form.password} onChange={f("password")} type="password" placeholder="••••••••" />
          </Field>

          <div style={{ gridColumn: "1/-1" }}>
            <Field label="余额警戒线（元）">
              <Input value={form.balance_threshold} onChange={f("balance_threshold")} type="number" />
            </Field>
          </div>

          {/* 商消专属 */}
          {form.client_type === "ecommerce" && <>
            <Field label="ROI目标">
              <Input value={form.roi_target} onChange={f("roi_target")} type="number" placeholder="如：2.8" />
            </Field>
            <Field label="ROI最低容忍线">
              <Input value={form.roi_floor} onChange={f("roi_floor")} type="number" placeholder="如：2.0" />
            </Field>
          </>}

          {/* 客资专属 */}
          {form.client_type === "lead" && <>
            <Field label="开口成本目标（元）">
              <Input value={form.cost_per_lead_target} onChange={f("cost_per_lead_target")} type="number" placeholder="如：80" />
            </Field>
            <Field label="开口成本上限（元）">
              <Input value={form.cost_per_lead_ceiling} onChange={f("cost_per_lead_ceiling")} type="number" placeholder="如：120" />
            </Field>
            <div style={{ gridColumn: "1/-1" }}>
              <Field label="日预算（元）">
                <Input value={form.daily_budget} onChange={f("daily_budget")} type="number" placeholder="如：500" />
              </Field>
            </div>
          </>}

          {/* 种草专属 */}
          {form.client_type === "seeding" && <>
            <Field label="CPM目标（元/千次）">
              <Input value={form.cpm_target} onChange={f("cpm_target")} type="number" placeholder="如：15" />
            </Field>
            <Field label="CPC目标（元）">
              <Input value={form.cpc_target} onChange={f("cpc_target")} type="number" placeholder="如：2" />
            </Field>
            <div style={{ gridColumn: "1/-1" }}>
              <Field label="互动成本目标（元）">
                <Input value={form.interaction_cost_target} onChange={f("interaction_cost_target")} type="number" placeholder="如：3" />
              </Field>
            </div>
          </>}

          <div style={{ gridColumn: "1/-1" }}>
            <Field label="竞品关键词（逗号分隔）" hint="用于自动抓取竞品笔记">
              <Input value={form.competitor_keywords} onChange={f("competitor_keywords")}
                placeholder="如：蓝牙音箱,K歌音响,无线音箱" />
            </Field>
          </div>

          <div style={{ gridColumn: "1/-1" }}>
            <Field label="账户背景/注意事项" hint="品类、客单价、目标人群、特殊要求——AI分析时会用到">
              <Textarea value={form.notes} onChange={f("notes")} rows={3}
                placeholder="如：主推K歌音响，客单价300-600，目标用户25-45岁，ROI目标2.8，近期老计划在衰退..." />
            </Field>
          </div>
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 8 }}>
          <Btn variant="ghost" onClick={() => setModalOpen(false)}>取消</Btn>
          <Btn onClick={save} loading={saving}>{editTarget ? "保存" : "创建"}</Btn>
        </div>
      </Modal>
    </div>
  )
}

const selectStyle = {
  width: "100%", padding: "8px 12px", fontSize: 13,
  background: "var(--color-background-secondary)",
  border: "1px solid var(--color-border-secondary)",
  borderRadius: 8, color: "var(--color-text-primary)",
}

function AccountCard({ acct, scraping, onEdit, onDelete, onScrape }) {
  const [expanded, setExpanded] = useState(false)

  const typeColor = {
    ecommerce: { bg: "#D1FAE5", color: "#065F46" },
    lead: { bg: "#DBEAFE", color: "#1E40AF" },
    seeding: { bg: "#EDE9FE", color: "#5B21B6" },
  }[acct.client_type] || { bg: "#F3F4F6", color: "#374151" }

  return (
    <Card>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
        <div>
          <div style={{ fontWeight: 500, fontSize: 14, marginBottom: 6 }}>{acct.name}</div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            <span style={{ fontSize: 11, fontWeight: 500, padding: "2px 8px", borderRadius: 6,
              background: typeColor.bg, color: typeColor.color }}>
              {CLIENT_TYPE_LABEL[acct.client_type] || acct.client_type}
            </span>
            <Tag label={PLATFORM_LABEL[acct.platform] || acct.platform} type="active" />
            <span style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>{acct.username}</span>
          </div>
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <Btn size="sm" variant="ghost" onClick={onEdit}>编辑</Btn>
          <Btn size="sm" variant="danger" onClick={onDelete}>删除</Btn>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 10, marginBottom: 14 }}>
        <div>
          <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>警戒线</div>
          <div style={{ fontSize: 15, fontWeight: 500 }}>¥{acct.balance_threshold}</div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>
            {acct.client_type === "ecommerce" ? "ROI目标" :
             acct.client_type === "lead" ? "开口成本" : "CPM目标"}
          </div>
          <div style={{ fontSize: 15, fontWeight: 500 }}>
            {acct.client_type === "ecommerce" ? (acct.roi_target ?? "—") :
             acct.client_type === "lead" ? (acct.cost_per_lead_target ? `¥${acct.cost_per_lead_target}` : "—") :
             (acct.cpm_target ? `¥${acct.cpm_target}` : "—")}
          </div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>日预算</div>
          <div style={{ fontSize: 15, fontWeight: 500 }}>
            {acct.daily_budget ? `¥${acct.daily_budget}` : "不限"}
          </div>
        </div>
      </div>

      {acct.notes && (
        <div onClick={() => setExpanded(x => !x)} style={{
          fontSize: 11, color: "var(--color-text-secondary)", marginBottom: 12,
          background: "var(--color-background-secondary)", padding: "6px 10px",
          borderRadius: 6, lineHeight: 1.6, cursor: "pointer",
          maxHeight: expanded ? "none" : 40, overflow: "hidden",
        }}>{acct.notes}</div>
      )}

      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
        <Btn size="sm" loading={scraping} onClick={() => onScrape(["balance", "notes", "plans"])}>
          全量抓取
        </Btn>
        <Btn size="sm" variant="ghost" onClick={() => onScrape(["balance"])}>仅余额</Btn>
        <Btn size="sm" variant="ghost" onClick={() => onScrape(["notes"])}>仅笔记</Btn>
        <Btn size="sm" variant="ghost" onClick={() => onScrape(["plans"])}>仅计划</Btn>
      </div>
    </Card>
  )
}
