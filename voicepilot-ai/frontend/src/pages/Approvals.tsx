import { useState } from 'react'
import { ApprovalCard } from '../components/ApprovalCard'
import { Empty, ErrorBox, PageHeader, Spinner, Tabs } from '../components/ui'
import { useApp, useFetch } from '../lib/store'

export default function Approvals() {
  const [tab, setTab] = useState<'pending' | 'decided'>('pending')
  const { data, error, loading, reload } = useFetch<any[]>(`/approvals?status=${tab}`, [tab])
  const { go, me } = useApp()
  return (
    <div>
      <PageHeader title="Approvals" sub="Nothing is sent or changed until an authorised manager approves it here." />
      <Tabs tabs={[{ key: 'pending', label: 'Waiting' }, { key: 'decided', label: 'History' }]} value={tab} onChange={setTab} />
      {me?.delivery_mode !== 'live' && <p className="mb-3 rounded-xl bg-violet-50 p-3 text-xs text-violet-900 dark:bg-violet-950 dark:text-violet-200">Delivery mode: <b>SIMULATED</b> — WhatsApp/Gmail sends go to the in-app outbox (Activity → Outbox).{me?.public_demo ? ' Live sending is switched off on the public demo.' : ' Switch to live mode in backend .env.'}</p>}
      {loading && <Spinner />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && !data.length && (
        <Empty>{tab === 'pending' ? <>No pending approvals. <button className="font-semibold text-brand-700" onClick={() => go('assistant')}>Ask VoicePilot</button> to prepare one.</> : 'No decisions yet.'}</Empty>
      )}
      <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
        {data?.map((a) => <ApprovalCard key={a.id + a.status} approval={a} compact={tab === 'decided'} />)}
      </div>
    </div>
  )
}
