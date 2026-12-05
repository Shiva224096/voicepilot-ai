const inrFmt = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })

export const inr = (v: number | null | undefined) => (v == null ? '—' : inrFmt.format(v))

export function inrShort(v: number | null | undefined): string {
  if (v == null) return '—'
  const a = Math.abs(v)
  if (a >= 1e7) return `₹${(v / 1e7).toFixed(2)} Cr`
  if (a >= 1e5) return `₹${(v / 1e5).toFixed(a >= 1e6 ? 1 : 2)} L`
  if (a >= 1e3) return `₹${(v / 1e3).toFixed(1)} K`
  return inr(v)
}

export function dateLabel(iso?: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso.length <= 10 ? iso + 'T00:00:00' : iso)
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
}

export function timeLabel(iso?: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return d.toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export function daysTone(days: number): string {
  if (days < 0) return 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
  if (days <= 3) return 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
  return 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
}

export function daysText(days: number): string {
  if (days < 0) return `${-days}d overdue`
  if (days === 0) return 'today'
  return `in ${days}d`
}

export const DOMAIN_LABEL: Record<string, string> = {
  compliance: 'Compliance', ar: 'Receivables', inventory: 'Inventory', vendor: 'Vendors', ops: 'Operations', reports: 'Reports', audit: 'Audit',
}
export const DOMAIN_TONE: Record<string, string> = {
  compliance: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300',
  ar: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
  inventory: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300',
  vendor: 'bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300',
  ops: 'bg-fuchsia-100 text-fuchsia-800 dark:bg-fuchsia-950 dark:text-fuchsia-300',
  reports: 'bg-slate-200 text-slate-800 dark:bg-slate-800 dark:text-slate-200',
  audit: 'bg-slate-200 text-slate-800 dark:bg-slate-800 dark:text-slate-200',
}
