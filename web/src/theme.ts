export type ThemeMode = 'light' | 'dark'

const THEME_STORAGE_KEY = 'tsbot-theme-mode'
export const THEME_EVENT = 'tsbot:themechange'

function readStoredTheme(): ThemeMode | null {
  try {
    const value = localStorage.getItem(THEME_STORAGE_KEY)
    if (value === 'light' || value === 'dark') return value
  } catch {
  }
  return null
}

export function getInitialTheme(): ThemeMode {
  return readStoredTheme() || 'dark'
}

export function applyTheme(mode: ThemeMode): void {
  const isDark = mode === 'dark'
  document.documentElement.classList.toggle('theme-dark', isDark)
  document.documentElement.classList.toggle('theme-light', !isDark)
  document.body.classList.toggle('theme-dark', isDark)
  document.body.classList.toggle('theme-light', !isDark)
  document.documentElement.style.colorScheme = mode
  document.documentElement.dataset.theme = mode
  try {
    localStorage.setItem(THEME_STORAGE_KEY, mode)
  } catch {
  }
  window.dispatchEvent(new CustomEvent(THEME_EVENT, { detail: mode }))
}

export function initializeTheme(): ThemeMode {
  const mode = getInitialTheme()
  applyTheme(mode)
  return mode
}
