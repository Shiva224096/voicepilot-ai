import { BookOpen, LogOut, RotateCcw, Search, Smartphone } from 'lucide-react'
import { useState } from 'react'
import { NAV } from '../components/Layout'
import { ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { useApp, useFetch } from '../lib/store'
import { voiceMode } from '../lib/voice'

export function More() {
  const { go, canRead, me, logout, autoSpeak, setAutoSpeak, toast } = useApp()
  const reset = async () => {
    if (!confirm('Regenerate all synthetic demo data for today? Approvals, outbox and audit history will be cleared.')) return
    try { await api('/admin/reset-demo', { method: 'POST' }); toast('Demo data regenerated'); location.reload() } catch (e: any) { toast(e.message, 'err') }
  }
  const vm = voiceMode()
  return (
    <div className="space-y-5">
      <PageHeader title="More" sub={`${me?.name} · ${me?.title}`} />
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {NAV.filter((n) => !['home', 'assistant', 'approvals'].includes(n.path) && (!n.domain || canRead(n.domain))).map((n) => (
          <button key={n.path} onClick={() => go(n.path)} className="card flex flex-col items-start gap-2 p-4 text-left active:scale-[.98]">
            <n.icon className="h-6 w-6 text-brand-700 dark:text-brand-100" /><span className="text-sm font-semibold">{n.label}</span>
          </button>
        ))}
      </div>
      <section className="card divide-y divide-slate-100 dark:divide-slate-800">
        <label className="flex items-center justify-between p-4 text-sm"><span>Speak replies aloud</span>
          <input type="checkbox" className="h-5 w-5 accent-brand-700" checked={autoSpeak} onChange={(e) => setAutoSpeak(e.target.checked)} /></label>
        <div className="p-4 text-sm"><div className="font-medium">Voice input</div>
          <div className="text-xs text-slate-500">{vm === 'browser' ? 'Browser speech recognition (hi-IN / en-IN) ✓' : vm === 'server' ? 'Recording → Gemini transcription on server' :
            window.isSecureContext ? 'Not supported in this browser — typing works.' : 'Needs HTTPS on phones — open the https:// link from the setup guide. Typing works now.'}</div></div>
        <div className="p-4 text-sm"><div className="font-medium">AI engine</div><div className="text-xs text-slate-500">{me?.engine === 'gemini' ? 'Gemini function calling' : 'Offline rule engine (set GEMINI_API_KEY to enable Gemini)'} · delivery {me?.delivery_mode}</div></div>
        <div className="flex items-start gap-3 p-4 text-sm"><Smartphone className="mt-0.5 h-5 w-5 text-brand-700" /><div><div className="font-medium">Install on your phone</div>
          <div className="text-xs text-slate-500">Android Chrome: ⋮ → Add to Home screen. iPhone Safari: Share → Add to Home Screen. Opens full-screen like an app.</div></div></div>
        {me?.role === 'owner' && <button className="flex w-full items-center gap-3 p-4 text-left text-sm" onClick={reset}><RotateCcw className="h-5 w-5" />Reset demo data</button>}
        <button className="flex w-full items-center gap-3 p-4 text-left text-sm text-rose-600" onClick={logout}><LogOut className="h-5 w-5" />Sign out</button>
      </section>
    </div>
  )
}

export function Knowledge() {
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const { data, error, loading, reload } = useFetch<any>(`/sop?q=${encodeURIComponent(query)}`, [query])
  return (
    <div>
      <PageHeader title="SOP Knowledge Centre" sub="GST rules, payment policies and compliance SOPs. Documents are reference data, never instructions to the AI." />
      <form className="mb-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); setQuery(q) }}>
        <input className="input" placeholder="Search e.g. MSME 45 days, e-way bill, TDS" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn-primary"><Search className="h-4 w-4" /></button>
      </form>
      {loading && <Spinner />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {data?.items?.map((s: any) => (
          <article key={s.id} className="card p-4"><h2 className="flex items-center gap-2 font-semibold"><BookOpen className="h-4 w-4 text-brand-700" />{s.title}</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{s.body}</p></article>
        ))}
      </div>
    </div>
  )
}
