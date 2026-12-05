import { Download, FilePlus2, Mail, MessageCircle } from 'lucide-react'
import { useState } from 'react'
import { DataList } from '../components/DataList'
import { Empty, ErrorBox, PageHeader, Spinner, StatusChip, Tabs } from '../components/ui'
import { api } from '../lib/api'
import { dateLabel, timeLabel } from '../lib/format'
import { useApp, useFetch } from '../lib/store'

type T = 'audit' | 'outbox' | 'tasks' | 'reports'

export default function Activity() {
  const { route, canRead } = useApp()
  const [tab, setTab] = useState<T>((route.query.get('tab') as T) || 'reports')
  const tabs = [{ key: 'reports' as T, label: 'Reports' }, { key: 'outbox' as T, label: 'Outbox' }, { key: 'tasks' as T, label: 'Tasks' },
    ...(canRead('audit') ? [{ key: 'audit' as T, label: 'Audit trail' }] : [])]
  return (
    <div>
      <PageHeader title="Activity & Reports" sub="Every action is logged: actor, action, entity, result, timestamp." />
      <Tabs tabs={tabs} value={tab} onChange={setTab} />
      {tab === 'audit' && <Audit />}
      {tab === 'outbox' && <Outbox />}
      {tab === 'tasks' && <Tasks />}
      {tab === 'reports' && <Reports />}
    </div>
  )
}

function Audit() {
  const { data, error, loading, reload } = useFetch<any[]>('/audit?limit=150')
  if (loading) return <Spinner />
  if (error) return <ErrorBox error={error} onRetry={reload} />
  return <DataList rows={data || []} cols={[
    { key: 'action', label: 'Action', render: (r) => <><div className="font-mono text-xs">{r.action}</div><div className="text-xs font-normal text-slate-500">{r.entity_type}{r.entity_id ? `:${r.entity_id}` : ''}</div></> },
    { key: 'actor', label: 'Actor' }, { key: 'created_at', label: 'Time', render: (r) => timeLabel(r.created_at) },
    { key: 'result', label: 'Result', render: (r) => <StatusChip status={r.result} /> }]} />
}

function Outbox() {
  const { data, error, loading, reload } = useFetch<any[]>('/notifications')
  if (loading) return <Spinner />
  if (error) return <ErrorBox error={error} onRetry={reload} />
  if (!data?.length) return <Empty>No messages yet. Approve a reminder to see it here.</Empty>
  return (
    <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
      {data.map((n) => (
        <div key={n.id} className="card p-4 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            {n.channel === 'email' ? <Mail className="h-4 w-4 text-sky-600" /> : <MessageCircle className="h-4 w-4 text-emerald-600" />}
            <b>{n.recipient_name}</b><span className="text-xs text-slate-500">{n.recipient}</span>
            <span className="ml-auto"><StatusChip status={n.status} /></span>
          </div>
          {n.subject && <div className="mt-2 font-medium">{n.subject}</div>}
          <p className="mt-1 line-clamp-4 whitespace-pre-line text-slate-600 dark:text-slate-300">{n.message}</p>
          <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-500">
            <span>{timeLabel(n.created_at)}</span><span>· {n.provider}</span>{n.provider_id && <span>· {n.provider_id}</span>}
            {n.provider.startsWith('simulated') && <span className="chip bg-violet-100 text-violet-800 dark:bg-violet-950 dark:text-violet-300">SIMULATED</span>}
            {n.error && <span className="text-rose-600">· {n.error}</span>}
          </div>
        </div>
      ))}
    </div>
  )
}

function Tasks() {
  const { data, error, loading, reload, setData } = useFetch<any[]>('/tasks')
  const { toast, me } = useApp()
  const setStatus = async (id: number, status: string) => {
    try { await api(`/tasks/${id}`, { method: 'PATCH', body: { status } }); setData((d) => d!.map((t) => (t.id === id ? { ...t, status } : t))) }
    catch (e: any) { toast(e.message, 'err') }
  }
  if (loading) return <Spinner />
  if (error) return <ErrorBox error={error} onRetry={reload} />
  return <DataList rows={data || []} empty="No tasks." cols={[
    { key: 'title', label: 'Task' }, { key: 'assignee', label: 'Assignee' }, { key: 'due_date', label: 'Due', render: (r) => dateLabel(r.due_date) },
    { key: 'status', label: 'Status', render: (r) => <StatusChip status={r.status} /> }]}
    rowAction={me?.role === 'viewer' ? undefined : (r) => (
      <select className="input min-h-[36px] py-1 text-sm" value={r.status} onChange={(e) => setStatus(r.id, e.target.value)}>
        <option value="open">Open</option><option value="in_progress">In progress</option><option value="done">Done</option>
      </select>)} />
}

function Reports() {
  const { data, error, loading, reload } = useFetch<any[]>('/reports')
  const { toast, refreshPending } = useApp()
  const [busy, setBusy] = useState(false)
  const [open, setOpen] = useState<any>(null)
  const gen = async (email: boolean) => {
    setBusy(true)
    try {
      const r = await api(`/reports/eod?email_to_owner=${email}`, { method: 'POST' })
      toast(email ? 'Report saved · email to owner awaits approval' : 'Report generated and saved'); reload(); refreshPending()
      view(r.report_id)
    } catch (e: any) { toast(e.message, 'err') } finally { setBusy(false) }
  }
  const view = async (id: number) => { try { setOpen(await api(`/reports/${id}`)) } catch (e: any) { toast(e.message, 'err') } }
  const download = () => {
    const blob = new Blob([open.content.text], { type: 'text/plain;charset=utf-8' })
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${open.title}.txt`; a.click()
  }
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        <button className="btn-primary" disabled={busy} onClick={() => gen(false)}><FilePlus2 className="h-4 w-4" />Generate end-of-day report</button>
        <button className="btn-ghost" disabled={busy} onClick={() => gen(true)}><Mail className="h-4 w-4" />Generate & email owner</button>
      </div>
      {open && (
        <div className="card p-4">
          <div className="mb-2 flex items-center justify-between gap-2"><b>{open.title}</b>
            <div className="flex gap-2"><button className="btn-ghost min-h-[36px] px-3" onClick={download}><Download className="h-4 w-4" />.txt</button>
              <button className="btn-ghost min-h-[36px] px-3" onClick={() => setOpen(null)}>Close</button></div></div>
          <pre className="max-h-[60vh] overflow-auto whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-xs leading-relaxed dark:bg-slate-950">{open.content.text}</pre>
          <p className="mt-2 text-xs text-slate-500">Stored at {open.storage_path}</p>
        </div>
      )}
      {loading && <Spinner />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && !data.length && <Empty>No reports yet.</Empty>}
      {data?.map((r) => (
        <button key={r.id} className="card block w-full p-4 text-left" onClick={() => view(r.id)}>
          <div className="font-semibold">{r.title}</div><div className="text-xs text-slate-500">{timeLabel(r.created_at)}</div>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{r.headline}</p>
        </button>
      ))}
    </div>
  )
}
