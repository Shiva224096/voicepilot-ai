/* One configurable screen per FinOps agent: tabs of grounded data + approval-gated actions. */
import { useState } from 'react'
import { Col, DataList } from '../components/DataList'
import { ErrorBox, PageHeader, Spinner, StatusChip, Tabs } from '../components/ui'
import { api } from '../lib/api'
import { dateLabel, daysText, daysTone, inr } from '../lib/format'
import { useApp, useFetch } from '../lib/store'

type Action = { label: string; tool: string; args: any; domain: string; primary?: boolean }
type TabCfg = {
  key: string; label: string; path: string; cols: Col[]; summary?: (d: any) => string
  actions?: Action[]; rowAction?: { label: string; tool: string; args: (r: any) => any; domain: string }
  rows?: (d: any) => any[]
}

export function DomainPage({ title, sub, tabs }: { title: string; sub: string; tabs: TabCfg[] }) {
  const { route } = useApp()
  const [tab, setTab] = useState(route.query.get('tab') || tabs[0].key)
  const cfg = tabs.find((t) => t.key === tab) || tabs[0]
  return (
    <div>
      <PageHeader title={title} sub={sub} />
      <Tabs tabs={tabs.map((t) => ({ key: t.key, label: t.label }))} value={cfg.key} onChange={setTab} />
      <TabBody key={cfg.key} cfg={cfg} />
    </div>
  )
}

function TabBody({ cfg }: { cfg: TabCfg }) {
  const { data, error, loading, reload } = useFetch<any>(cfg.path)
  const { canApprove, canRead, toast, go, refreshPending, lang } = useApp()
  const [busy, setBusy] = useState<string | null>(null)
  const prepare = async (tool: string, args: any, label: string) => {
    setBusy(label)
    try {
      const r = await api('/actions/prepare', { body: { tool, args, lang } })
      if (r.error) toast(r.message || r.error, 'err')
      else { toast(r.already_pending ? 'Already waiting in Approvals' : 'Prepared — review it in Approvals'); refreshPending(); go('approvals') }
    } catch (e: any) { toast(e.message, 'err') } finally { setBusy(null) }
  }
  const rows = data ? (cfg.rows ? cfg.rows(data) : data.items || []) : []
  return (
    <div className="space-y-3">
      {data && cfg.summary && <div className="card p-4 text-sm"><span className="font-semibold">{cfg.summary(data)}</span>
        <span className="ml-1 text-xs text-slate-500">· as of {data.as_of_label || '—'} IST</span></div>}
      {cfg.actions && cfg.actions.some((a) => canRead(a.domain)) && (
        <div className="flex flex-wrap gap-2">
          {cfg.actions.map((a) => (
            <button key={a.label} className={a.primary ? 'btn-primary' : 'btn-ghost'} disabled={!!busy || !rows.length}
              onClick={() => prepare(a.tool, a.args, a.label)} title={canApprove(a.domain) ? '' : 'You can prepare; an authorised manager approves'}>
              {busy === a.label ? 'Preparing…' : a.label}
            </button>
          ))}
        </div>
      )}
      {loading && <Spinner />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && <DataList cols={cfg.cols} rows={rows} max={60}
        rowAction={cfg.rowAction ? (r) => (
          <button className="btn-ghost min-h-[36px] w-full px-3 text-xs md:w-auto" disabled={!!busy}
            onClick={() => prepare(cfg.rowAction!.tool, cfg.rowAction!.args(r), cfg.rowAction!.label + r.id)}>{cfg.rowAction!.label}</button>
        ) : undefined} />}
    </div>
  )
}

const dueCol = (key = 'days_left'): Col => ({ key, label: 'Due', render: (r) => <span className={`chip ${daysTone(r[key])}`}>{daysText(r[key])}</span> })

export const Compliance = () => (
  <DomainPage title="Compliance" sub="GST, TDS, PF/ESIC, Advance Tax, ROC, E-way bills, MSME, insurance & bank — FinCompliance Agent" tabs={[
    { key: 'due', label: 'Next 30 days', path: '/compliance?days=30', summary: (d) => `${d.count} open items, ${d.overdue} overdue`,
      cols: [{ key: 'title', label: 'Item', render: (r) => <><div>{r.title}</div>{r.reference && <div className="text-xs text-slate-500">{r.reference}</div>}</> },
        { key: 'due_label', label: 'Due date' }, dueCol(), { key: 'status', label: 'Status', render: (r) => <StatusChip status={r.status} /> },
        { key: 'assigned_to', label: 'Owner', hideOnMobile: true }, { key: 'penalty_note', label: 'Penalty if missed', hideOnMobile: true }],
      rowAction: { label: 'Remind CA / owner', tool: 'prepare_compliance_reminder', args: (r) => ({ item_id: r.id }), domain: 'compliance' } },
    { key: 'gst', label: 'GST calendar', path: '/compliance/gst?days=90', summary: (d) => `${d.count} GST returns in window`,
      cols: [{ key: 'title', label: 'Return' }, { key: 'due_label', label: 'Due date' }, dueCol(), { key: 'status', label: 'Status', render: (r) => <StatusChip status={r.status} /> }],
      rowAction: { label: 'Remind CA', tool: 'prepare_compliance_reminder', args: (r) => ({ item_id: r.id }), domain: 'compliance' } },
    { key: 'all', label: '90 days', path: '/compliance?days=90', summary: (d) => `${d.count} open items in 90 days`,
      cols: [{ key: 'title', label: 'Item' }, { key: 'type', label: 'Type' }, { key: 'due_label', label: 'Due date' }, dueCol()] },
  ]} />
)

