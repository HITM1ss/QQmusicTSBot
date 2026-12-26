import { reactive } from 'vue'
import { logger } from './utils/logger'

export const STYLE_CHANGED_EVENT = 'tsbot:stylechange'

const STYLE_STORAGE_KEY = 'tsbot-style-config'
const CUSTOM_STYLE_ID = 'tsbot-custom-css'

export interface StyleConfig {
  glassBlur: number
  glassSaturation: number
  glassOpacity: number
  backgroundEnabled: boolean
  backgroundSpeed: number
  customCssEnabled: boolean
  customCss: string
}

export const DEFAULT_STYLE_CONFIG: StyleConfig = {
  glassBlur: 24,
  glassSaturation: 160,
  glassOpacity: 100,
  backgroundEnabled: true,
  backgroundSpeed: 100,
  customCssEnabled: true,
  customCss: '',
}

const rawEnv = (import.meta as any).env || {}

function readString(name: string, fallback: string = ''): string {
  const value = rawEnv?.[name]
  if (typeof value !== 'string') return fallback
  const trimmed = value.trim()
  return trimmed || fallback
}

export const appConfig = reactive({
  name: readString('VITE_WEB_APP_NAME', 'QQ music TSBot'),
  iconHref: readString('VITE_WEB_APP_ICON', ''),
  publicUrl: readString('VITE_WEB_PUBLIC_URL', ''),
  logLevel: readString('VITE_LOG_LEVEL', 'INFO'),
  style: { ...DEFAULT_STYLE_CONFIG } as StyleConfig,
})

export function normalizeStyleConfig(input: any): StyleConfig {
  const source = input && typeof input === 'object' ? input : {}
  const clamp = (value: unknown, min: number, max: number, fallback: number) => {
    const numeric = Number(value)
    if (!Number.isFinite(numeric)) return fallback
    return Math.min(max, Math.max(min, numeric))
  }
  const rawCss = source.customCss ?? source.custom_css
  const rawCssEnabled = source.customCssEnabled ?? source.custom_css_enabled
  const rawBackground = source.backgroundEnabled ?? source.background_enabled
  return {
    glassBlur: clamp(source.glassBlur ?? source.glass_blur, 0, 48, DEFAULT_STYLE_CONFIG.glassBlur),
    glassSaturation: clamp(source.glassSaturation ?? source.glass_saturation, 100, 220, DEFAULT_STYLE_CONFIG.glassSaturation),
    glassOpacity: clamp(source.glassOpacity ?? source.glass_opacity, 40, 120, DEFAULT_STYLE_CONFIG.glassOpacity),
    backgroundEnabled: typeof rawBackground === 'boolean' ? rawBackground : DEFAULT_STYLE_CONFIG.backgroundEnabled,
    backgroundSpeed: clamp(source.backgroundSpeed ?? source.background_speed, 0, 200, DEFAULT_STYLE_CONFIG.backgroundSpeed),
    customCssEnabled: typeof rawCssEnabled === 'boolean' ? rawCssEnabled : DEFAULT_STYLE_CONFIG.customCssEnabled,
    customCss: typeof rawCss === 'string' ? rawCss.slice(0, 20000) : DEFAULT_STYLE_CONFIG.customCss,
  }
}

function readCachedStyle(): StyleConfig | null {
  try {
    const raw = localStorage.getItem(STYLE_STORAGE_KEY)
    return raw ? normalizeStyleConfig(JSON.parse(raw)) : null
  } catch {
    return null
  }
}

export function cacheStyle(style: StyleConfig): void {
  try {
    localStorage.setItem(STYLE_STORAGE_KEY, JSON.stringify(style))
  } catch {
  }
}

function applyStyleTokens(style: StyleConfig): void {
  const root = document.documentElement
  const blur = Math.round(style.glassBlur)
  const saturation = Math.round(style.glassSaturation)
  const opacity = Math.max(40, Math.min(120, Math.round(style.glassOpacity)))
  root.style.setProperty('--glass-blur-base', `${blur}px`)
  root.style.setProperty('--glass-blur-soft-base', `${Math.round(blur * 0.7)}px`)
  root.style.setProperty('--glass-saturation-base', `${saturation}%`)
  root.style.setProperty('--glass-saturation-soft-base', `${Math.max(100, saturation - 10)}%`)
  root.style.setProperty('--glass-opacity-scale', String(opacity / 100))
}

function applyCustomCss(style: StyleConfig): void {
  let element = document.getElementById(CUSTOM_STYLE_ID) as HTMLStyleElement | null
  const css = style.customCssEnabled ? style.customCss.trim() : ''
  if (!css) {
    if (element) element.remove()
    return
  }
  if (!element) {
    element = document.createElement('style')
    element.id = CUSTOM_STYLE_ID
    document.head.appendChild(element)
  }
  if (element.textContent !== css) element.textContent = css
}

