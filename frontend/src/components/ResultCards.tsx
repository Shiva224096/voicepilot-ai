import { BookOpen, ChevronDown, ChevronUp, FileText, Workflow } from 'lucide-react'
import { useState } from 'react'
import { DOMAIN_TONE, DOMAIN_LABEL } from '../lib/format'
import { useApp } from '../lib/store'
import { DataList } from './DataList'

export function Priorities({ items }: { items: any[] }) {
  if (!items?.length) return <p className="text-sm text-slate-500">No priority alerts right now.</p>
  return (
    <ol className="space-y-2">
      {items.map((p, i) => (
        <li key={i} className="flex items-start gap-3">
          <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">{i + 1}</span>
          <div className="min-w-0 flex-1 text-sm leading-snug">
            <span className={`chip mr-1.5 align-middle ${DOMAIN_TONE[p.domain]}`}>{DOMAIN_LABEL[p.domain]}</span>{p.text}
          </div>
        </li>
      ))}
    </ol>
  )
}

export function ResultCard({ card }: { card: any }) {
  const { go } = useApp()
  const [open, setOpen] = useState(true)
  if (card.kind === 'briefing') {
    return (
      <div className="card p-3">
        <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Priorities · as of {card.data.as_of_label} ({card.data.timezone})</div>
        <Priorities items={card.data.priorities} />
      </div>
    )
  }
  if (card.kind === 'report') {
    return (
      <button className="card flex w-full items-center gap-3 p-3 text-left" onClick={() => go('activity?tab=reports')}>
        <FileText className="h-6 w-6 text-brand-700" />
        <div className="min-w-0"><div className="font-semibold">{card.title}</div><div className="text-xs text-slate-500">Saved · {card.data.storage_path}</div></div>
      </button>
    )
  }
  if (card.kind === 'sop') {
    return (
      <div className="card space-y-2 p-3">
        {card.data.items.map((s: any) => (
          <div key={s.id}><div className="flex items-center gap-2 text-sm font-semibold"><BookOpen className="h-4 w-4" />{s.title}</div><p className="text-sm text-slate-600 dark:text-slate-300">{s.body}</p></div>
        ))}
      </div>
    )
  }
  if (card.kind === 'table') {
    return (
      <div>
        <button className="mb-2 flex w-full items-center justify-between text-left text-xs font-semibold uppercase tracking-wide text-slate-500" onClick={() => setOpen(!open)}>
          <span>{card.title} · {card.total_rows} row(s) from {card.tool}</span>{open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>
        {open && <DataList cols={card.columns} rows={card.rows} max={8} total={card.total_rows} />}
      </div>
    )
  }
  return null
}

export function Pipeline({ steps, engine }: { steps: any[]; engine: string }) {
  const [open, setOpen] = useState(false)
  const tools = steps.filter((s) => s.tool)
  return (
    <div className="text-xs text-slate-500">
      <button className="flex items-center gap-1.5 font-medium" onClick={() => setOpen(!open)}>
        <Workflow className="h-3.5 w-3.5" />{engine.startsWith('gemini') ? 'Gemini' : 'Offline engine'} · {tools.length} tool call(s){open ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
      </button>
      {open && (
        <ol className="mt-2 space-y-1 border-l-2 border-slate-200 pl-3 dark:border-slate-700">
          {steps.map((s, i) => (
            <li key={i}><b className="text-slate-700 dark:text-slate-300">{s.stage}</b>{' '}
              {s.tool ? <>→ <code>{s.tool}</code> <span>({s.agent})</span> {s.ok ? '✓' : <span className="text-rose-600">✗ {s.error}</span>}</> : s.detail}
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
