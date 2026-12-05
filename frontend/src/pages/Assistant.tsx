import { AlertTriangle, Loader2, Mic, Send, Square, Trash2, Volume2, VolumeX } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { ApprovalCard } from '../components/ApprovalCard'
import { Pipeline, ResultCard } from '../components/ResultCards'
import { api, uid } from '../lib/api'
import { ChatMsg, useApp } from '../lib/store'
import { speak, stopSpeaking, useVoiceInput } from '../lib/voice'

const SUGGEST = {
  en: ["Give me today's operations briefing", 'Customers overdue beyond 60 days', 'Prepare follow-up reminders for customers overdue beyond 60 days',
    'GST 3B is due in 3 days — send reminder to our CA', 'Which inventory has been sitting for more than 60 days?', 'Which purchase orders are delayed?',
    'Vehicle documents expiring this month', "Generate today's end-of-day FinOps report"],
  hi: ['आज की ऑपरेशंस ब्रीफिंग दो', '60 दिन से ज़्यादा बकाया ग्राहक दिखाओ', '60 दिन से ज़्यादा बकाया ग्राहकों को रिमाइंडर भेजो',
    'CA को GST 3B का रिमाइंडर भेजो', '60 दिन से पुराना स्टॉक कौन सा है?', 'आज की रिपोर्ट बनाओ'],
}

