
import { hideBrokenImage } from '../utils/notes'
import { CardActions } from '../Account'

export default function Results({
  t,
  mode,
  perfume,
  result,
  loading,
  preferences,
  resultsRef,
  translate,
  translateReason
}) {
  const recommendations = result?.recommendations || []

  return (
    <div className="results-anchor" ref={resultsRef}>

      {loading && (
        <div className="recommendations" aria-hidden="true">
          {[0, 1, 2, 3].map(i => (
            <div
              key={i}
              className="skeleton-card"
              style={{ '--i': i }}
            />
          ))}
        </div>
      )}

      {result && (
        <section className="results">

          {result.perfume && (
            <div className="selected-perfume">
              {result.image_url && (
                <img
                  src={result.image_url}
                  alt={result.perfume}
                  className="perfume-image"
                  loading="lazy"
                  onError={hideBrokenImage}
                />
              )}

              <div>
                <span className="eyebrow">
                  {t('العطر المختار', 'Selected perfume')}
                </span>

                <h3>{result.perfume}</h3>
                <p>{result.house}</p>
              </div>
            </div>
          )}

          <h2>
            {t(
              'العطور المقترحة لك',
              'Your Recommended Fragrances'
            )}
          </h2>

          {recommendations.length === 0 && (
            <p className="empty">
              {t(
                'لم نجد عطوراً مطابقة، جرب تغيير تفضيلاتك.',
                'No matching perfumes found. Try changing your preferences.'
              )}
            </p>
          )}

          <div className="recommendations compact-grid">

            {recommendations.map((item, index) => {
              const notes = item.notes || []
              const reasons = item.reasons || []
              const commonNotes = item.common_notes || []
              const alternatives = item.alternatives || []

              return (
                <article
                  className="perfume-card compact-card"
                  key={item.id || `${item.name}-${item.house}-${index}`}
                  style={{ '--i': index }}
                >

                  <div className="compact-media card-media">

                    <span className="rank">
                      {index + 1}
                    </span>

                    {item.match_score != null && (
                      <div className="compact-match">
                        <strong>
                          {Math.round(item.match_score)}%
                        </strong>

                        <span>
                          {mode === 'personal'
                            ? t('توافق', 'Match')
                            : t('تشابه', 'Similarity')}
                        </span>
                      </div>
                    )}

                    {item.image_url ? (
                      <img
                        src={item.image_url}
                        alt={item.name}
                        className="perfume-image"
                        loading="lazy"
                        onError={hideBrokenImage}
                      />
                    ) : (
                      <div className="compact-placeholder">
                        {t('صورة غير متاحة', 'No image available')}
                      </div>
                    )}

                  </div>

                  <div className="compact-body">

                    <div className="compact-heading">
                      <h3 title={item.name}>
                        {item.name}
                      </h3>

                      <p className="house">
                        {item.house}
                      </p>
                    </div>

                    <div className="compact-meta">

                      {item.family && (
                        <span className="family-tag">
                          {translate(item.family)}
                        </span>
                      )}

                      {item.match_score == null && (
                        <span className="score-note">
                          {t(
                            'مطابق للتفضيلات',
                            'Preference filter passed'
                          )}
                        </span>
                      )}

                    </div>

                    {notes.length > 0 && (
                      <div className="compact-notes pills">

                        {notes.slice(0, 3).map((note, i) => (
                          <span className="pill" key={i}>
                            {translate(note)}
                          </span>
                        ))}

                        {notes.length > 3 && (
                          <span className="pill more">
                            +{notes.length - 3}
                          </span>
                        )}

                      </div>
                    )}

                    {(reasons.length > 0 ||
                      commonNotes.length > 0 ||
                      notes.length > 0 ||
                      alternatives.length > 0) && (

                      <details className="compact-details">

                        <summary>
                          <span>
                            {t('عرض المزيد', 'Show more')}
                          </span>

                          <span className="compact-chevron">
                            ⌄
                          </span>
                        </summary>

                        <div className="compact-details-content">

                          {reasons.length > 0 && (
                            <div className="detail-section">

                              <h4>
                                {t(
                                  'لماذا هذا العطر؟',
                                  'Why This Perfume?'
                                )}
                              </h4>

                              <ul>
                                {reasons.map((reason, i) => (
                                  <li key={i}>
                                    {translateReason(reason)}
                                  </li>
                                ))}
                              </ul>

                            </div>
                          )}

                          {commonNotes.length > 0 && (
                            <div className="detail-section">

                              <h4>
                                {t(
                                  'المكونات المشتركة',
                                  'Shared Notes'
                                )}
                              </h4>

                              <div className="pills">
                                {commonNotes.map((note, i) => (
                                  <span className="pill hl" key={i}>
                                    {translate(note)}
                                  </span>
                                ))}
                              </div>

                            </div>
                          )}

                          {notes.length > 0 && (
                            <div className="detail-section">

                              <h4>
                                {t(
                                  'المكونات العطرية',
                                  'Fragrance Notes'
                                )}
                              </h4>

                              <div className="pills">
                                {notes.map((note, i) => (
                                  <span className="pill" key={i}>
                                    {translate(note)}
                                  </span>
                                ))}
                              </div>

                            </div>
                          )}

                          {alternatives.length > 0 && (
                            <div className="detail-section">

                              <h4>
                                {t(
                                  'العطور البديلة',
                                  'Similar Alternatives'
                                )}
                              </h4>

                              <ul className="alt-list">

                                {alternatives.map((alternative, i) => (
                                  <li key={i}>

                                    {alternative.image_url && (
                                      <img
                                        className="alt-thumb"
                                        src={alternative.image_url}
                                        alt={alternative.name}
                                        loading="lazy"
                                        onError={hideBrokenImage}
                                      />
                                    )}

                                    <div className="alt-meta">
                                      <strong>
                                        {alternative.name}
                                      </strong>

                                      <span>
                                        {alternative.house}
                                      </span>
                                    </div>

                                    <em>
                                      {alternative.similarity}%
                                    </em>

                                  </li>
                                ))}

                              </ul>

                            </div>
                          )}

                        </div>

                      </details>
                    )}

                    <div className="compact-footer">

                      <div className="compact-actions">
                        <CardActions
                          name={item.name}
                          house={item.house}
                        />
                      </div>

                      <a
                        className="buy-link"
                        href={
                          item.buy_url ||
                          `https://www.google.com/search?q=${encodeURIComponent(
                            item.name + ' ' +
                            item.house + ' perfume buy Egypt'
                          )}`
                        }
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        {t(
                          'أماكن الشراء',
                          'Where to Buy'
                        )}
                      </a>

                    </div>

                  </div>

                </article>
              )
            })}

          </div>

        </section>
      )}

    </div>
  )
}