export const Receivables = () => (
  <DomainPage title="Receivables & Credit" sub="AR ledger monitoring, overdue follow-ups, credit limit alerts — Receivables Agent" tabs={[
    ...[30, 60, 90].map((n) => ({
      key: `o${n}`, label: `> ${n} days`, path: `/ar/overdue?min_days=${n}`,
      summary: (d: any) => `${d.customer_count} customers · ${inr(d.total_overdue)} overdue beyond ${n} days`,
      cols: [{ key: 'customer', label: 'Customer', render: (r: any) => <><div>{r.customer}</div><div className="text-xs text-slate-500">{r.city} · {r.contact}</div></> },
        { key: 'overdue_amount', label: 'Overdue', align: 'right' as const, render: (r: any) => inr(r.overdue_amount) },
        { key: 'max_days_overdue', label: 'Max days', align: 'right' as const }, { key: 'invoice_count', label: 'Invoices', align: 'right' as const },
        { key: 'channel', label: 'Channel' }],
      actions: [{ label: `Prepare reminders for all > ${n} days`, tool: 'prepare_ar_followup', args: { min_days: n }, domain: 'ar', primary: true }],
      rowAction: { label: 'Prepare reminder', tool: 'prepare_ar_followup', args: (r: any) => ({ customers: [r.customer] }), domain: 'ar' },
    })),
    { key: 'credit', label: 'Credit limits', path: '/ar/credit?min_pct=80', summary: (d) => `${d.count} customers ≥ 80% of limit, ${d.breaches} breached`,
      cols: [{ key: 'customer', label: 'Customer' }, { key: 'outstanding_label', label: 'Outstanding', align: 'right' }, { key: 'credit_limit_label', label: 'Limit', align: 'right' },
        { key: 'utilisation_pct', label: 'Used', align: 'right', render: (r) => <span className={r.breach ? 'font-bold text-rose-600' : ''}>{r.utilisation_pct}%</span> }] },
  ]} />
)

export const Inventory = () => (
  <DomainPage title="Inventory Intelligence" sub="Dead stock, reorder breaches, expiry and consignment aging — Inventory Agent" tabs={[
    { key: 'aging', label: 'Idle > 60 days', path: '/inventory/aging?min_days=60', summary: (d) => `${d.sku_count} SKUs · ${inr(d.total_value)} capital locked`,
      cols: [{ key: 'name', label: 'Item', render: (r) => <><div>{r.name}</div><div className="text-xs text-slate-500">{r.sku_code}{r.flagged_for_clearance ? ' · 🏷 flagged' : ''}</div></> },
        { key: 'warehouse', label: 'Warehouse' }, { key: 'qty_label', label: 'Qty' }, { key: 'days_since_movement', label: 'Days idle', align: 'right' },
        { key: 'value', label: 'Value', align: 'right', render: (r) => inr(r.value) }],
      actions: [{ label: 'Flag > 90 days for clearance', tool: 'prepare_inventory_action', args: { action: 'flag_for_clearance', min_days: 90 }, domain: 'inventory', primary: true },
        { label: 'Alert sales team (> 60 days)', tool: 'prepare_inventory_action', args: { action: 'alert_sales_team', min_days: 60 }, domain: 'inventory' }] },
    { key: 'reorder', label: 'Reorder', path: '/inventory/reorder', summary: (d) => `${d.count} SKUs at or below reorder level`,
      cols: [{ key: 'name', label: 'Item' }, { key: 'warehouse', label: 'Warehouse' }, { key: 'qty_label', label: 'On hand' }, { key: 'reorder_level', label: 'Reorder at', align: 'right' }] },
    { key: 'expiry', label: 'Expiry', path: '/inventory/expiry?days=45', summary: (d) => `${d.count} batches expiring in 45 days (${d.expired} expired) · ${inr(d.total_value)}`,
      cols: [{ key: 'name', label: 'Item' }, { key: 'warehouse', label: 'Warehouse' }, { key: 'expiry_date', label: 'Expiry', render: (r) => dateLabel(r.expiry_date) }, { key: 'value_label', label: 'Value', align: 'right' }] },
    { key: 'consign', label: 'Consignment', path: '/inventory/consignment?min_days=30', summary: (d) => `${d.count} consignment SKUs unsold > 30 days`,
      cols: [{ key: 'name', label: 'Item' }, { key: 'consignment_party', label: 'Lying with' }, { key: 'days_since_movement', label: 'Days', align: 'right' }, { key: 'value_label', label: 'Value', align: 'right' }] },
  ]} />
)

