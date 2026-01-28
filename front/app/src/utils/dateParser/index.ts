import { isToday, isYesterday, format } from 'date-fns'
import { ru, enUS } from 'date-fns/locale'
import i18n from '../translation'

export function getDateLabel(date: Date) {
    if (isToday(date)) return i18n.t('today')
    if (isYesterday(date)) return i18n.t('yesterday')
    if (date.getFullYear() === new Date().getFullYear()) {
      return format(date, 'd MMMM', { locale: i18n.language === 'ru' ? ru : enUS })
    }
    return format(date, 'd MMMM yyyy', { locale: i18n.language === 'ru' ? ru : enUS })
}