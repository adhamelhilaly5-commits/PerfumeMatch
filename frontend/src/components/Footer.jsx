
export default function Footer({ t }) {
  return (
    <footer>
      <p className="footer-brand">PerfumeMatch</p>

      <p>
        {t(
          'اكتشف عطرك المميز.',
          'Find your signature scent.'
        )}
      </p>

      <p className="copyright">
        © {new Date().getFullYear()}{' '}
        {t('جميع الحقوق محفوظة لـ', 'All rights reserved to')}{' '}
        <bdi>Adham Mohamed Abdelati</bdi>
      </p>

      <a
        className="footer-mail"
        href="mailto:adhamelhilaly5@gmail.com"
        dir="ltr"
      >
        adhamelhilaly5@gmail.com
      </a>
    </footer>
  )
}
