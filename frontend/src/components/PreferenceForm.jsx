import { hideBrokenImage } from '../utils/notes'
import { SavedPreferences } from '../Account'

export default function PreferenceForm({ t, mode, perfume, setPerfume, suggestions, setSuggestions, setSelectedPerfume, setResult, loading, preferences, setPreferences, updatePreference, addNote, renderTags, renderNoteSelect, popular, fields, findPerfume, translate }) {
  return (
    <form
      onSubmit={findPerfume}
      className="preference-form"
      key={mode}
    >

      {mode === 'personal' ? (
        <>

          <div className="form-head">
            <h2>
              {t(
                'أخبرنا عن ذوقك في العطور',
                'Tell Us About Your Taste'
              )}
            </h2>
            <p>
              {t(
                'اختر ما يناسبك واترك الباقي فارغاً.',
                'Pick what suits you and leave the rest empty.'
              )}
            </p>
          </div>

          <div className="notes-grid">

            <div className="field">
              <label htmlFor="liked">
                {t('المكونات المفضلة', 'Favorite Notes')}
              </label>

              <input
                id="liked"
                type="text"
                placeholder={t(
                  'مثال: فانيليا، مسك، ورد',
                  'e.g. vanilla, musk, rose'
                )}
                value={preferences.liked_notes}
                onChange={e =>
                  updatePreference('liked_notes', e.target.value)
                }
              />

              {renderNoteSelect(
                'liked_notes',
                t('أضف مكوناً مفضلاً', 'Add a favorite note')
              )}

              {renderTags('liked_notes', 'like')}
            </div>

            <div className="field">
              <label htmlFor="disliked">
                {t(
                  'المكونات غير المفضلة',
                  'Disliked Notes'
                )}
              </label>

              <input
                id="disliked"
                type="text"
                placeholder={t(
                  'مثال: عود، جلد، تبغ',
                  'e.g. oud, leather, tobacco'
                )}
                value={preferences.disliked_notes}
                onChange={e =>
                  updatePreference('disliked_notes', e.target.value)
                }
              />

              {renderNoteSelect(
                'disliked_notes',
                t('أضف مكوناً لا تفضله', 'Add a disliked note')
              )}

              {renderTags('disliked_notes', 'dislike')}
            </div>

          </div>

          {popular.length > 0 && (
            <div className="field">
              <span className="field-label">
                {t('نوتات شائعة (اضغط للإضافة)', 'Popular notes (tap to add)')}
              </span>

              <div className="chip-group">
                {popular.map(note => (
                  <button
                    type="button"
                    key={note}
                    className="chip"
                    onClick={() => addNote('liked_notes', note)}
                  >
                    + {translate(note)}
                  </button>
                ))}
              </div>
            </div>
          )}

          {fields.map(([key, label, values]) => (

            <div className="field" key={key}>

              <span className="field-label">
                {label}
              </span>

              <div
                className="chip-group"
                role="group"
                aria-label={label}
              >
                {values.map(value => {
                  const active = preferences[key] === value

                  return (
                    <button
                      type="button"
                      key={value}
                      className={'chip' + (active ? ' active' : '')}
                      aria-pressed={active}
                      onClick={() =>
                        updatePreference(key, active ? '' : value)
                      }
                    >
                      {translate(value)}
                    </button>
                  )
                })}
              </div>

            </div>

          ))}

          <div className="field">
            <label htmlFor="extra">
              {t(
                'تفضيلات وملاحظات إضافية',
                'Additional Preferences'
              )}
            </label>

            <textarea
              id="extra"
              rows="4"
              placeholder={t(
                'مثال: أحب الفانيليا بدون عود',
                'e.g. I love vanilla without oud'
              )}
              value={preferences.extra}
              onChange={e =>
                updatePreference('extra', e.target.value)
              }
            />
          </div>

        </>
      ) : (
        <>

          <div className="form-head">
            <h2>
              {t(
                'اكتشف العطور المشابهة',
                'Find Similar Fragrances'
              )}
            </h2>
            <p>
              {t(
                'اكتب اسم عطر تحبه واختره من القائمة.',
                'Type a perfume you love and pick it from the list.'
              )}
            </p>
          </div>

          <div className="search-box">

            <input
              type="text"
              placeholder={t(
                'اكتب اسم عطرك المفضل بالإنجليزية',
                'Enter your favorite perfume'
              )}
              value={perfume}
              required
              autoComplete="off"
              onChange={e => {
                setPerfume(e.target.value)
                setSelectedPerfume(null)
                setSuggestions([])
                setResult(null)
              }}
            />

            {suggestions.length > 0 && (
              <ul className="suggestions">
                {suggestions.map(item => (
                  <li key={item.id}>
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedPerfume(item)
                        setPerfume(item.name)
                        setSuggestions([])
                        setResult(null)
                      }}
                    >
                      {item.image_url && (
                        <img
                          src={item.image_url}
                          alt=""
                          loading="lazy"
                          onError={hideBrokenImage}
                        />
                      )}

                      <span>
                        <b>{item.name}</b>
                        <small>
                          {item.house}
                          {item.concentration && ` · ${item.concentration}`}
                        </small>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}

          </div>

        </>
      )}

      {mode === 'personal' && <SavedPreferences value={preferences} onLoad={setPreferences} />}

      <button
        type="submit"
        className="submit-btn"
        disabled={loading}
      >
        {loading
          ? t(
              'جاري البحث عن عطرك...',
              'Finding your match...'
            )
          : t('اعثر على عطري', 'Find My Perfume')
        }
      </button>

    </form>
  )
}