export default function Assistant() {
  const { me, lang, autoSpeak, setAutoSpeak, messages, setMessages, sessionId, route, refreshPending, toast } = useApp()
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const endRef = useRef<HTMLDivElement>(null)
  const handled = useRef<string>('')

  const send = async (msg: string) => {
    const q = msg.trim()
    if (!q || busy) return
    setText('')
    const pendingId = uid()
    setMessages((m) => [...m, { id: uid(), role: 'user', text: q }, { id: pendingId, role: 'assistant', text: '', pending: true }])
    setBusy(true)
    try {
      const r = await api('/chat', { body: { message: q, lang, session_id: sessionId } })
      setMessages((m) => m.map((x) => (x.id === pendingId ? { id: pendingId, role: 'assistant', text: r.reply, data: r } : x)))
      if (autoSpeak) speak(r.speak || r.reply, r.lang || lang)
      if (r.approvals?.length) refreshPending()
    } catch (e: any) {
      setMessages((m) => m.map((x) => (x.id === pendingId ? { id: pendingId, role: 'assistant', text: `⚠️ ${e.message}`, data: { error: true } } : x)))
    } finally { setBusy(false) }
  }

  const voice = useVoiceInput(lang, (t) => send(t))

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [messages, voice.interim])

  // deep links: #/assistant?mic=1 (centre mic button) or ?q=briefing (home button)
  useEffect(() => {
    const sig = route.query.toString()
    if (!sig || handled.current === sig) return
    handled.current = sig
    if (route.query.get('q') === 'briefing') send(lang === 'hi' ? 'आज की ऑपरेशंस ब्रीफिंग दो' : "Give me today's operations briefing")
    else if (route.query.get('mic')) { voice.listening ? voice.stop() : voice.start() }
  }, [route]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => () => stopSpeaking(), [])

  return (
    <div className="flex h-[calc(100dvh-57px-76px)] flex-col md:h-[calc(100dvh-3rem)]">
      <div className="flex items-center justify-between gap-2 py-3">
        <div className="min-w-0">
          <h1 className="text-lg font-bold md:text-2xl">Ask VoicePilot</h1>
          <p className="truncate text-xs text-slate-500">{me?.engine === 'gemini' ? 'Gemini function calling' : 'Offline demo engine (add GEMINI_API_KEY for Gemini)'} · {lang === 'hi' ? 'हिंदी' : 'English / Hinglish'}</p>
        </div>
        <div className="flex gap-1.5">
          <button className="btn-ghost min-h-[40px] px-3" onClick={() => { setAutoSpeak(!autoSpeak); stopSpeaking() }} title="Speak replies">
            {autoSpeak ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}</button>
          {messages.length > 0 && <button className="btn-ghost min-h-[40px] px-3" onClick={() => { setMessages([]); stopSpeaking() }} title="Clear"><Trash2 className="h-4 w-4" /></button>}
        </div>
      </div>

      <div className="no-scrollbar -mx-4 flex-1 space-y-4 overflow-y-auto px-4 pb-4 md:mx-0 md:px-0">
        {messages.length === 0 && (
          <div className="pt-4">
            <p className="mb-3 text-sm text-slate-500">{lang === 'hi' ? 'माइक दबाकर बोलें या नीचे से चुनें:' : 'Tap the mic and speak, or try one of these:'}</p>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {SUGGEST[lang].map((s) => (
                <button key={s} onClick={() => send(s)} className="card p-3 text-left text-sm font-medium hover:border-brand-500 active:scale-[.99]">{s}</button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m) => <Bubble key={m.id} m={m} lang={lang} />)}
        {voice.listening && (
          <div className="flex justify-end"><div className="max-w-[85%] rounded-2xl rounded-br-md border-2 border-dashed border-brand-500 px-4 py-2 text-sm italic text-slate-500">{voice.interim || (lang === 'hi' ? 'सुन रहा हूं…' : 'Listening…')}</div></div>
        )}
        <div ref={endRef} />
      </div>

      {voice.error && (
        <div className="mb-2 flex items-start gap-2 rounded-xl bg-amber-50 p-3 text-xs text-amber-900 dark:bg-amber-950 dark:text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0" /><span className="flex-1">{voice.error}</span><button onClick={() => voice.setError(null)} className="font-semibold">OK</button>
        </div>
      )}
      {messages.length > 0 && (
        <div className="no-scrollbar -mx-4 mb-2 flex gap-2 overflow-x-auto px-4 md:mx-0 md:px-0">
          {SUGGEST[lang].slice(0, 6).map((s) => <button key={s} onClick={() => send(s)} className="chip shrink-0 bg-white py-2 text-slate-700 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-200 dark:ring-slate-800">{s}</button>)}
        </div>
      )}
      <form className="flex items-end gap-2 pb-3" onSubmit={(e) => { e.preventDefault(); send(text) }}>
        <div className="relative">
          {voice.listening && <span className="mic-ring absolute inset-0 rounded-full bg-rose-500" />}
          <button type="button" aria-label={voice.listening ? 'Stop' : 'Speak'} onClick={() => (voice.listening ? voice.stop() : voice.start())}
            className={`relative flex h-12 w-12 items-center justify-center rounded-full text-white shadow ${voice.listening ? 'bg-rose-600' : 'bg-brand-700'}`}>
            {voice.listening ? <Square className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          </button>
        </div>
        <input className="input flex-1 rounded-full px-4" placeholder={lang === 'hi' ? 'अपना सवाल लिखें…' : 'Type a question or command…'} value={text}
          onChange={(e) => setText(e.target.value)} enterKeyHint="send" />
        <button type="submit" className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-white shadow disabled:opacity-40" disabled={!text.trim() || busy} aria-label="Send">
          {busy ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
        </button>
      </form>
    </div>
  )
}

function Bubble({ m, lang }: { m: ChatMsg; lang: 'en' | 'hi' }) {
  if (m.role === 'user') {
    return <div className="flex justify-end"><div className="max-w-[85%] rounded-2xl rounded-br-md bg-brand-700 px-4 py-2.5 text-sm text-white">{m.text}</div></div>
  }
  if (m.pending) {
    return <div className="flex items-center gap-2 text-sm text-slate-500"><Loader2 className="h-4 w-4 animate-spin" />{lang === 'hi' ? 'डेटा देख रहा हूं…' : 'Checking live data…'}</div>
  }
  const d = m.data || {}
  return (
    <div className="space-y-2.5">
      <div className="card max-w-[95%] px-4 py-3 text-sm leading-relaxed">
        <p className="whitespace-pre-line">{m.text.replace(/\*\*/g, '')}</p>
        <div className="mt-2 flex items-center gap-3">
          <button className="text-xs font-semibold text-brand-700 dark:text-brand-100" onClick={() => speak(d.speak || m.text, d.lang || lang)}>▶ Play</button>
          {d.steps && <Pipeline steps={d.steps} engine={d.engine} />}
        </div>
        {d.warning && <p className="mt-2 text-xs text-amber-600">{d.warning}</p>}
      </div>
      {d.cards?.map((c: any, i: number) => <ResultCard key={i} card={c} />)}
      {d.approvals?.map((a: any) => <ApprovalCard key={a.id} approval={a} />)}
    </div>
  )
}
