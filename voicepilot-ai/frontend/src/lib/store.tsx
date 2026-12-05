import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, getToken, setToken, uid } from './api'
import type { Lang } from './voice'

export type Me = {
  id: number; name: string; title: string; role: string; preferred_lang: Lang
  org: { id: number; name: string; gst_number: string; city: string; timezone: string }
  can_read: string[]; can_approve: string[]; engine: 'gemini' | 'rules'; delivery_mode: string; today: string
  public_demo?: boolean; reset_hours?: number; next_reset?: string | null
}
export type ChatMsg = { id: string; role: 'user' | 'assistant'; text: string; data?: any; pending?: boolean }
type Toast = { id: string; text: string; tone: 'ok' | 'err' | 'info' }

function readPref<T>(k: string, d: T): T { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d } catch { return d } }
function writePref(k: string, v: any) { try { localStorage.setItem(k, JSON.stringify(v)) } catch { /* noop */ } }

function useHashRoute() {
  const parse = () => {
    const h = window.location.hash.replace(/^#\/?/, '') || 'home'
    const [path, qs] = h.split('?')
    return { path, query: new URLSearchParams(qs || '') }
  }
  const [route, setRoute] = useState(parse)
  useEffect(() => {
    const on = () => { setRoute(parse()); window.scrollTo({ top: 0 }) }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  const go = useCallback((p: string) => { window.location.hash = '/' + p }, [])
  return { route, go }
}

const Ctx = createContext<any>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null)
  const [booting, setBooting] = useState(true)
  const [lang, setLangState] = useState<Lang>(() => readPref('vp_lang', 'en'))
  const [autoSpeak, setAutoSpeakState] = useState<boolean>(() => readPref('vp_speak', true))
  const [toasts, setToasts] = useState<Toast[]>([])
  const [pending, setPending] = useState(0)
  const [messages, setMessages] = useState<ChatMsg[]>([])
  const [sessionId] = useState(uid)
  const { route, go } = useHashRoute()

  const toast = useCallback((text: string, tone: Toast['tone'] = 'ok') => {
    const id = uid()
    setToasts((t) => [...t, { id, text, tone }])
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4200)
  }, [])

  const refreshPending = useCallback(async () => {
    try { setPending((await api<any[]>('/approvals?status=pending')).length) } catch { /* ignore */ }
  }, [])

  const loadMe = useCallback(async () => {
    if (!getToken()) { setMe(null); setBooting(false); return }
    try { setMe(await api<Me>('/me')); refreshPending() } catch { setMe(null) } finally { setBooting(false) }
  }, [refreshPending])

  useEffect(() => { loadMe() }, [loadMe])

  const login = useCallback(async (userId: number) => {
    const r = await api<{ token: string }>('/auth/login', { body: { user_id: userId } })
    setToken(r.token)
    const m = await api<Me>('/me')
    setMe(m)
    setMessages([])
    if (!localStorage.getItem('vp_lang')) setLangState(m.preferred_lang)
    refreshPending()
    go('home')
  }, [go, refreshPending])

  const logout = useCallback(() => { setToken(null); setMe(null); setMessages([]); go('home') }, [go])
  const setLang = (l: Lang) => { setLangState(l); writePref('vp_lang', l) }
  const setAutoSpeak = (v: boolean) => { setAutoSpeakState(v); writePref('vp_speak', v) }

  const value = useMemo(() => ({
    me, booting, login, logout, lang, setLang, autoSpeak, setAutoSpeak, toast, toasts, pending, refreshPending,
    route, go, messages, setMessages, sessionId,
    canApprove: (d: string) => !!me?.can_approve.includes(d), canRead: (d: string) => !!me?.can_read.includes(d),
  }), [me, booting, login, logout, lang, autoSpeak, toast, toasts, pending, refreshPending, route, go, messages, sessionId])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export function useApp(): {
  me: Me | null; booting: boolean; login: (id: number) => Promise<void>; logout: () => void
  lang: Lang; setLang: (l: Lang) => void; autoSpeak: boolean; setAutoSpeak: (v: boolean) => void
  toast: (t: string, tone?: 'ok' | 'err' | 'info') => void; toasts: Toast[]; pending: number; refreshPending: () => Promise<void>
  route: { path: string; query: URLSearchParams }; go: (p: string) => void
  messages: ChatMsg[]; setMessages: React.Dispatch<React.SetStateAction<ChatMsg[]>>; sessionId: string
  canApprove: (d: string) => boolean; canRead: (d: string) => boolean
} { return useContext(Ctx) }

export function useFetch<T = any>(path: string | null, deps: any[] = []) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(!!path)
  const load = useCallback(async () => {
    if (!path) return
    setLoading(true); setError(null)
    try { setData(await api<T>(path)) } catch (e: any) { setError(e.message) } finally { setLoading(false) }
  }, [path])
  useEffect(() => { load() }, [load, ...deps]) // eslint-disable-line react-hooks/exhaustive-deps
  return { data, error, loading, reload: load, setData }
}
