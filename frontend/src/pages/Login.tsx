import { ChevronRight } from 'lucide-react'
import { useState } from 'react'
import { ErrorBox, Spinner } from '../components/ui'
import { useApp, useFetch } from '../lib/store'

const ROLE_TONE: Record<string, string> = {
  owner: 'bg-brand-100 text-brand-800', finance: 'bg-emerald-100 text-emerald-800', warehouse: 'bg-amber-100 text-amber-800',
  operations: 'bg-fuchsia-100 text-fuchsia-800', procurement: 'bg-sky-100 text-sky-800', viewer: 'bg-slate-200 text-slate-700',
}

export default function Login() {
  const { login, toast } = useApp()
  const { data, error, loading, reload } = useFetch<any[]>('/auth/users')
  const [busy, setBusy] = useState<number | null>(null)
  const groups = (data || []).reduce((acc: Record<string, any[]>, u) => { (acc[u.org] ||= []).push(u); return acc }, {})

  return (
    <div className="min-h-screen bg-gradient-to-b from-brand-900 via-brand-800 to-slate-950 px-4 pb-10 pt-safe text-white">
      <div className="mx-auto max-w-md pt-10">
        <img src="/icon.svg" alt="" className="h-16 w-16 rounded-2xl shadow-lg" />
        <h1 className="mt-5 text-3xl font-bold tracking-tight">VoicePilot AI</h1>
        <p className="mt-2 text-brand-100">Your voice-first operations manager for GST compliance, receivables, inventory, vendors and fleet — in English or हिंदी.</p>
        <div className="mt-8 rounded-3xl bg-white p-4 text-slate-900 shadow-2xl dark:bg-slate-900 dark:text-slate-100">
          <div className="px-1 pb-3 text-sm font-semibold">Sign in as a demo persona</div>
          {loading && <Spinner />}
          {error && <ErrorBox error={error} onRetry={reload} />}
          {Object.entries(groups).map(([org, users]) => (
            <div key={org} className="mb-3">
              <div className="px-1 pb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">{org}</div>
              <div className="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
                {users.map((u) => (
                  <button key={u.id} disabled={busy !== null} className="flex w-full items-center gap-3 px-3 py-3 text-left hover:bg-slate-50 active:bg-slate-100 dark:hover:bg-slate-800"
                    onClick={async () => { setBusy(u.id); try { await login(u.id) } catch (e: any) { toast(e.message, 'err') } finally { setBusy(null) } }}>
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-slate-100 font-bold text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      {u.name.split(' ').map((x: string) => x[0]).join('')}
                    </div>
                    <div className="min-w-0 flex-1"><div className="font-semibold">{u.name}</div><div className="truncate text-xs text-slate-500">{u.title}</div></div>
                    <span className={`chip ${ROLE_TONE[u.role]}`}>{u.role}</span>
                    {busy === u.id ? <span className="text-xs">…</span> : <ChevronRight className="h-4 w-4 text-slate-400" />}
                  </button>
                ))}
              </div>
            </div>
          ))}
          <p className="px-1 pt-1 text-xs text-slate-500">Prototype sign-in with synthetic data only. Production uses Firebase Authentication.</p>
        </div>
      </div>
    </div>
  )
}
