import { dictionary } from '../dictionary'

export const POPULAR_NOTES = [
  'vanilla', 'musk', 'rose', 'jasmine',
  'bergamot', 'amber', 'sandalwood', 'lavender'
]
export const HERO_NOTES = ['vanilla', 'rose', 'oud', 'amber', 'musk', 'jasmine']

export function normalize(value) {
  let text = value
    .replaceAll('،', ',')
    .replaceAll('مش بحب', 'without')
    .replaceAll('لا أحب', 'without')
    .replaceAll('بدون', 'without')

  const entries = Object.entries(dictionary)
    .sort((a, b) => b[1].length - a[1].length)

  for (const [english, arabic] of entries) {
    const escaped = arabic.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    text = text.replace(new RegExp('(?<![\\p{L}\\p{N}])(?:ال)?' + escaped + '(?![\\p{L}\\p{N}])', 'gu'), english)
  }

  return text
}

export function hideBrokenImage(e) {
  e.currentTarget.style.display = 'none'
}