export const Vendors = () => (
  <DomainPage title="Vendors & Procurement" sub="PO aging, payment-term & MSME 45-day breaches, contract expiry — Vendor Agent" tabs={[
    { key: 'pos', label: 'Delayed POs', path: '/vendors/open-pos', summary: (d) => `${d.count} POs past delivery date · ${inr(d.total_value)}`,
      cols: [{ key: 'po_no', label: 'PO', render: (r) => <><div>{r.po_no}</div><div className="text-xs text-slate-500">{r.item}</div></> },
        { key: 'vendor', label: 'Vendor', render: (r) => <>{r.vendor}{r.single_source && <span className="chip ml-1 bg-rose-100 text-rose-700">single source</span>}</> },
        { key: 'expected_delivery', label: 'Expected', render: (r) => dateLabel(r.expected_delivery) }, { key: 'days_late', label: 'Days late', align: 'right' },
        { key: 'value_label', label: 'Value', align: 'right' }],
      actions: [{ label: 'Nudge vendors (≥ 7 days late)', tool: 'prepare_vendor_reminder', args: { min_days_late: 7 }, domain: 'vendor', primary: true }],
      rowAction: { label: 'Nudge vendor', tool: 'prepare_vendor_reminder', args: (r) => ({ po_numbers: [r.po_no] }), domain: 'vendor' } },
    { key: 'pay', label: 'Payment breaches', path: '/vendors/payment-breach', summary: (d) => `${d.count} bills past terms (${inr(d.total)}) · ${d.msme_breaches} MSME > 45 days`,
      cols: [{ key: 'vendor', label: 'Vendor' }, { key: 'bill_no', label: 'Bill' }, { key: 'age_days', label: 'Age', align: 'right' }, { key: 'terms', label: 'Terms', align: 'right' },
        { key: 'amount_label', label: 'Amount', align: 'right' }, { key: 'msme_breach', label: 'MSME 45d', render: (r) => r.msme_breach ? <span className="chip bg-rose-100 text-rose-700">breach</span> : r.is_msme ? 'MSME' : '—' }] },
    { key: 'contracts', label: 'Contracts & quality', path: '/vendors/contracts?days=60', summary: (d) => `${d.count} rate contracts expiring in 60 days · ${d.quality_alerts.length} vendors > 5% rejection`,
      rows: (d) => [...d.items, ...d.quality_alerts.map((q: any, i: number) => ({ id: 'q' + i, vendor: q.vendor, po_no: `Quality: ${q.rejection_rate_pct}% rejection`, contract_expiry: null, days_left: null }))],
      cols: [{ key: 'vendor', label: 'Vendor' }, { key: 'po_no', label: 'Contract / alert' }, { key: 'contract_expiry', label: 'Expiry', render: (r) => r.contract_expiry ? dateLabel(r.contract_expiry) : '—' },
        { key: 'days_left', label: 'Days left', render: (r) => r.days_left == null ? '—' : <span className={`chip ${daysTone(r.days_left)}`}>{daysText(r.days_left)}</span> }] },
  ]} />
)

const opsCols: Col[] = [{ key: 'asset_name', label: 'Asset / document', render: (r) => <><div>{r.asset_name}</div><div className="text-xs text-slate-500">{r.notes || r.responsible}</div></> },
  { key: 'category', label: 'Type' }, { key: 'reg_no', label: 'Reg.', hideOnMobile: true }, { key: 'due_label', label: 'Due / expiry' }, dueCol(),
  { key: 'status', label: 'Status', render: (r) => <StatusChip status={r.status} /> }]

export const Operations = () => (
  <DomainPage title="Operations & Fleet" sub="Machine maintenance, vehicle PUC/fitness, licences, labour contracts, audits — Ops Agent" tabs={[
    { key: 'maint', label: 'Maintenance', path: '/ops/maintenance?days=30', summary: (d) => `${d.count} machines due in 30 days · ${d.overdue} overdue`, cols: opsCols,
      actions: [{ label: 'Create PM work orders (7 days)', tool: 'prepare_ops_action', args: { action: 'create_maintenance_task', days: 7 }, domain: 'ops', primary: true }] },
    { key: 'veh', label: 'Vehicle docs', path: '/ops/vehicles?days=60', summary: (d) => `${d.count} documents expiring in 60 days · ${d.expired} expired`, cols: opsCols,
      actions: [{ label: 'Send fleet alert (30 days)', tool: 'prepare_ops_action', args: { action: 'send_fleet_alert', days: 30 }, domain: 'ops', primary: true }] },
    { key: 'lic', label: 'Licences & audits', path: '/ops/licenses?days=90', summary: (d) => `${d.count} renewals / audits in 90 days`, cols: opsCols },
  ]} />
)
