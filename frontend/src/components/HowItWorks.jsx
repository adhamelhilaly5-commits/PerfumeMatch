
export default function HowItWorks({ t, perfume }) {
  const steps = [
    {
      title: t('اختر ذوقك', 'Pick your taste'),
      text: t(
        'حدّد المكونات التي تحبها، والموسم والمناسبة ونوع الرائحة.',
        'Choose the notes you love, plus season, occasion and style.'
      )
    },
    {
      title: t('نحلّل المكونات', 'We analyze the notes'),
      text: t(
        'نقارن هرم العطر (القمة والقلب والقاعدة) بذوقك باستخدام التشابه الحسابي.',
        'We compare each fragrance pyramid (top, heart, base) with your taste using cosine similarity.'
      )
    },
    {
      title: t('استلم ترشيحاتك', 'Get your matches'),
      text: t(
        'عطور مرتبة بنسبة التوافق، مع بدائل وأماكن شراء.',
        'Perfumes ranked by match score, with alternatives and where to buy.'
      )
    }
  ]

  return (
    <aside className="aside">

      <h3>{t('كيف يعمل؟', 'How it works')}</h3>

      <ol className="steps">
        {steps.map((step, i) => (
          <li key={i} style={{ '--i': i }}>
            <span className="step-num">{i + 1}</span>
            <div>
              <h4>{step.title}</h4>
              <p>{step.text}</p>
            </div>
          </li>
        ))}
      </ol>

      <p className="aside-quote">
        {t(
          'كل عطر له حكاية، ونحن نساعدك تجد حكايتك.',
          'Every perfume tells a story — we help you find yours.'
        )}
      </p>

    </aside>
  )
}
