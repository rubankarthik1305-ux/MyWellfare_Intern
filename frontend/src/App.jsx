import { useEffect, useRef, useState } from 'react'
import {
  Briefcase,
  CheckCircle2,
  ExternalLink,
  HelpCircle,
  Languages,
  Mic,
  MicOff,
  Send,
  ShieldAlert,
  Sparkles,
  User,
  Volume2,
  XCircle,
} from 'lucide-react'

const OCCUPATIONS = [
  { value: 'daily_wage', en: 'Daily-Wage Worker', hi: 'दैनिक मजदूर' },
  { value: 'artisan', en: 'Artisan / Craftsperson', hi: 'कारीगर / शिल्पकार' },
  { value: 'gig_delivery', en: 'Gig / Delivery Worker', hi: 'गिग / डिलीवरी वर्कर' },
  { value: 'street_vendor', en: 'Street Vendor / Hawker', hi: 'रेहड़ी-पटरी / स्ट्रीट वेंडर' },
  { value: 'self_employed', en: 'Self-Employed', hi: 'स्व-रोजगार' },
  { value: 'construction', en: 'Construction Worker', hi: 'निर्माण श्रमिक' },
  { value: 'domestic_worker', en: 'Domestic Worker', hi: 'घरेलू कामगार' },
  { value: 'agriculture', en: 'Agriculture Worker', hi: 'कृषि श्रमिक' },
  { value: 'other_informal', en: 'Other Informal Work', hi: 'अन्य असंगठित कार्य' },
]

const STARTERS = {
  en: [
    'I am a 28 year old carpenter looking for government schemes and toolkit help.',
    'I am a street vendor in Delhi needing a Rs 10,000 working capital loan.',
    'I am a delivery rider aged 24. Which free skill courses and insurance can I get?',
  ],
  hi: [
    'मैं 30 साल का बढ़ई हूँ और मुझे सरकारी योजना और टूलकिट की मदद चाहिए।',
    'मैं एक स्ट्रीट वेंडर हूँ, मुझे काम के लिए 10,000 रुपये का लोन चाहिए।',
    'मैं 24 साल का डिलीवरी बॉय हूँ, मेरे लिए कौन से मुफ्त कोर्स और बीमा योजनाएं हैं?',
  ],
}

const UI_TEXT = {
  en: {
    title: 'MyWelfare',
    subtitle: 'AI Job & Welfare Mentor (IBM Granite)',
    placeholder: 'Ask about schemes, free courses, loans, or jobs...',
    send: 'Send',
    profileTitle: 'Your Worker Profile',
    age: 'Age',
    occupation: 'Work Type',
    income: 'Annual Income (INR)',
    state: 'State / City',
    saveProfile: 'Update Profile',
    recsTitle: 'Eligible Schemes, Courses & Jobs',
    steps: 'How to Apply',
    docs: 'Documents Needed',
    visitPortal: 'Official Portal',
    privacyNote: 'Privacy: Never share Aadhaar numbers, OTPs, or bank account details.',
    welcome:
      'Namaste! Tell me your age, type of work, and city—or use the mic button to speak. I will find government schemes, free skill courses, loans, and job portals you qualify for.',
  },
  hi: {
    title: 'MyWelfare',
    subtitle: 'रोजगार और सरकारी योजना सलाहकार (IBM Granite)',
    placeholder: 'सरकारी योजना, मुफ्त कोर्स, लोन या रोजगार के बारे में पूछें...',
    send: 'भेजें',
    profileTitle: 'आपकी प्रोफ़ाइल',
    age: 'उम्र',
    occupation: 'कार्य का प्रकार',
    income: 'वार्षिक आय (रुपये)',
    state: 'राज्य / शहर',
    saveProfile: 'प्रोफ़ाइल अपडेट करें',
    recsTitle: 'पात्र योजनाएं, कोर्स और रोजगार',
    steps: 'आवेदन कैसे करें',
    docs: 'आवश्यक दस्तावेज़',
    visitPortal: 'आधिकारिक पोर्टल',
    privacyNote: 'सुरक्षा: कभी भी आधार नंबर, OTP या बैंक खाता नंबर यहाँ साझा न करें।',
    welcome:
      'नमस्ते! मुझे अपनी उम्र, काम का प्रकार और शहर बताएं—या बोलने के लिए माइक बटन दबाएं। मैं आपके लिए सही सरकारी योजनाएं, मुफ्त कोर्स, लोन और रोजगार पोर्टल खोजूँगा।',
  },
}

