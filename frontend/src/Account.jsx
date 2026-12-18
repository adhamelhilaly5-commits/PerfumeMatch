import { useEffect, useState, useSyncExternalStore } from 'react'
import './account.css'

// الجلسة: التوكن اللي الباك بيرجعه
const listeners = new Set()
let session = null
try { session = JSON.parse(localStorage.getItem('pm_user')) } catch { /* تخزين غير متاح */ }

function setSession(next) {
  session = next
  if (next) localStorage.setItem('pm_user', JSON.stringify(next))
  else localStorage.removeItem('pm_user')
  listeners.forEach(notify => notify())
}

const subscribe = notify => {
  listeners.add(notify)
  return () => listeners.delete(notify)
}

// كل طلبات /api بتتبعت بالتوكن، ولو الجلسة انتهت يرجع لصفحة الدخول
const rawFetch = window.fetch.bind(window)
window.fetch = async (input, options = {}) => {
  if (typeof input !== 'string' || !input.startsWith('/api/')) return rawFetch(input, options)
  const url = input === '/api/recommend' ? '/api/recommendation' : input
  const headers = new Headers(options.headers)
  if (session) headers.set('Authorization', `Bearer ${session.token}`)
  const res = await rawFetch(url, { ...options, headers })
  if (res.status === 401 && !url.startsWith('/api/auth/') && session) setSession(null)
  return res
}

async function api(url, method = 'GET', body) {
  const res = await fetch(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body && JSON.stringify(body)
  })
  const data = await res.json().catch(() => ({ message: 'Server unavailable' }))
  if (!res.ok) throw new Error(data.message || 'Server unavailable')
  return data
}

function useUser() {
  return useSyncExternalStore(subscribe, () => session)
}

// بيتابع لغة الموقع
function useT() {
  const lang = useSyncExternalStore(
    notify => {
      const observer = new MutationObserver(notify)
      observer.observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] })
      return () => observer.disconnect()
    },
    () => document.documentElement.lang
  )
  return (arabic, english) => (lang === 'en' ? english : arabic)
}

const FIELDS = [
  ['concentration', 'التركيز', 'Concentration'],
  ['family', 'العائلة العطرية', 'Family'],
  ['top_notes', 'قمة العطر', 'Top notes'],
  ['heart_notes', 'قلب العطر', 'Heart notes'],
  ['base_notes', 'قاعدة العطر', 'Base notes'],
  ['notes', 'المكونات', 'Notes'],
  ['seasons', 'الفصول', 'Seasons'],
  ['times_of_day', 'وقت الاستخدام', 'Time of day'],
  ['description', 'الوصف', 'Description']
]

