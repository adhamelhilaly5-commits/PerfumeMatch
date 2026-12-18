import { useState, useEffect, useRef } from 'react'
import './App.css'
import Navbar from './components/Navbar'
import Hero from './components/Hero'
import PreferenceForm from './components/PreferenceForm'
import HowItWorks from './components/HowItWorks'
import Results from './components/Results'
import Footer from './components/Footer'
import { POPULAR_NOTES, normalize } from './utils/notes'
import { makeTranslators } from './utils/translators'

// نوتات شائعة للاختيار السريع + كلمات الديكور في الهيرو
function App() {
  const [language, setLanguage] = useState('ar')
  const [mode, setMode] = useState('personal')
  const [perfume, setPerfume] = useState('')
  const [suggestions, setSuggestions] = useState([])
  const [selectedPerfume, setSelectedPerfume] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [scrolled, setScrolled] = useState(false)

  const [options, setOptions] = useState({
    notes: [],
    genders: [],
    seasons: [],
    times: [],
    occasions: [],
    styles: []
  })

  const [preferences, setPreferences] = useState({
    liked_notes: '',
    disliked_notes: '',
    gender: '',
    season: '',
    time: '',
    occasion: '',
    style: '',
    extra: ''
  })

  const resultsRef = useRef(null)

  const ar = language === 'ar'

  const t = (arabic, english) =>
    ar ? arabic : english

  // ---- اقتراحات البحث (autocomplete) ----
  useEffect(() => {
    const query = perfume.trim()

    if (mode !== 'similar' || query.length < 2 || selectedPerfume) {
      setSuggestions([])
      return
    }

    const controller = new AbortController()

    const timer = setTimeout(async () => {
      try {
        const response = await fetch(
          `/api/suggestions?q=${encodeURIComponent(query)}`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error('Search failed')
        }

        const data = await response.json()
        setSuggestions(data)
      } catch (err) {
        if (err.name !== 'AbortError') {
          setSuggestions([])
        }
      }
    }, 250)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [perfume, selectedPerfume, mode])

  // ---- تحميل الاختيارات ----
  useEffect(() => {
    fetch('/api/preferences')
      .then(response => {
        if (!response.ok) {
          throw new Error('Could not load preferences')
        }
        return response.json()
      })
      .then(setOptions)
      .catch(err => setError(err.message))
  }, [])

  // ---- اللغة والاتجاه ----
  useEffect(() => {
    document.documentElement.lang = language
    document.documentElement.dir =
      ar ? 'rtl' : 'ltr'
  }, [language, ar])

  // ---- ظل الناف بار عند السكرول ----
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12)
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  // ---- النزول للنتايج أول ما تبدأ/تظهر ----
  useEffect(() => {
    if ((loading || result) && resultsRef.current) {
      resultsRef.current.scrollIntoView({
        behavior: 'smooth',
        block: 'start'
      })
    }
  }, [loading, result])

  const { translate, translateReason, translateError } = makeTranslators(ar)

  function updatePreference(key, value) {
    setPreferences(previous => ({
      ...previous,
      [key]: value
    }))
  }

  function noteList(key) {
    return preferences[key]
      .split(/[,،]/)
      .map(value => value.trim())
      .filter(Boolean)
  }

  function addNote(key, note) {
    if (!note) return

    const current = noteList(key)

    if (!current.some(
      value => normalize(value).toLowerCase() ===
        note.toLowerCase()
    )) {
      updatePreference(
        key,
        [...current, translate(note)].join(', ')
      )
    }
  }

  function removeNote(key, note) {
    updatePreference(
      key,
      noteList(key).filter(value => value !== note).join(', ')
    )
  }

  function changeMode(value) {
    setMode(value)
    setResult(null)
    setError('')
  }

  async function findPerfume(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      let response

      if (mode === 'personal') {
        const payload = {
          ...preferences,
          liked_notes: normalize(preferences.liked_notes),
          disliked_notes: normalize(preferences.disliked_notes),
          extra: normalize(preferences.extra)
        }

        response = await fetch('/api/recommend', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify(payload)
        })

      } else {
        if (!selectedPerfume) {
          throw new Error(
            t(
              'اختر عطراً من قائمة الاقتراحات',
              'Select a perfume from the suggestions'
            )
          )
        }

        response = await fetch(
          `/api/similar?id=${encodeURIComponent(selectedPerfume.id)}`
        )
      }

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.message || 'Search failed')
      }

      setResult(data)

    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const fields = [
    ['gender', t('تصنيف العطر', 'Fragrance Gender'), options.genders || []],
    ['season', t('فصل السنة', 'Season'), options.seasons],
    ['time', t('وقت الاستخدام', 'Time of Day'), options.times],
    ['occasion', t('المناسبة', 'Occasion'), options.occasions],
    ['style', t('نوع الرائحة', 'Fragrance Style'), options.styles]
  ]

  const popular = POPULAR_NOTES.filter(
    note => options.notes.includes(note)
  )

  function renderTags(key, className) {
    return (
      <div className="tags">
        {noteList(key).map(note => (
          <span className={'tag ' + className} key={note}>
            {note}
            <button
              type="button"
              aria-label={t('إزالة', 'Remove') + ' ' + note}
              onClick={() => removeNote(key, note)}
            >
              ×
            </button>
          </span>
        ))}
      </div>
    )
  }

  function renderNoteSelect(key, label) {
    return (
      <select
        aria-label={label}
        value=""
        onChange={e => addNote(key, e.target.value)}
      >
        <option value="">{label}</option>

        {options.notes.map(note => (
          <option key={note} value={note}>
            {translate(note)}
          </option>
        ))}
      </select>
    )
  }

  return (
    <div
      className="app"
      dir={ar ? 'rtl' : 'ltr'}
      lang={language}
    >

      {/* خلفية متحركة ناعمة */}
      <div className="ambient" aria-hidden="true">
        <span /><span /><span />
      </div>

      {/* ---------- Navbar ---------- */}
        <Navbar ar={ar} setLanguage={setLanguage} scrolled={scrolled} />


      <main id="top">

        {/* ---------- Hero ---------- */}
        <Hero t={t} translate={translate} />


        {/* ---------- Mode switch ---------- */}
        <div className="mode-switch" id="finder">

          <button
            type="button"
            disabled={loading}
            className={mode === 'personal' ? 'active' : ''}
            onClick={() => changeMode('personal')}
          >
            {t(
              'اكتشف عطرك المثالي',
              'Find My Perfect Perfume'
            )}
          </button>

          <button
            type="button"
            disabled={loading}
            className={mode === 'similar' ? 'active' : ''}
            onClick={() => changeMode('similar')}
          >
            {t(
              'ابحث عن عطور مشابهة',
              'Find Similar Perfumes'
            )}
          </button>

        </div>

        {/* ---------- Form + Aside ---------- */}
        <div className="workspace">

        <PreferenceForm t={t} mode={mode} perfume={perfume} setPerfume={setPerfume} suggestions={suggestions} setSuggestions={setSuggestions} setSelectedPerfume={setSelectedPerfume} setResult={setResult} loading={loading} preferences={preferences} setPreferences={setPreferences} updatePreference={updatePreference} addNote={addNote} renderTags={renderTags} renderNoteSelect={renderNoteSelect} popular={popular} fields={fields} findPerfume={findPerfume} translate={translate} />


        <HowItWorks t={t} perfume={perfume} />


        </div>

        {error && (
          <p className="error" key={error}>
            {translateError(error)}
          </p>
        )}

        {/* ---------- Results ---------- */}
        <Results t={t} mode={mode} perfume={perfume} result={result} loading={loading} preferences={preferences} resultsRef={resultsRef} translate={translate} translateReason={translateReason} />
      </main>

      {/* ---------- Footer ---------- */}
            {/* ---------- Footer ---------- */}
        <Footer t={t} />


    </div>
  )
}

export default App