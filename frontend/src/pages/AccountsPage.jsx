import { useState, useEffect } from "react"
import { api } from "../api"
import {
  Card, SectionTitle, Btn, Tag, Modal,
  Field, Input, Textarea, Empty, Loading,
} from "../components/ui"

const EMPTY_FORM = {
  name: "", platform: "juguang", username: "", password: "",
  balance_threshold: 500, cost_target: "", roi_target: "", notes: "",
}

export default function AccountsPage() {
  const [accounts, setAccounts] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editTarget, setEditTarget] = useState(null) // null = 新建
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [scraping, setScraping] = useState({}) // { account_id: bool }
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

  useEffect(() => { load() }, [])

  const openCreate = () => {
    setEditTarget(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  const openEdit = (acct) => {
    setEditTarget(acct)
    setForm({
      name: acct.name, platform: acct.platform,
      username: acct.username, password: "",
      balance_threshold: acct.balance_threshold,
      cost_target: acct.cost_target ?? "",
      roi_target: acct.roi_target ?? "",
      notes: acct.notes ?? "",
    })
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
      const payload = {
        ...form,
        cost_target: form.cost_target ? Number(form.cost_target) : null,
        roi_target: form.roi_target ? Number(form.roi_target) : null,
        balance_threshold: Number(form.balance_threshold),
      }
      if (editTarget) {
        if (!payload.password) delete payload.password
        await api.updateAccount(editTarget.id, payload)
      } else {
        if (!form.password) { setError("密码为必填项"); return }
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

  const handleScrape = async (acct, tasks) => {
    setScraping((s) => ({ ...s, [acct.id]: true }))
    try {
      await api.startScrape(acct.id, tasks)
    } catch (e) {
      alert(e.message)
    } finally {
      setTimeout(() => setScraping((s) => ({ ...s, [acct.id]: false })), 3000)
    }
  }

  const f = (k) => (v) => setForm((p) => ({ ...p, [k]: v }))

  return (
    <div>
      <SectionTitle action={<Btn onClick={openCreate}>+ 添加账户</Btn>}>
        全部账户
      </SectionTitle>

      {loading && <Loading />}
      {!loading && accounts.length === 0 && (
        <Empty text="还没有账户，点击右上角添加" />
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(320px,1fr))", gap: 14 }}>
        {accounts.map((acct) => (
          <AccountCard
            key={acct.id}
            acct={acct}
            scraping={!!scraping[acct.id]}
            onEdit={() => openEdit(acct)}
            onScrape={(tasks) => handleScrape(acct, tasks)}
          />
        ))}
      </div>

      {/* 新建/编辑弹窗 */}
      <Modal open={modalOpen} onClose={() => setModalOpen(false)}
        title={editTarget ? `编辑账户：${editTarget.name}` : "添加账户"} width={520}>

        {error && (
          <div style={{ background: "#FEE2E2", color: "#991B1B", padding: "8px 12px",
            borderRadius: 8, fontSize: 13, marginBottom: 16 }}>{error}</div>
        )}

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 0 }}>
          <div style={{ gridColumn: "1/-1" }}>
            <Field label="账户名称（备注）">
              <Input value={form.name} onChange={f("name")} placeholder="如：品牌A聚光投流" />
            </Field>
          </div>

          <Field label="平台">
            <select value={form.platform} onChange={(e) => f("platform")(e.target.value)}
              style={{ width: "100%", padding: "8px 12px", fontSize: 13,
                background: "var(--color-background-secondary)",
                border: "1px solid var(--color-border-secondary)",
                borderRadius: 8, color: "var(--color-text-primary)" }}>
              <option value="juguang">聚光平台</option>
              <option value="pugongying">蒲公英</option>
            </select>
          </Field>

          <div style={{ paddingLeft: 12 }}>
            <Field label="登录账号">
              <Input value={form.username} onChange={f("username")} placeholder="手机号 / 邮箱" />
            </Field>
          </div>

          <div style={{ gridColumn: "1/-1" }}>
            <Field label={editTarget ? "登录密码（不修改则留空）" : "登录密码"}>
              <Input value={form.password} onChange={f("password")} type="password" placeholder="••••••••" />
            </Field>
          </div>

          <Field label="余额警戒线（元）">
            <Input value={form.balance_threshold} onChange={f("balance_threshold")} type="number" placeholder="500" />
          </Field>

          <div style={{ paddingLeft: 12 }}>
            <Field label="客资成本目标（元，选填）">
              <Input value={form.cost_target} onChange={f("cost_target")} type="number" placeholder="如：80" />
            </Field>
          </div>

          <Field label="ROI目标（选填）">
            <Input value={form.roi_target} onChange={f("roi_target")} type="number" placeholder="如：3.5" />
          </Field>

          <div style={{ gridColumn: "1/-1" }}>
            <Field label="账户特点 / 注意事项" hint="这段描述会作为AI分析的背景信息">
              <Textarea value={form.notes} onChange={f("notes")}
                placeholder="如：主推女装，客单价300-500，目标人群18-30岁女性，近期ROI偏低需控成本..." rows={3} />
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

function AccountCard({ acct, scraping, onEdit, onScrape }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <Card style={{ position: "relative" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
        <div>
          <div style={{ fontWeight: 500, fontSize: 14, marginBottom: 4 }}>{acct.name}</div>
          <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
            <Tag label={acct.platform === "juguang" ? "聚光" : "蒲公英"} type="active" />
            <span style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>{acct.username}</span>
          </div>
        </div>
        <Btn size="sm" variant="ghost" onClick={onEdit}>编辑</Btn>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 10, marginBottom: 14 }}>
        <div>
          <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>警戒线</div>
          <div style={{ fontSize: 15, fontWeight: 500 }}>¥{acct.balance_threshold}</div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>成本目标</div>
          <div style={{ fontSize: 15, fontWeight: 500 }}>{acct.cost_target ? `¥${acct.cost_target}` : "—"}</div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--color-text-tertiary)" }}>ROI目标</div>
          <div style={{ fontSize: 15, fontWeight: 500 }}>{acct.roi_target ?? "—"}</div>
        </div>
      </div>

      {acct.notes && (
        <div style={{ fontSize: 11, color: "var(--color-text-secondary)", marginBottom: 12,
          background: "var(--color-background-secondary)", padding: "6px 10px", borderRadius: 6,
          lineHeight: 1.6,
          maxHeight: expanded ? "none" : 40, overflow: "hidden",
          cursor: "pointer" }}
          onClick={() => setExpanded((x) => !x)}>
          {acct.notes}
        </div>
      )}

      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
        <Btn size="sm" loading={scraping}
          onClick={() => onScrape(["balance", "notes", "plans"])}>
          全量抓取
        </Btn>
        <Btn size="sm" variant="ghost" onClick={() => onScrape(["balance"])}>仅余额</Btn>
        <Btn size="sm" variant="ghost" onClick={() => onScrape(["notes"])}>仅笔记</Btn>
        <Btn size="sm" variant="ghost" onClick={() => onScrape(["plans"])}>仅计划</Btn>
      </div>
    </Card>
  )
}
