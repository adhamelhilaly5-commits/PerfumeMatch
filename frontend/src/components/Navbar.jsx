
export default function Navbar({ ar, setLanguage, scrolled }) {
  return (
    <nav className={'topbar' + (scrolled ? ' scrolled' : '')}>

      <a className="brand" href="#top">
        <img src="/Logo.png" alt="" />
        <span>PerfumeMatch</span>
      </a>

      <button
        type="button"
        className="lang-toggle"
        onClick={() => setLanguage(ar ? 'en' : 'ar')}
      >
        {ar ? 'English' : 'العربية'}
      </button>

    </nav>
  )
}
