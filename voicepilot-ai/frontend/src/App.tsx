import { Layout } from './components/Layout'
import { Spinner, Toasts } from './components/ui'
import { useApp } from './lib/store'
import Activity from './pages/Activity'
import Approvals from './pages/Approvals'
import Assistant from './pages/Assistant'
import { Compliance, Inventory, Operations, Receivables, Vendors } from './pages/DomainPage'
import Home from './pages/Home'
import Login from './pages/Login'
import { Knowledge, More } from './pages/More'

const PAGES: Record<string, () => JSX.Element> = {
  home: Home, assistant: Assistant, approvals: Approvals, compliance: Compliance, receivables: Receivables,
  inventory: Inventory, vendors: Vendors, operations: Operations, activity: Activity, knowledge: Knowledge, more: More,
}

export default function App() {
  const { me, booting, route } = useApp()
  if (booting) return <Spinner label="Starting VoicePilot…" />
  if (!me) return <><Toasts /><Login /></>
  const Page = PAGES[route.path] || Home
  return (
    <>
      <Toasts />
      <Layout><Page key={route.path} /></Layout>
    </>
  )
}
