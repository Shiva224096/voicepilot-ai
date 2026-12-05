import { Check, ChevronDown, ChevronUp, Mail, MessageCircle, Pencil, ShieldCheck, X } from 'lucide-react'
import { useRef, useState } from 'react'
import { api, uid } from '../lib/api'
import { DOMAIN_LABEL, DOMAIN_TONE, dateLabel, timeLabel } from '../lib/format'
import { useApp } from '../lib/store'
import { StatusChip } from './ui'

const VERB: Record<string, string> = {
  send_ar_followup: 'Approve & send', send_compliance_reminder: 'Approve & send', send_vendor_nudge: 'Approve & send',
  alert_sales_team: 'Approve & send', send_fleet_alert: 'Approve & send', share_report: 'Approve & email',
  flag_for_clearance: 'Approve & flag', create_maintenance_task: 'Approve & create', create_task: 'Confirm task',
}

export function ApprovalCard({ approval, onChanged, compact }: { approval: any; onChanged?: (a: any) => void; compact?: boolean }) {
  const { canApprove, toast, refreshPending, me } = useApp()
  const [a, setA] = useState(approval)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [editing, setEditing] = useState<number | null>(null)
  const [excluded, setExcluded] = useState<Set<number>>(new Set())
  const [busy, setBusy] = useState(false)
  const [open, setOpen] = useState(!compact)
  const keyRef = useRef(uid()) // one idempotency key per card → double taps can never double-send
  const p = a.payload || {}
  const pending = a.status === 'pending'
  const allowed = canApprove(a.domain)

  const approve = async () => {
    setBusy(true)
    try {
      const res = await api(`/approvals/${a.id}/approve`, { body: { idempotency_key: keyRef.current, edits, exclude: [...excluded] } })
      const next = { ...a, status: res.status, result: res, approved_by: me?.name }
      setA(next); onChanged?.(next)
      toast(res.failed ? `${res.succeeded} done, ${res.failed} failed — see details` : 'Done and verified ✓', res.failed ? 'err' : 'ok')
      refreshPending()
    } catch (e: any) { toast(e.message, 'err') } finally { setBusy(false) }
  }
  const reject = async () => {
    setBusy(true)
    try { const r = await api(`/approvals/${a.id}/reject`, { body: { reason: 'Rejected in app' } }); setA(r); onChanged?.(r); refreshPending(); toast('Rejected', 'info') }
    catch (e: any) { toast(e.message, 'err') } finally { setBusy(false) }
  }
  const toggleEx = (i: number) => setExcluded((s) => { const n = new Set(s); n.has(i) ? n.delete(i) : n.add(i); return n })

  return (
    <div className={`card overflow-hidden ${pending ? 'ring-2 ring-amber-300 dark:ring-amber-700' : ''}`}>
      <button className="flex w-full items-start gap-3 p-4 text-left" onClick={() => setOpen(!open)}>
        <ShieldCheck className={`mt-0.5 h-5 w-5 shrink-0 ${pending ? 'text-amber-500' : 'text-emerald-600'}`} />
        <div className="min-w-0 flex-1">
          <div className="mb-1 flex flex-wrap items-center gap-1.5">
            <span className={`chip ${DOMAIN_TONE[a.domain]}`}>{DOMAIN_LABEL[a.domain] || a.domain}</span>
            <StatusChip status={a.status} />
            <span className="text-xs text-slate-500">#{a.id} · {timeLabel(a.created_at)}</span>
          </div>
          <div className="font-semibold leading-snug">{a.title}</div>
          <div className="mt-0.5 text-xs text-slate-500">Requested by {a.requested_by}{a.approved_by ? ` · decided by ${a.approved_by}` : ''}</div>
        </div>
        {open ? <ChevronUp className="h-5 w-5 text-slate-400" /> : <ChevronDown className="h-5 w-5 text-slate-400" />}
      </button>

      {open && (
        <div className="space-y-3 border-t border-slate-100 px-4 pb-4 pt-3 dark:border-slate-800">
          {p.item && <div className="rounded-xl bg-indigo-50 p-3 text-sm dark:bg-indigo-950/50">Deadline from compliance calendar: <b>{dateLabel(p.item.due_date)}</b> ({p.item.days_left} days)</div>}

          {p.recipients?.map((r: any, i: number) => (
            <div key={i} className={`rounded-xl border p-3 text-sm dark:border-slate-800 ${excluded.has(i) ? 'opacity-40' : ''}`}>
              <div className="flex flex-wrap items-center gap-2">
                {r.channel === 'email' ? <Mail className="h-4 w-4 text-sky-600" /> : <MessageCircle className="h-4 w-4 text-emerald-600" />}
                <span className="font-semibold">{r.name}</span>
                <span className="text-xs text-slate-500">{r.channel} · {r.address}</span>
                {r.amount_label && <span className="chip ml-auto bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300">{r.amount_label}{r.days_overdue ? ` · ${r.days_overdue}d` : ''}</span>}
              </div>
              {editing === i && pending ? (
                <textarea className="input mt-2 min-h-[140px] py-2 text-sm" value={edits[i] ?? r.message}
                  onChange={(e) => setEdits({ ...edits, [i]: e.target.value })} />
              ) : (
                <p className="mt-2 whitespace-pre-line text-slate-600 dark:text-slate-300">{edits[i] ?? r.message}</p>
              )}
              {pending && allowed && (
                <div className="mt-2 flex gap-2">
                  <button className="btn-ghost min-h-[36px] px-3 text-xs" onClick={() => setEditing(editing === i ? null : i)}><Pencil className="h-3.5 w-3.5" />{editing === i ? 'Done' : 'Edit message'}</button>
                  {p.recipients.length > 1 && <button className="btn-ghost min-h-[36px] px-3 text-xs" onClick={() => toggleEx(i)}>{excluded.has(i) ? 'Include' : 'Skip'}</button>}
                </div>
              )}
            </div>
          ))}

          {p.skus && (
            <div className="rounded-xl border text-sm dark:border-slate-800">
              {p.skus.slice(0, 8).map((s: any, i: number) => (
                <div key={s.id} className={`flex items-center justify-between gap-2 border-b px-3 py-2 last:border-0 dark:border-slate-800 ${excluded.has(i) ? 'opacity-40' : ''}`}>
                  <div className="min-w-0"><div className="truncate font-medium">{s.name}</div><div className="text-xs text-slate-500">{s.sku_code} · {s.warehouse} · {s.qty_label} · idle {s.days_since_movement}d</div></div>
                  <div className="flex items-center gap-2"><span className="tabular-nums">{s.value_label}</span>
                    {pending && allowed && <button className="text-xs text-slate-500 underline" onClick={() => toggleEx(i)}>{excluded.has(i) ? 'add' : 'skip'}</button>}</div>
                </div>
              ))}
              {p.skus.length > 8 && <div className="px-3 py-2 text-xs text-slate-500">+ {p.skus.length - 8} more SKUs</div>}
            </div>
          )}

          {p.tasks?.map((t: any, i: number) => (
            <div key={i} className="rounded-xl border p-3 text-sm dark:border-slate-800"><b>{t.title}</b><div className="text-xs text-slate-500">{t.assignee} · due {dateLabel(t.due_date)}</div></div>
          ))}

          {pending && (allowed ? (
            <div className="sticky bottom-0 flex gap-2 pt-1">
              <button className="btn-success flex-1" disabled={busy} onClick={approve}><Check className="h-4 w-4" />{busy ? 'Working…' : VERB[a.action_type] || 'Approve'}</button>
              <button className="btn-danger" disabled={busy} onClick={reject}><X className="h-4 w-4" />Reject</button>
            </div>
          ) : (
            <p className="rounded-xl bg-slate-100 p-3 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">Your role ({me?.role}) cannot approve {DOMAIN_LABEL[a.domain]} actions. It is waiting for an authorised manager.</p>
          ))}

          {a.result?.outcomes && (
            <div className="space-y-1.5">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Verified result</div>
              {a.result.outcomes.map((o: any, i: number) => (
                <div key={i} className="flex flex-wrap items-center gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm dark:bg-slate-800/60">
                  <StatusChip status={o.ok ? (o.status || 'ok') : (o.status || 'failed')} />
                  <span className="font-medium">{o.recipient || o.name || o.sku || o.title}</span>
                  {o.provider?.startsWith('simulated') && <span className="chip bg-violet-100 text-violet-800 dark:bg-violet-950 dark:text-violet-300">SIMULATED delivery</span>}
                  {o.provider_id && <span className="text-xs text-slate-500">id {o.provider_id}</span>}
                  {o.error && <span className="text-xs text-rose-600">{o.error}</span>}
                </div>
              ))}
              {a.result.rejected_reason !== undefined && <p className="text-sm text-slate-500">Rejected.</p>}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
