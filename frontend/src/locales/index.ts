// SPDX-License-Identifier: MIT
import { ref, watch } from 'vue'
import messages from './zh-CN.json'

export const languages = { en: 'English', 'zh-CN': '简体中文' } as const
export type Locale = keyof typeof languages
function savedLocale(): string | null {
  try {
    return typeof window === 'undefined' ? null : window.localStorage.getItem('slurm-web.locale')
  } catch {
    return null
  }
}

const preference = savedLocale()
export const locale = ref<Locale>(
  preference === 'en' || preference === 'zh-CN'
    ? preference
    : typeof navigator !== 'undefined' && navigator.language.toLowerCase().startsWith('zh')
      ? 'zh-CN'
      : 'en'
)
const chinese: Record<string, string> = messages

export function t(message: string, values: Record<string, string | number> = {}): string {
  const translated = locale.value === 'zh-CN' ? (chinese[message] ?? message) : message
  return translated.replace(/\{(\w+)\}/g, (match, key: string) => String(values[key] ?? match))
}

if (typeof window !== 'undefined') {
  watch(
    locale,
    (value) => {
      document.documentElement.lang = value
      try {
        window.localStorage.setItem('slurm-web.locale', value)
      } catch {
        // The active language still applies if browser storage is unavailable.
      }
    },
    { immediate: true }
  )
}