// صفحة تفاصيل العطر
function Details({ perfume, t, onClose }) {
  return (
    <dialog className="details" ref={el => { if (el && !el.open) el.showModal() }} onClose={onClose}>
      <button type="button" onClick={onClose}>✕</button>
      {perfume.image_url && <img src={perfume.image_url} alt={perfume.name} />}
      <h2>{perfume.name}</h2>
      <p>{perfume.house}</p>
      <dl>
        {FIELDS.filter(([key]) => perfume[key]).map(([key, arabic, english]) => (
          <div key={key}>
            <dt>{t(arabic, english)}</dt>
            <dd dir="auto">{perfume[key].replace(/[[\]'"]/g, '')}</dd>
          </div>
        ))}
      </dl>
    </dialog>
  )
}

export function CardActions({ name, house }) {
  const user = useUser()
  const t = useT()
  const [value, setValue] = useState('')
  const [note, setNote] = useState('')
  const [details, setDetails] = useState(null)

  async function showDetails() {
    try {
      setDetails(await api(`/api/perfume?${new URLSearchParams({ name, house })}`))
    } catch (err) { setNote(err.message) }
  }

  async function react(next) {
    if (!user) return setNote(t('سجّل الدخول أولاً', 'Log in first'))
    try {
      await api('/api/me/react', 'POST', { name, house, value: next })
      setValue(next)
      setNote('')
    } catch (err) { setNote(err.message) }
  }

  return (
    <div className="card-actions">
      {[['like', '👍'], ['dislike', '👎']].map(([key, icon]) => (
        <button type="button" key={key} aria-label={key} aria-pressed={value === key}
          onClick={() => react(key)}>{icon}</button>
      ))}
      <button type="button" onClick={showDetails}>{t('التفاصيل', 'Details')}</button>
      <small>{note}</small>
      {details && <Details perfume={details} t={t} onClose={() => setDetails(null)} />}
    </div>
  )
}

export function SavedPreferences({ value, onLoad }) {
  const user = useUser()
  const t = useT()
  const [note, setNote] = useState('')
  if (!user) return null

  const run = task => task().catch(err => setNote(err.message))

  return (
    <div className="card-actions">
      <button type="button" onClick={() => run(async () => {
        await api('/api/me/preferences', 'PUT', value)
        setNote(t('تم الحفظ', 'Saved'))
      })}>{t('احفظ تفضيلاتي', 'Save preferences')}</button>
      <button type="button" onClick={() => run(async () => {
        const { preferences } = await api('/api/me')
        if (preferences) onLoad(preferences)
        else setNote(t('لا توجد تفضيلات محفوظة', 'Nothing saved yet'))
      })}>{t('استرجعها', 'Load')}</button>
      <small>{note}</small>
    </div>
  )
}

function Admin({ t, setNote }) {
  const [feedback, setFeedback] = useState([])
  const [query, setQuery] = useState('')
  const [found, setFound] = useState([])
  const run = task => task().catch(err => setNote(err.message))
  const load = () => run(async () => setFeedback(await api('/api/admin/feedback')))
  useEffect(() => { load() }, [])

  async function search(text) {
    setQuery(text)
    const res = await fetch(`/api/suggestions?q=${encodeURIComponent(text)}`)
    setFound((await res.json()).slice(0, 5))
  }

  function add(e) {
    e.preventDefault()
    const form = e.target
    run(async () => {
      await api('/api/admin/perfumes', 'POST', Object.fromEntries(new FormData(form)))
      form.reset()
      setNote(t('تمت الإضافة', 'Added'))
    })
  }

  return (
    <>
      <h4>{t('الآراء المنتظرة', 'Pending feedback')}</h4>
      {feedback.map(item => (
        <div className="row" key={item.id}>
          <span>{item.text}</span>
          {[['accepted', '✓'], ['rejected', '✕']].map(([status, icon]) => (
            <button key={status} aria-label={status} onClick={() => run(async () => {
              await api(`/api/admin/feedback/${item.id}`, 'PATCH', { status })
              load()
            })}>{icon}</button>
          ))}
        </div>
      ))}

      <h4>{t('إضافة عطر', 'Add perfume')}</h4>
      <form onSubmit={add}>
        <input name="name" placeholder="Name" required />
        <input name="house" placeholder="Brand" required />
        <input name="notes" placeholder="Notes: vanilla, musk" required />
        <input name="family" placeholder="Family" />
        <select name="gender" required defaultValue="">
          <option value="" disabled>{t('تصنيف العطر', 'Fragrance Gender')}</option>
          <option value="men">{t('رجالي', 'Men')}</option>
          <option value="women">{t('حريمي', 'Women')}</option>
          <option value="unisex">{t('للجنسين', 'Unisex')}</option>
        </select>
        <input name="image_url" placeholder="Image URL" />
        <button>{t('إضافة', 'Add')}</button>
      </form>

      <h4>{t('حذف عطر', 'Delete perfume')}</h4>
      <input value={query} placeholder={t('ابحث بالاسم', 'Search by name')}
        onChange={e => run(() => search(e.target.value))} />
      {found.map(item => (
        <div className="row" key={item.id}>
          <span>{item.name} ({item.house})</span>
          <button onClick={() => {
            if (!window.confirm(t('تأكيد الحذف؟', 'Delete this perfume?'))) return
            run(async () => {
              await api(`/api/admin/perfumes/${item.id}`, 'DELETE')
              setFound(list => list.filter(p => p.id !== item.id))
            })
          }}>🗑</button>
        </div>
      ))}
    </>
  )
}

const ERRORS = {
  'Wrong email or password': 'الإيميل أو كلمة السر غلط',
  'Email already registered': 'الإيميل ده مسجل قبل كده',
  'Invalid email or password': 'اكتب إيميل صحيح وكلمة سر 6 حروف على الأقل',
  'Server unavailable': 'السيرفر مش شغال، شغّل الـ backend',
  'Firestore unavailable': 'الخدمة مؤقتًا غير متاحة بسبب حد قاعدة البيانات المجانية',
  'Login temporarily unavailable because the free Firestore quota is exhausted.':
    'محاولة تسجيل الدخول مؤقتة غير متاحة لأن الحد المجاني للبيانات انتهى'
}

function LoginPage() {
  const [lang, setLang] = useState('ar')
  const [signup, setSignup] = useState(false)
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const t = (arabic, english) => (lang === 'en' ? english : arabic)

  async function submit(e) {
    e.preventDefault()
    const form = Object.fromEntries(new FormData(e.target))
    setBusy(true)
    setNote('')
    try {
      setSession(await api(`/api/auth/${signup ? 'register' : 'login'}`, 'POST', form))
    } catch (err) {
      setNote(t(ERRORS[err.message] || err.message, err.message))
      setBusy(false)
    }
  }

  return (
    <div className="auth-page" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
      <button type="button" className="auth-lang" onClick={() => setLang(lang === 'ar' ? 'en' : 'ar')}>
        {t('English', 'العربية')}
      </button>
      <div className="auth-card">
        <img src="/Logo.png" alt="" />
        <h1>PerfumeMatch</h1>
        <p>{signup ? t('أنشئ حسابك', 'Create your account') : t('سجّل الدخول للمتابعة', 'Log in to continue')}</p>
        <form onSubmit={submit}>
          <input name="email" type="email" autoComplete="email" placeholder={t('الإيميل', 'Email')} required />
          <input name="password" type="password" minLength="6" required
            autoComplete={signup ? 'new-password' : 'current-password'}
            placeholder={t('كلمة السر', 'Password')} />
          <button disabled={busy}>{signup ? t('إنشاء حساب', 'Register') : t('دخول', 'Log in')}</button>
        </form>
        <button type="button" className="auth-switch" onClick={() => { setSignup(!signup); setNote('') }}>
          {signup ? t('عندك حساب؟ سجّل دخول', 'Have an account? Log in') : t('معندكش حساب؟ اعمل حساب', 'New here? Create an account')}
        </button>
        <small role="alert">{note}</small>
      </div>
    </div>
  )
}

function AccountPanel({ user }) {
  const t = useT()
  const [open, setOpen] = useState(false)
  const [admin, setAdmin] = useState(false)
  const [note, setNote] = useState('')

  useEffect(() => {
    api('/api/me').then(d => setAdmin(d.admin)).catch(err => setNote(err.message))
  }, [user])

  async function sendFeedback(e) {
    e.preventDefault()
    const form = e.target
    try {
      await api('/api/feedback', 'POST', { text: form.text.value })
      form.reset()
      setNote(t('شكراً لرأيك', 'Thanks for your feedback'))
    } catch (err) { setNote(err.message) }
  }

  return (
    <div className="account">
      {open && (
        <div className="account-box">
          <b dir="ltr">{user.email}</b>
          <form onSubmit={sendFeedback}>
            <textarea name="text" rows="3" required placeholder={t('رأيك يهمنا', 'Your feedback')} />
            <button>{t('إرسال', 'Send')}</button>
          </form>
          {admin && <Admin t={t} setNote={setNote} />}
          <button onClick={() => setSession(null)}>{t('تسجيل الخروج', 'Log out')}</button>
          <small role="status">{note}</small>
        </div>
      )}
      <button className="account-toggle" onClick={() => setOpen(!open)}>
        {open ? '✕' : t('حسابي', 'Account')}
      </button>
    </div>
  )
}

// الموقع مش بيظهر غير بعد تسجيل الدخول
export default function AuthGate({ children }) {
  const user = useUser()
  if (!user) return <LoginPage />
  return (
    <>
      {children}
      <AccountPanel key={user.email} user={user} />
    </>
  )
}