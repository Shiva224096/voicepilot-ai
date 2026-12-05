import { ReactNode } from 'react'
import { Empty } from './ui'

export type Col = { key: string; label: string; render?: (row: any) => ReactNode; align?: 'right'; hideOnMobile?: boolean }

/** Table on desktop, stacked cards on phones (first column = card title). */
export function DataList({ cols, rows, rowAction, empty = 'Nothing to show.', max, total }: {
  cols: Col[]; rows: any[]; rowAction?: (row: any) => ReactNode; empty?: string; max?: number; total?: number
}) {
  if (!rows?.length) return <Empty>{empty}</Empty>
  const shown = max ? rows.slice(0, max) : rows
  const cell = (c: Col, r: any) => (c.render ? c.render(r) : r[c.key] == null || r[c.key] === '' ? '—' : String(r[c.key]))
  const [first, ...rest] = cols
  return (
    <>
      <div className="hidden overflow-x-auto rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 md:block">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-800/60">
            <tr>{cols.map((c) => <th key={c.key} className={`px-4 py-3 font-semibold ${c.align === 'right' ? 'text-right' : ''}`}>{c.label}</th>)}{rowAction && <th />}</tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {shown.map((r, i) => (
              <tr key={r.id ?? i} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                {cols.map((c) => <td key={c.key} className={`px-4 py-3 align-top ${c.align === 'right' ? 'text-right tabular-nums' : ''}`}>{cell(c, r)}</td>)}
                {rowAction && <td className="px-4 py-2 text-right">{rowAction(r)}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="space-y-2 md:hidden">
        {shown.map((r, i) => (
          <div key={r.id ?? i} className="card p-3">
            <div className="font-semibold leading-snug">{cell(first, r)}</div>
            <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1.5 text-sm">
              {rest.filter((c) => !c.hideOnMobile).map((c) => (
                <div key={c.key} className="min-w-0">
                  <dt className="text-[11px] uppercase tracking-wide text-slate-500">{c.label}</dt>
                  <dd className="truncate font-medium tabular-nums">{cell(c, r)}</dd>
                </div>
              ))}
            </dl>
            {rowAction && <div className="mt-3">{rowAction(r)}</div>}
          </div>
        ))}
      </div>
      {max && (total ?? rows.length) > max && <p className="mt-2 text-center text-xs text-slate-500">Showing {max} of {total ?? rows.length}</p>}
    </>
  )
}
