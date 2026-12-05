import { Activity, BookOpen, Boxes, ClipboardCheck, Factory, Home, IndianRupee, LogOut, Menu, Mic, Scale, Truck } from 'lucide-react'
import { ReactNode } from 'react'
import { useApp } from '../lib/store'

export const NAV = [
  { path: 'home', label: 'Command Centre', short: 'Home', icon: Home },
  { path: 'assistant', label: 'Ask VoicePilot', short: 'Ask', icon: Mic },
  { path: 'approvals', label: 'Approvals', short: 'Approvals', icon: ClipboardCheck },
  { path: 'compliance', label: 'Compliance', icon: Scale, domain: 'compliance' },
  { path: 'receivables', label: 'Receivables', icon: IndianRupee, domain: 'ar' },
  { path: 'inventory', label: 'Inventory', icon: Boxes, domain: 'inventory' },
  { path: 'vendors', label: 'Vendors & POs', icon: Truck, domain: 'vendor' },
  { path: 'operations', label: 'Operations & Fleet', icon: Factory, domain: 'ops' },
  { path: 'activity', label: 'Activity & Reports', short: 'Activity', icon: Activity },
  { path: 'knowledge', label: 'SOP Knowledge', icon: BookOpen },
]

export function Layout({ children }: { children: ReactNode }) {
  const { me, route, go, pending, logout, canRead, lang, setLang } = useApp()
  const active = (p: string) => route.path === p || (p === 'more' && ['compliance', 'receivables', 'inventory', 'vendors', 'operations', 'knowledge', 'more'].includes(route.path))
  const isAssistant = route.path === 'assistant'

  return (
    <div className="min-h-screen md:flex">
      {/* Desktop sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 md:flex">
        <div className="flex items-center gap-2 px-5 py-5">
          <img src="/icon.svg" className="h-9 w-9" alt="" />
          <div><div className="font-bold leading-tight">VoicePilot AI</div><div className="text-xs text-slate-500">FinOps Command Centre</div></div>
        </div>
        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3">
          {NAV.filter((n) => !n.domain || canRead(n.domain)).map((n) => (
            <button key={n.path} onClick={() => go(n.path)}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium ${route.path === n.path ? 'bg-brand-50 text-brand-800 dark:bg-brand-900/40 dark:text-brand-100' : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'}`}>
              <n.icon className="h-4 w-4" />{n.label}
              {n.path === 'approvals' && pending > 0 && <span className="ml-auto rounded-full bg-amber-500 px-2 text-xs text-white">{pending}</span>}
            </button>
          ))}
        </nav>
        <div className="border-t border-slate-200 p-4 text-sm dark:border-slate-800">
          <div className="font-semibold">{me?.name}</div>
          <div className="text-xs text-slate-500">{me?.title}</div>
          <div className="truncate text-xs text-slate-500">{me?.org.name}</div>
          <div className="mt-3 flex items-center gap-2">
            <LangToggle lang={lang} setLang={setLang} />
            <button className="btn-ghost ml-auto min-h-[36px] px-3" onClick={logout} title="Sign out"><LogOut className="h-4 w-4" /></button>
          </div>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        {/* Mobile top bar */}
        <header className="sticky top-0 z-30 flex items-center gap-2 border-b border-slate-200 bg-white/90 px-4 pb-2 pt-safe backdrop-blur dark:border-slate-800 dark:bg-slate-900/90 md:hidden">
          <img src="/icon.svg" className="mt-2 h-8 w-8" alt="" />
          <div className="mt-2 min-w-0 flex-1">
            <div className="truncate text-sm font-bold leading-tight">VoicePilot AI</div>
            <div className="truncate text-[11px] text-slate-500">{me?.name} · {me?.org.name}</div>
          </div>
          <div className="mt-2"><LangToggle lang={lang} setLang={setLang} /></div>
        </header>

        {me?.public_demo && !isAssistant && <PublicBanner hours={me.reset_hours} next={me.next_reset} />}
        <main className={`mx-auto w-full max-w-6xl px-4 ${isAssistant ? 'pb-0 pt-0 md:pt-6' : 'pb-28 pt-4 md:pb-10 md:pt-8'}`}>{children}</main>

        {/* Mobile bottom navigation with centre mic */}
        <nav className="pb-safe fixed inset-x-0 bottom-0 z-40 border-t border-slate-200 bg-white/95 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95 md:hidden">
          <div className="grid grid-cols-5 items-end px-2 pt-1.5">
            <Tab icon={Home} label="Home" on={active('home')} onClick={() => go('home')} />
            <Tab icon={ClipboardCheck} label="Approvals" on={active('approvals')} onClick={() => go('approvals')} badge={pending} />
            <div className="flex justify-center">
              <button aria-label="Talk to VoicePilot" onClick={() => go(isAssistant ? 'assistant?mic=' + Date.now() : 'assistant?mic=1')}
                className="-mt-7 flex h-16 w-16 items-center justify-center rounded-full bg-brand-700 text-white shadow-lg shadow-brand-900/30 ring-4 ring-white active:scale-95 dark:ring-slate-900">
                <Mic className="h-7 w-7" />
              </button>
            </div>
            <Tab icon={Activity} label="Activity" on={active('activity')} onClick={() => go('activity')} />
            <Tab icon={Menu} label="More" on={active('more')} onClick={() => go('more')} />
          </div>
        </nav>
      </div>
    </div>
  )
}

function PublicBanner({ hours, next }: { hours?: number; next?: string | null }) {
  const at = next ? new Date(next).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Kolkata' }) : null
  return (
    <div className="mx-auto mt-3 w-full max-w-6xl px-4 md:mt-4">
      <p className="rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:bg-amber-950 dark:text-amber-200">
        <b>Public demo</b> · fictional data · messages are simulated, nobody is contacted · shared with other visitors
        {hours ? ` · data resets every ${hours} h${at ? ` (next ${at} IST)` : ''}` : ''}
      </p>
    </div>
  )
}

function Tab({ icon: Icon, label, on, onClick, badge }: any) {
  return (
    <button onClick={onClick} className={`relative flex flex-col items-center gap-0.5 py-1.5 text-[11px] font-medium ${on ? 'text-brand-700 dark:text-brand-100' : 'text-slate-500'}`}>
      <Icon className="h-6 w-6" />{label}
      {badge > 0 && <span className="absolute right-3 top-0 rounded-full bg-amber-500 px-1.5 text-[10px] font-bold text-white">{badge}</span>}
    </button>
  )
}

export function LangToggle({ lang, setLang }: { lang: string; setLang: (l: any) => void }) {
  return (
    <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-xs font-semibold dark:bg-slate-800">
      {(['en', 'hi'] as const).map((l) => (
        <button key={l} onClick={() => setLang(l)} className={`rounded-md px-2.5 py-1.5 ${lang === l ? 'bg-white shadow-sm dark:bg-slate-700' : 'text-slate-500'}`}>{l === 'en' ? 'EN' : 'हिं'}</button>
      ))}
    </div>
  )
}
