// SPDX-License-Identifier: MIT
import { computed, ref, watch } from 'vue'

export const appearances = ['system', 'light', 'dark'] as const
type Appearance = (typeof appearances)[number]
const storageKey = 'slurm-web.appearance'

function readAppearance(): Appearance {
  try {
    const saved = window.localStorage.getItem(storageKey)
    return saved === 'light' || saved === 'dark' ? saved : 'system'
  } catch {
    return 'system'
  }
}

export const appearance = ref<Appearance>(readAppearance())
const systemTheme =
  typeof window === 'undefined' ? undefined : window.matchMedia?.('(prefers-color-scheme: dark)')
const systemDark = ref(systemTheme?.matches ?? false)
export const isDark = computed(
  () => appearance.value === 'dark' || (appearance.value === 'system' && systemDark.value)
)

export function initializeAppearance() {
  const stop = watch(
    isDark,
    (value) => {
      document.documentElement.classList.toggle('dark', value)
    },
    { immediate: true, flush: 'sync' }
  )
  const save = watch(appearance, (value) => {
    try {
      window.localStorage.setItem(storageKey, value)
    } catch {
      /* Storage may be disabled. */
    }
  })
  const onChange = (event: MediaQueryListEvent) => {
    systemDark.value = event.matches
  }
  systemDark.value = systemTheme?.matches ?? false
  systemTheme?.addEventListener?.('change', onChange)
  return () => {
    stop()
    save()
    systemTheme?.removeEventListener?.('change', onChange)
  }
}