/** Apply appearance settings without forcing layout; called on boot and after admin saves. */
export function applyStyle(style: StyleConfig, options: { cache?: boolean } = {}): void {
  appConfig.style = { ...style }
  appliedStyle = { ...style }
  applyStyleTokens(style)
  applyCustomCss(style)
  if (options.cache !== false) cacheStyle(style)
  window.dispatchEvent(new CustomEvent(STYLE_CHANGED_EVENT, { detail: appConfig.style }))
}

/** Live preview only: updates CSS tokens, custom CSS and runtime flags, never writes localStorage. */
export function applyStylePreview(style: StyleConfig): void {
  appConfig.style = { ...style }
  applyStyleTokens(style)
  applyCustomCss(style)
}

/** Re-render from the persisted style; used when leaving the live-preview page. */
export function restoreAppliedStyle(): void {
  applyStylePreview({ ...appliedStyle })
}

let appliedStyle: StyleConfig = { ...DEFAULT_STYLE_CONFIG }

export function styleFromSettingsFields(fields: Array<{ key: string; value: unknown }>): StyleConfig {
  const source: Record<string, unknown> = {}
  for (const field of fields) {
    if (field.key.startsWith('style.')) source[field.key.slice('style.'.length)] = field.value
  }
  return normalizeStyleConfig(source)
}

export function initializeStyle(): void {
  applyStyle(readCachedStyle() || { ...DEFAULT_STYLE_CONFIG }, { cache: false })
}

export async function loadAppBranding(): Promise<void> {
  const rawBase = rawEnv?.VITE_API_BASE || '/api'
  const base = String(rawBase).replace(/\/+$/, '')
  try {
    const response = await fetch(`${base}/config/public`, { credentials: 'include' })
    if (response.ok) {
      const config = await response.json()
      if (typeof config?.app_name === 'string' && config.app_name) appConfig.name = config.app_name
      if (typeof config?.app_icon === 'string') {
        appConfig.iconHref = config.app_icon.startsWith('/assets/')
          ? `${base}${config.app_icon}`
          : config.app_icon
      }
      if (typeof config?.log_level === 'string' && config.log_level) appConfig.logLevel = config.log_level
      if (config?.style && typeof config.style === 'object') {
        applyStyle(normalizeStyleConfig(config.style))
      }
    }
  } catch {
  }
  logger.setLevelName(appConfig.logLevel)
  applyAppBranding()
}

function ensureMeta(selector: string, create: () => HTMLElement): HTMLElement {
  const existing = document.head.querySelector(selector)
  if (existing instanceof HTMLElement) {
    return existing
  }
  const node = create()
  document.head.appendChild(node)
  return node
}

export function applyAppBranding(): void {
  document.title = appConfig.name

  const applicationName = ensureMeta('meta[name="application-name"]', () => {
    const meta = document.createElement('meta')
    meta.setAttribute('name', 'application-name')
    return meta
  })
  applicationName.setAttribute('content', appConfig.name)

  const ogSiteName = ensureMeta('meta[property="og:site_name"]', () => {
    const meta = document.createElement('meta')
    meta.setAttribute('property', 'og:site_name')
    return meta
  })
  ogSiteName.setAttribute('content', appConfig.name)

  const ogTitle = ensureMeta('meta[property="og:title"]', () => {
    const meta = document.createElement('meta')
    meta.setAttribute('property', 'og:title')
    return meta
  })
  ogTitle.setAttribute('content', appConfig.name)

  if (appConfig.iconHref) {
    const iconLink = ensureMeta('link[rel="icon"]', () => {
      const link = document.createElement('link')
      link.setAttribute('rel', 'icon')
      return link
    })
    iconLink.setAttribute('href', appConfig.iconHref)

    const shortcutIcon = ensureMeta('link[rel="shortcut icon"]', () => {
      const link = document.createElement('link')
      link.setAttribute('rel', 'shortcut icon')
      return link
    })
    shortcutIcon.setAttribute('href', appConfig.iconHref)
  } else {
    document.head.querySelectorAll('link[rel="icon"], link[rel="shortcut icon"]').forEach((node) => node.remove())
  }

  if (appConfig.publicUrl) {
    const canonical = ensureMeta('link[rel="canonical"]', () => {
      const link = document.createElement('link')
      link.setAttribute('rel', 'canonical')
      return link
    })
    canonical.setAttribute('href', appConfig.publicUrl)

    const ogUrl = ensureMeta('meta[property="og:url"]', () => {
      const meta = document.createElement('meta')
      meta.setAttribute('property', 'og:url')
      return meta
    })
    ogUrl.setAttribute('content', appConfig.publicUrl)
  }
}
