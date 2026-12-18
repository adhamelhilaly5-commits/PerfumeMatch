import { HERO_NOTES } from '../utils/notes'

export default function Hero({ t, translate }) {
  return (
    <header className="hero">

      <div className="hero-notes" aria-hidden="true">
        {HERO_NOTES.map(note => (
          <span key={note}>{translate(note)}</span>
        ))}
      </div>

      <img
        src="/Logo.png"
        alt="PerfumeMatch Logo"
        className="brand-logo"
      />

      <h1>PerfumeMatch</h1>

      <div className="ornament" aria-hidden="true" />

      <p className="tagline">
        {t(
          'اكتشف عطرك المثالي',
          'Discover your perfect fragrance'
        )}
      </p>

      <p className="subtitle">
        {t(
          'ترشيحات شخصية مبنية على المكونات التي تحبها.',
          'Personalized recommendations built around the notes you love.'
        )}
      </p>

      <a className="hero-cta" href="#finder">
        {t('ابدأ الآن', 'Start now')}
        <span aria-hidden="true">↓</span>
      </a>

    </header>
  )
}