function getSessionId() {
  const key = 'mywelfare_session_id'
  let id = localStorage.getItem(key)
  if (!id) {
    id = 'worker-' + Math.random().toString(36).slice(2, 10)
    localStorage.setItem(key, id)
  }
  return id
}

export default function App() {
  const [sessionId] = useState(getSessionId)
  const [language, setLanguage] = useState('en')
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [listening, setListening] = useState(false)
  const [health, setHealth] = useState(null)
  const [profile, setProfile] = useState({
    age: '',
    occupation: '',
    annual_income: '',
    state: '',
  })
  const [recommendations, setRecommendations] = useState([])
  const [expandedCard, setExpandedCard] = useState(null)

  const chatEndRef = useRef(null)
  const t = UI_TEXT[language]

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth({ status: 'offline' }))

    fetch(`/api/profile/${sessionId}`)
      .then((r) => r.json())
      .then((p) =>
        setProfile({
          age: p.age ?? '',
          occupation: p.occupation ?? '',
          annual_income: p.annual_income ?? '',
          state: p.state ?? '',
        }),
      )
      .catch(() => {})

    fetch(`/api/recommendations/${sessionId}`)
      .then((r) => r.json())
      .then(setRecommendations)
      .catch(() => {})
  }, [sessionId])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const speakText = (text) => {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = language === 'hi' ? 'hi-IN' : 'en-IN'
    window.speechSynthesis.speak(utterance)
  }

  const toggleVoiceInput = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRec) {
      alert('Speech recognition is not supported in this browser. Try Chrome or Edge.')
      return
    }
    if (listening) return

    const recognition = new SpeechRec()
    recognition.lang = language === 'hi' ? 'hi-IN' : 'en-IN'
    recognition.interimResults = false
    recognition.maxAlternatives = 1

    setListening(true)
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript
      setInput((prev) => (prev ? `${prev} ${transcript}` : transcript))
    }
    recognition.onerror = () => setListening(false)
    recognition.onend = () => setListening(false)
    recognition.start()
  }

  const sendMessage = async (textOverride) => {
    const text = (textOverride ?? input).trim()
    if (!text || loading) return

    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: text }])
    setLoading(true)

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: text, language }),
      })
      const data = await res.json()

      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: data.reply,
          piiWarning: data.pii_warning,
        },
      ])
      if (data.profile) {
        setProfile({
          age: data.profile.age ?? '',
          occupation: data.profile.occupation ?? '',
          annual_income: data.profile.annual_income ?? '',
          state: data.profile.state ?? '',
        })
      }
      if (data.recommendations) {
        setRecommendations(data.recommendations)
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Backend server is not reachable. Start FastAPI on port 8000.',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const saveProfile = async (e) => {
    e.preventDefault()
    const payload = {
      age: profile.age === '' ? null : Number(profile.age),
      occupation: profile.occupation === '' ? null : profile.occupation,
      annual_income: profile.annual_income === '' ? null : Number(profile.annual_income),
      state: profile.state === '' ? null : profile.state,
      preferred_language: language,
    }
    await fetch(`/api/profile/${sessionId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    const recRes = await fetch(`/api/recommendations/${sessionId}`)
    const recs = await recRes.json()
    setRecommendations(recs)
  }

  const statusBadge = (status) => {
    if (status === 'eligible') {
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/20 border border-emerald-400/40 px-2.5 py-0.5 text-xs font-medium text-white">
          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-300" />
          {language === 'hi' ? 'पात्र' : 'Eligible'}
        </span>
      )
    }
    if (status === 'needs_info') {
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-[#dc9750]/25 border border-[#dc9750]/50 px-2.5 py-0.5 text-xs font-medium text-white">
          <HelpCircle className="h-3.5 w-3.5 text-[#dc9750]" />
          {language === 'hi' ? 'जानकारी चाहिए' : 'Needs Info'}
        </span>
      )
    }
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-white/10 border border-white/20 px-2.5 py-0.5 text-xs font-medium text-white">
        <XCircle className="h-3.5 w-3.5 text-white/70" />
        {language === 'hi' ? 'अपात्र' : 'Not Eligible'}
      </span>
    )
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#141e30] text-white">
      {/* Header */}
      <header className="bg-[#dc9750] text-white shadow-md">
        <div className="mx-auto max-w-7xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Briefcase className="h-6 w-6 text-white" />
            <div>
              <h1 className="text-lg font-bold leading-tight text-white">{t.title}</h1>
              <p className="text-xs text-white/90">{t.subtitle}</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span
              className={`text-xs px-2.5 py-1 rounded-full font-medium ${
                health?.ollama?.chat_model_ready
                  ? 'bg-[#141e30]/80 text-white border border-white/30'
                  : 'bg-[#141e30]/70 text-white border border-white/25'
              }`}
            >
              {health?.ollama?.chat_model_ready ? 'Granite Online' : 'Granite Offline (Rule Fallback)'}
            </span>

            <button
              onClick={() => setLanguage((l) => (l === 'en' ? 'hi' : 'en'))}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#141e30] hover:bg-[#1b2840] text-white px-3 py-1.5 text-sm font-medium transition cursor-pointer"
            >
              <Languages className="h-4 w-4 text-[#dc9750]" />
              {language === 'en' ? 'हिन्दी' : 'English'}
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto w-full max-w-7xl flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 p-4">
        {/* Left: Chat Mentor */}
        <section className="lg:col-span-7 flex flex-col bg-[#1b2840] rounded-xl border border-[#2d3e5e] shadow-lg overflow-hidden h-[78vh]">
          <div className="px-4 py-2 bg-[#141e30]/80 border-b border-[#2d3e5e] flex items-center gap-2 text-xs text-white">
            <ShieldAlert className="h-4 w-4 shrink-0 text-[#dc9750]" />
            <span>{t.privacyNote}</span>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            <div className="bg-[#141e30] border border-[#dc9750]/40 rounded-xl p-3.5 text-sm text-white">
              <div className="flex items-center gap-1.5 font-semibold text-[#dc9750] mb-1">
                <Sparkles className="h-4 w-4" />
                {t.title}
              </div>
              <p className="text-white">{t.welcome}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {STARTERS[language].map((s, idx) => (
                  <button
                    key={idx}
                    onClick={() => sendMessage(s)}
                    className="text-left text-xs bg-[#1b2840] hover:bg-[#dc9750] border border-[#dc9750]/50 text-white rounded-lg px-2.5 py-1.5 transition cursor-pointer"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>

            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}
              >
                {m.piiWarning && (
                  <div className="mb-1.5 max-w-[85%] rounded-lg bg-red-900/50 border border-red-400/50 px-3 py-2 text-xs text-white">
                    {m.piiWarning}
                  </div>
                )}
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap text-white ${
                    m.role === 'user'
                      ? 'bg-[#dc9750] rounded-br-sm'
                      : 'bg-[#141e30] border border-[#2d3e5e] rounded-bl-sm'
                  }`}
                >
                  {m.content}
                  {m.role === 'assistant' && (
                    <button
                      onClick={() => speakText(m.content)}
                      className="mt-2 flex items-center gap-1 text-xs text-[#dc9750] hover:underline cursor-pointer"
                    >
                      <Volume2 className="h-3.5 w-3.5" />
                      {language === 'hi' ? 'सुनें' : 'Listen'}
                    </button>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="text-xs text-white/80 italic">
                {language === 'hi' ? 'IBM Granite सोच रहा है...' : 'IBM Granite is thinking...'}
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              sendMessage()
            }}
            className="p-3 border-t border-[#2d3e5e] bg-[#141e30] flex items-center gap-2"
          >
            <button
              type="button"
              onClick={toggleVoiceInput}
              title="Voice Input"
              className={`p-2.5 rounded-lg border transition cursor-pointer ${
                listening
                  ? 'bg-red-600 text-white border-red-600 animate-pulse'
                  : 'bg-[#1b2840] text-white border-[#2d3e5e] hover:border-[#dc9750]'
              }`}
            >
              {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
            </button>

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={t.placeholder}
              className="flex-1 rounded-lg border border-[#2d3e5e] bg-[#1b2840] text-white placeholder-white/60 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#dc9750]"
            />

            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#dc9750] hover:bg-[#c7823d] disabled:opacity-50 px-4 py-2 text-sm font-medium text-white transition cursor-pointer"
            >
              <Send className="h-4 w-4" />
              {t.send}
            </button>
          </form>
        </section>

        {/* Right: Profile & Deterministic Recommendations */}
        <aside className="lg:col-span-5 space-y-4 overflow-y-auto lg:h-[78vh] pr-1">
          {/* Profile Card */}
          <form
            onSubmit={saveProfile}
            className="bg-[#1b2840] rounded-xl border border-[#2d3e5e] shadow-lg p-4 space-y-3"
          >
            <div className="flex items-center gap-2 font-semibold text-white">
              <User className="h-4 w-4 text-[#dc9750]" />
              {t.profileTitle}
            </div>

            <div className="grid grid-cols-2 gap-2.5 text-sm">
              <div>
                <label className="block text-xs text-white/80 mb-1">{t.age}</label>
                <input
                  type="number"
                  min="14"
                  max="100"
                  value={profile.age}
                  onChange={(e) => setProfile({ ...profile, age: e.target.value })}
                  className="w-full rounded-lg border border-[#2d3e5e] bg-[#141e30] text-white px-2.5 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-[#dc9750]"
                />
              </div>

              <div>
                <label className="block text-xs text-white/80 mb-1">{t.income}</label>
                <input
                  type="number"
                  min="0"
                  value={profile.annual_income}
                  onChange={(e) => setProfile({ ...profile, annual_income: e.target.value })}
                  className="w-full rounded-lg border border-[#2d3e5e] bg-[#141e30] text-white px-2.5 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-[#dc9750]"
                />
              </div>

              <div>
                <label className="block text-xs text-white/80 mb-1">{t.occupation}</label>
                <select
                  value={profile.occupation}
                  onChange={(e) => setProfile({ ...profile, occupation: e.target.value })}
                  className="w-full rounded-lg border border-[#2d3e5e] bg-[#141e30] text-white px-2.5 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-[#dc9750]"
                >
                  <option value="">-- Select --</option>
                  {OCCUPATIONS.map((occ) => (
                    <option key={occ.value} value={occ.value}>
                      {language === 'hi' ? occ.hi : occ.en}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs text-white/80 mb-1">{t.state}</label>
                <input
                  type="text"
                  value={profile.state}
                  onChange={(e) => setProfile({ ...profile, state: e.target.value })}
                  placeholder="e.g., Delhi"
                  className="w-full rounded-lg border border-[#2d3e5e] bg-[#141e30] text-white placeholder-white/50 px-2.5 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-[#dc9750]"
                />
              </div>
            </div>

            <button
              type="submit"
              className="w-full rounded-lg bg-[#dc9750] hover:bg-[#c7823d] text-white text-xs font-semibold py-2 transition cursor-pointer"
            >
              {t.saveProfile}
            </button>
          </form>

          {/* Recommendations List */}
          <div className="space-y-2.5">
            <h2 className="text-sm font-semibold text-white px-1">{t.recsTitle}</h2>
            {recommendations.map((rec) => {
              const isOpen = expandedCard === rec.scheme_id
              return (
                <div
                  key={rec.scheme_id}
                  className="bg-[#1b2840] rounded-xl border border-[#2d3e5e] shadow-lg p-3.5 space-y-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <button
                      onClick={() => setExpandedCard(isOpen ? null : rec.scheme_id)}
                      className="text-left font-semibold text-sm text-white hover:text-[#dc9750] cursor-pointer"
                    >
                      {language === 'hi' ? rec.title_hi : rec.title}
                    </button>
                    {statusBadge(rec.status)}
                  </div>

                  <p className="text-xs text-white/85">{rec.reasons.join(' ')}</p>

                  {isOpen && (
                    <div className="pt-2 border-t border-[#2d3e5e] space-y-2 text-xs text-white/90">
                      <div>
                        <span className="font-semibold text-[#dc9750]">{t.docs}:</span>
                        <ul className="list-disc pl-4 mt-1 space-y-0.5">
                          {rec.required_documents.map((d, i) => (
                            <li key={i}>{d}</li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <span className="font-semibold text-[#dc9750]">{t.steps}:</span>
                        <ol className="list-decimal pl-4 mt-1 space-y-0.5">
                          {rec.application_steps.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ol>
                      </div>
                    </div>
                  )}

                  <div className="flex items-center justify-between pt-1">
                    <button
                      onClick={() => setExpandedCard(isOpen ? null : rec.scheme_id)}
                      className="text-xs text-[#dc9750] hover:underline cursor-pointer"
                    >
                      {isOpen
                        ? language === 'hi'
                          ? 'कम दिखाएं'
                          : 'Hide details'
                        : language === 'hi'
                          ? 'आवेदन चरण देखें'
                          : 'View steps & documents'}
                    </button>
                    <a
                      href={rec.official_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-white hover:text-[#dc9750] hover:underline"
                    >
                      {t.visitPortal}
                      <ExternalLink className="h-3 w-3 text-[#dc9750]" />
                    </a>
                  </div>
                </div>
              )
            })}
          </div>
        </aside>
      </main>
    </div>
  )
}
