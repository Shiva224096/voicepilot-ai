/* Voice I/O for phones and desktops.
 * 1) Browser speech recognition (Chrome/Edge Android+desktop, Safari iOS 14.5+) with hi-IN / en-IN.
 * 2) Fallback: record audio with MediaRecorder and transcribe on the server via Gemini (needs GEMINI_API_KEY).
 * 3) Text-to-speech with the browser's speechSynthesis (Hindi or Indian-English voice when available).
 * Both microphone paths need a secure context (HTTPS or localhost) — see the setup guide. */
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'

export type Lang = 'en' | 'hi'
type Mode = 'browser' | 'server' | 'none'

const SR: any = typeof window !== 'undefined' ? (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition : null

export function voiceMode(): Mode {
  if (typeof window === 'undefined' || !window.isSecureContext) return 'none'
  if (SR) return 'browser'
  if ((navigator.mediaDevices as any)?.getUserMedia && typeof (window as any).MediaRecorder !== 'undefined') return 'server'
  return 'none'
}

export function useVoiceInput(lang: Lang, onFinal: (text: string) => void) {
  const [listening, setListening] = useState(false)
  const [interim, setInterim] = useState('')
  const [error, setError] = useState<string | null>(null)
  const recRef = useRef<any>(null)
  const mediaRef = useRef<MediaRecorder | null>(null)
  const finalRef = useRef('')
  const cb = useRef(onFinal)
  cb.current = onFinal
  const mode = voiceMode()

  const stop = useCallback(() => {
    try { recRef.current?.stop() } catch { /* already stopped */ }
    try { if (mediaRef.current?.state === 'recording') mediaRef.current.stop() } catch { /* noop */ }
  }, [])

  const start = useCallback(async () => {
    setError(null); setInterim(''); finalRef.current = ''
    stopSpeaking()
    if (mode === 'browser') {
      const rec = new SR()
      rec.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
      rec.interimResults = true
      rec.continuous = false
      rec.maxAlternatives = 1
      rec.onresult = (e: any) => {
        let fin = '', inter = ''
        for (let i = 0; i < e.results.length; i++) {
          const r = e.results[i]
          if (r.isFinal) fin += r[0].transcript; else inter += r[0].transcript
        }
        finalRef.current = fin || finalRef.current
        setInterim((fin || '') + inter)
      }
      rec.onerror = (e: any) => {
        setError(e.error === 'not-allowed' ? 'Microphone permission denied. Allow it in browser settings.' :
          e.error === 'no-speech' ? 'Didn\'t catch that — tap the mic and speak again.' : `Voice error: ${e.error}`)
      }
      rec.onend = () => {
        setListening(false)
        const text = (finalRef.current || '').trim()
        setInterim('')
        if (text) cb.current(text)
      }
      recRef.current = rec
      try { rec.start(); setListening(true); vibrate(20) } catch (e: any) { setError(String(e?.message || e)) }
      return
    }
    if (mode === 'server') {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        const mr = new MediaRecorder(stream)
        const chunks: Blob[] = []
        mr.ondataavailable = (e) => e.data.size && chunks.push(e.data)
        mr.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop())
          setListening(false)
          setInterim('Transcribing…')
          try {
            const fd = new FormData()
            fd.append('audio', new Blob(chunks, { type: mr.mimeType || 'audio/webm' }), 'voice.webm')
            fd.append('lang', lang)
            const r = await api<{ text: string }>('/voice/transcribe', { form: fd })
            setInterim('')
            if (r.text) cb.current(r.text)
          } catch (e: any) { setInterim(''); setError(e.message) }
        }
        mediaRef.current = mr
        mr.start()
        setListening(true); vibrate(20)
        setTimeout(() => { if (mr.state === 'recording') mr.stop() }, 12000)
      } catch { setError('Microphone permission denied.') }
      return
    }
    setError(window.isSecureContext ? 'Voice input is not supported in this browser — please type.' :
      'Voice needs HTTPS on phones. Open the https:// link (see setup guide) or type your question.')
  }, [lang, mode])

  useEffect(() => () => stop(), [stop])
  return { listening, interim, error, start, stop, mode, setError }
}

function vibrate(ms: number) { try { navigator.vibrate?.(ms) } catch { /* iOS */ } }

let voicesCache: SpeechSynthesisVoice[] = []
if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
  const load = () => { voicesCache = window.speechSynthesis.getVoices() }
  load()
  window.speechSynthesis.onvoiceschanged = load
}

export function speak(text: string, lang: Lang) {
  if (!('speechSynthesis' in window) || !text) return
  window.speechSynthesis.cancel()
  const clean = text.replace(/[*_#`>|]/g, '').replace(/₹/g, lang === 'hi' ? '₹' : 'rupees ').slice(0, 900)
  const u = new SpeechSynthesisUtterance(clean)
  u.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
  const want = lang === 'hi' ? ['hi-IN', 'hi'] : ['en-IN', 'en-GB', 'en-US', 'en']
  for (const w of want) {
    const v = voicesCache.find((x) => x.lang.replace('_', '-').startsWith(w))
    if (v) { u.voice = v; break }
  }
  u.rate = 1.02
  window.speechSynthesis.speak(u)
}

export function stopSpeaking() { try { window.speechSynthesis?.cancel() } catch { /* noop */ } }
