import { ClipboardCheck, Mic, RefreshCw, Volume2 } from 'lucide-react'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Priorities } from '../components/ResultCards'
import { ErrorBox, Spinner } from '../components/ui'
import { daysText, daysTone, inr, inrShort } from '../lib/format'
import { useApp, useFetch } from '../lib/store'
import { speak } from '../lib/voice'

const NAV_FOR: Record<string, string> = { ar: 'receivables', compliance: 'compliance', inventory: 'inventory', vendor: 'vendors', ops: 'operations' }
const AGING_COLORS = ['#94a3b8', '#fbbf24', '#f59e0b', '#ea580c', '#dc2626']

export default function Home() {
  const { me, go, lang, pending } = useApp()
  const { data, error, loading, reload } = useFetch<any>('/dashboard')
  const hour = new Date().getHours()
  const greet = lang === 'hi' ? 'नमस्ते' : hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'

  const playBriefing = () => {
    if (!data) return
    const pr = data.briefing.priorities.slice(0, 4).map((p: any, i: number) => `${i + 1}. ${p.text}.`).join(' ')
    speak(`${greet} ${me?.name.split(' ')[0]}. ${data.briefing.priorities.length} priorities today. ${pr}`, 'en')
  }

  return (
    <div className="space-y-5">
      <section className="overflow-hidden rounded-3xl bg-gradient-to-br from-brand-800 to-brand-600 p-5 text-white shadow-lg md:p-7">
        <div className="text-sm text-brand-100">{new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' })} · IST</div>
        <h1 className="mt-1 text-2xl font-bold md:text-3xl">{greet}, {me?.name.split(' ')[0]}</h1>
        <p className="mt-1 text-sm text-brand-100">{me?.title} · {me?.org.name}</p>
        <div className="mt-5 flex flex-wrap gap-2">
          <button className="btn bg-white text-brand-800 hover:bg-brand-50" onClick={() => go('assistant?q=briefing')}><Mic className="h-4 w-4" />Morning briefing</button>
          <button className="btn bg-white/15 text-white hover:bg-white/25" onClick={playBriefing} disabled={!data}><Volume2 className="h-4 w-4" />Play aloud</button>
          {pending > 0 && <button className="btn bg-amber-400 text-amber-950 hover:bg-amber-300" onClick={() => go('approvals')}><ClipboardCheck className="h-4 w-4" />{pending} awaiting approval</button>}
        </div>
      </section>

      {loading && !data && <Spinner />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && <>
        <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {data.kpis.map((k: any) => (
            <button key={k.key} onClick={() => go(NAV_FOR[k.domain] || 'home')} className="card p-4 text-left transition hover:shadow-md active:scale-[.99]">
              <div className="text-xs font-medium text-slate-500">{k.label}</div>
              <div className={`mt-1 text-xl font-bold tabular-nums md:text-2xl ${k.tone === 'bad' ? 'text-rose-600' : k.tone === 'warn' ? 'text-amber-600' : ''}`}>
                {k.format === 'inr' ? inrShort(k.value) : k.value}
              </div>
              {k.sub && <div className="mt-0.5 text-xs text-slate-500">{k.sub}</div>}
            </button>
          ))}
        </section>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-5">
          <section className="card p-4 lg:col-span-3">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="h-title">Priority alerts</h2>
              <button className="btn-ghost min-h-[36px] px-3" onClick={reload} aria-label="Refresh"><RefreshCw className="h-4 w-4" /></button>
            </div>
            <Priorities items={data.briefing.priorities} />
            <p className="mt-3 text-[11px] text-slate-500">Grounded in live data as of {data.briefing.as_of_label} ({data.briefing.timezone}).</p>
          </section>

          {data.calendar?.length > 0 && (
            <section className="card p-4 lg:col-span-2">
              <div className="mb-3 flex items-center justify-between"><h2 className="h-title">Compliance calendar</h2>
                <button className="text-sm font-semibold text-brand-700" onClick={() => go('compliance')}>All</button></div>
              <ul className="space-y-2">
                {data.calendar.slice(0, 7).map((c: any) => (
                  <li key={c.id} className="flex items-center gap-3">
                    <div className="w-12 shrink-0 rounded-lg bg-slate-100 py-1 text-center dark:bg-slate-800">
                      <div className="text-[10px] uppercase text-slate-500">{new Date(c.due_date + 'T00:00').toLocaleDateString('en-IN', { month: 'short' })}</div>
                      <div className="text-lg font-bold leading-none">{new Date(c.due_date + 'T00:00').getDate()}</div>
                    </div>
                    <div className="min-w-0 flex-1 text-sm"><div className="truncate font-medium">{c.title}</div><div className="truncate text-xs text-slate-500">{c.assigned_to}</div></div>
                    <span className={`chip shrink-0 ${daysTone(c.days_left)}`}>{daysText(c.days_left)}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {data.ar_aging && (
            <section className="card p-4">
              <div className="mb-2 flex items-center justify-between"><h2 className="h-title">Receivables aging</h2>
                <button className="text-sm font-semibold text-brand-700" onClick={() => go('receivables')}>Details</button></div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.ar_aging} margin={{ left: -10, right: 4, top: 8 }}>
                    <XAxis dataKey="bucket" tick={{ fontSize: 12 }} axisLine={false} tickLine={false} />
                    <YAxis tickFormatter={(v) => inrShort(v).replace('₹', '')} tick={{ fontSize: 11 }} axisLine={false} tickLine={false} width={56} />
                    <Tooltip formatter={(v: any) => inr(v)} cursor={{ fill: 'rgba(100,116,139,.1)' }} />
                    <Bar dataKey="amount" radius={[6, 6, 0, 0]}>{data.ar_aging.map((_: any, i: number) => <Cell key={i} fill={AGING_COLORS[i]} />)}</Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          )}
          {data.inventory_heatmap && <Heatmap hm={data.inventory_heatmap} onOpen={() => go('inventory')} />}
        </div>
      </>}
    </div>
  )
}

function Heatmap({ hm, onOpen }: { hm: any; onOpen: () => void }) {
  const max = Math.max(1, ...hm.rows.flatMap((r: any) => Object.values(r.values) as number[]))
  return (
    <section className="card p-4">
      <div className="mb-3 flex items-center justify-between"><h2 className="h-title">Inventory aging heatmap</h2>
        <button className="text-sm font-semibold text-brand-700" onClick={onOpen}>Details</button></div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[320px] border-separate border-spacing-1 text-xs">
          <thead><tr><th className="text-left font-medium text-slate-500">Days idle →</th>{hm.buckets.map((b: string) => <th key={b} className="font-medium text-slate-500">{b}</th>)}</tr></thead>
          <tbody>
            {hm.rows.map((r: any) => (
              <tr key={r.warehouse}>
                <td className="whitespace-nowrap pr-1 font-medium">{r.warehouse.split(' ')[0]}</td>
                {hm.buckets.map((b: string, i: number) => {
                  const v = r.values[b] as number
                  const a = v / max
                  const hot = i >= 2
                  return (
                    <td key={b} title={inr(v)} className="h-11 rounded-md text-center font-semibold tabular-nums"
                      style={{ background: hot ? `rgba(220,38,38,${0.1 + a * 0.75})` : `rgba(57,73,171,${0.08 + a * 0.6})`, color: a > 0.55 ? '#fff' : undefined }}>
                      {inrShort(v).replace('₹', '')}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-[11px] text-slate-500">Value = qty × unit cost. Red columns = capital locked &gt; 60 days.</p>
    </section>
  )
}
