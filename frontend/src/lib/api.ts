const TOKEN_KEY = 'vp_token'

export function getToken(): string | null {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export function setToken(t: string | null) {
  try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) } catch { /* private mode */ }
}

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) { super(message) }
}

export async function api<T = any>(path: string, opts: { method?: string; body?: any; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const tok = getToken()
  if (tok) headers.Authorization = `Bearer ${tok}`
  let body: BodyInit | undefined
  if (opts.form) body = opts.form
  else if (opts.body !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(opts.body) }
  let res: Response
  try {
    res = await fetch(`/api${path}`, { method: opts.method || (body ? 'POST' : 'GET'), headers, body })
  } catch {
    throw new ApiError(0, 'Network error – check your connection to the VoicePilot server.')
  }
  if (!res.ok) {
    let msg = res.statusText, code
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail); code = j.code } catch { /* not json */ }
    if (res.status === 401) setToken(null)
    throw new ApiError(res.status, msg, code)
  }
  return res.json()
}

/** Works on plain-http LAN too (crypto.randomUUID needs a secure context). */
export function uid(): string {
  try { if (crypto?.randomUUID) return crypto.randomUUID() } catch { /* insecure context */ }
  return 'k' + Date.now().toString(36) + Math.random().toString(36).slice(2, 12)
}
