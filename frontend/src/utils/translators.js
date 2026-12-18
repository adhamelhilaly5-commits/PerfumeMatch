import { dictionary } from '../dictionary'

export function makeTranslators(ar) {
  function translate(value) {
    if (!ar || !value) return value
    return dictionary[value.toLowerCase()] || value
  }

  function translateNotes(notes) {
    return notes.map(translate).join(
      ar ? '، ' : ', '
    )
  }

  function translateReason(reason) {
    if (!ar) return reason

    if (reason.startsWith('Contains your favorite notes: ')) {
      const notes = reason.replace(
        'Contains your favorite notes: ', ''
      ).split(', ')

      return 'يحتوي على مكوناتك المفضلة: ' +
        translateNotes(notes)
    }

    if (reason.startsWith('Suitable for ')) {
      return 'مناسب لـ ' + translate(
        reason.replace('Suitable for ', '')
          .replace(' use', '')
      )
    }

    if (reason.startsWith('Potentially suitable for ')) {
      return 'قد يناسب ' + translate(
        reason.replace('Potentially suitable for ', '')
      )
    }

    if (reason === 'Matches your preferred fragrance style') {
      return 'يتوافق مع نوع الرائحة المفضل لديك'
    }

    if (reason === 'No listed disliked notes found') {
      return 'لا توجد به المكونات المستبعدة المسجلة'
    }

    return reason
  }

  function translateError(message) {
    if (!ar) return message

    const errors = {
      'Perfume not found':
        'لم يتم العثور على العطر',
      'Enter a perfume name':
        'يرجى إدخال اسم العطر',
      'Please enter supported preferences.':
        'يرجى تحديد تفضيلاتك أولاً',
      'Could not load preferences':
        'تعذر تحميل الاختيارات',
      'Search failed':
        'تعذر إتمام البحث',
      'Failed to fetch':
        'تعذر الاتصال بالخادم'
    }

    return errors[message] || message
  }

  return { translate, translateNotes, translateReason, translateError }
}
