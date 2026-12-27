import { reactive } from 'vue'
import { logger } from './utils/logger'

export const STYLE_CHANGED_EVENT = 'tsbot:stylechange'

const STYLE_STORAGE_KEY = 'tsbot-style-config'
const CUSTOM_STYLE_ID = 'tsbot-custom-css'
const TOKEN_STYLE_ID = 'tsbot-style-tokens'

export interface StyleConfig {
  // 玻璃材质
  glassBlur: number
  glassSaturation: number
  glassOpacity: number
  glassBrightness: number
  glassContrast: number
  glassHighlight: number
  glassRefraction: number
  glassEdge: number
  glassTint: string
  glassTintStrength: number
  glassShadow: number
  glassRadius: number
  // 主题强调色
  accentLight: string
  accentDark: string
  // 背景与网格
  backgroundEnabled: boolean
  backgroundSpeed: number
  gridEnabled: boolean
  gridSize: number
  gridOpacity: number
  fontScale: number
  // 着色器配色
  shaderBgDark: string
  shaderBgLight: string
  shaderColorPrimary: string
  shaderColorGlow: string
  shaderColorWarm: string
  // 着色器动画
  shaderFlow: number
  shaderScale: number
  shaderDetail: number
  shaderCaustic: number
  shaderGlow: number
  shaderGrain: number
  shaderVignette: number
  // 着色器调色
  shaderHue: number
  shaderSaturation: number
  shaderBrightness: number
  shaderContrast: number
  // 自定义 CSS
  customCssEnabled: boolean
  customCss: string
}

export const DEFAULT_STYLE_CONFIG: StyleConfig = {
  glassBlur: 4,
  glassSaturation: 100,
  glassOpacity: 100,
  glassBrightness: 100,
  glassContrast: 105,
  glassHighlight: 100,
  glassRefraction: 100,
  glassEdge: 100,
  glassTint: '#9fd4f2',
  glassTintStrength: 35,
  glassShadow: 100,
  glassRadius: 24,
  accentLight: '#1c6fb0',
  accentDark: '#8ee8ff',
  backgroundEnabled: true,
  backgroundSpeed: 100,
  gridEnabled: true,
  gridSize: 55,
  gridOpacity: 100,
  fontScale: 100,
  shaderBgDark: '#050b13',
  shaderBgLight: '#fafeff',
  shaderColorPrimary: '#050d0f',
  shaderColorGlow: '#2a383c',
  shaderColorWarm: '#d9804a',
  shaderFlow: 100,
  shaderScale: 100,
  shaderDetail: 75,
  shaderCaustic: 100,
  shaderGlow: 100,
  shaderGrain: 100,
  shaderVignette: 100,
  shaderHue: 0,
  shaderSaturation: 100,
  shaderBrightness: 100,
  shaderContrast: 100,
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
  // Built-in TeamSpeak-MusicBot tab icon; replaced by /config/public when an admin uploads one.
  iconHref: readString('VITE_WEB_APP_ICON', '/favicon.png'),
  publicUrl: readString('VITE_WEB_PUBLIC_URL', ''),
  logLevel: readString('VITE_LOG_LEVEL', 'INFO'),
  style: { ...DEFAULT_STYLE_CONFIG } as StyleConfig,
})

function pick(source: Record<string, any>, camel: string, snake: string): unknown {
  if (source[camel] !== undefined) return source[camel]
  return source[snake]
}

function normalizeColor(value: unknown, fallback: string): string {
  if (typeof value === 'string') {
    const trimmed = value.trim().toLowerCase()
    if (/^#[0-9a-f]{6}$/.test(trimmed)) return trimmed
  }
  return fallback
}

export function normalizeStyleConfig(input: any): StyleConfig {
  const source = input && typeof input === 'object' ? input : {}
  const clamp = (value: unknown, min: number, max: number, fallback: number) => {
    const numeric = Number(value)
    if (!Number.isFinite(numeric)) return fallback
    return Math.min(max, Math.max(min, numeric))
  }
  const num = (camel: string, snake: string, min: number, max: number, fallback: number) => {
    const value = pick(source, camel, snake)
    return clamp(value === undefined || value === null || value === '' ? fallback : value, min, max, fallback)
  }
  const bool = (camel: string, snake: string, fallback: boolean) => {
    const value = pick(source, camel, snake)
    return typeof value === 'boolean' ? value : fallback
  }
  const color = (camel: string, snake: string, fallback: string) => normalizeColor(pick(source, camel, snake), fallback)
  const d = DEFAULT_STYLE_CONFIG
  const rawCss = pick(source, 'customCss', 'custom_css')
  return {
    glassBlur: Math.round(num('glassBlur', 'glass_blur', 0, 48, d.glassBlur)),
    glassSaturation: Math.round(num('glassSaturation', 'glass_saturation', 100, 220, d.glassSaturation)),
    glassOpacity: Math.round(num('glassOpacity', 'glass_opacity', 40, 120, d.glassOpacity)),
    glassBrightness: Math.round(num('glassBrightness', 'glass_brightness', 80, 130, d.glassBrightness)),
    glassContrast: Math.round(num('glassContrast', 'glass_contrast', 80, 140, d.glassContrast)),
    glassHighlight: Math.round(num('glassHighlight', 'glass_highlight', 0, 150, d.glassHighlight)),
    glassRefraction: Math.round(num('glassRefraction', 'glass_refraction', 0, 150, d.glassRefraction)),
    glassEdge: Math.round(num('glassEdge', 'glass_edge', 0, 200, d.glassEdge)),
    glassTint: color('glassTint', 'glass_tint', d.glassTint),
    glassTintStrength: Math.round(num('glassTintStrength', 'glass_tint_strength', 0, 100, d.glassTintStrength)),
    glassShadow: Math.round(num('glassShadow', 'glass_shadow', 0, 150, d.glassShadow)),
    glassRadius: Math.round(num('glassRadius', 'glass_radius', 12, 36, d.glassRadius)),
    accentLight: color('accentLight', 'accent_light', d.accentLight),
    accentDark: color('accentDark', 'accent_dark', d.accentDark),
    backgroundEnabled: bool('backgroundEnabled', 'background_enabled', d.backgroundEnabled),
    backgroundSpeed: Math.round(num('backgroundSpeed', 'background_speed', 0, 200, d.backgroundSpeed)),
    gridEnabled: bool('gridEnabled', 'grid_enabled', d.gridEnabled),
    gridSize: Math.round(num('gridSize', 'grid_size', 30, 90, d.gridSize)),
    gridOpacity: Math.round(num('gridOpacity', 'grid_opacity', 0, 100, d.gridOpacity)),
    fontScale: Math.round(num('fontScale', 'font_scale', 85, 115, d.fontScale)),
    shaderBgDark: color('shaderBgDark', 'shader_bg_dark', d.shaderBgDark),
    shaderBgLight: color('shaderBgLight', 'shader_bg_light', d.shaderBgLight),
    shaderColorPrimary: color('shaderColorPrimary', 'shader_color_primary', d.shaderColorPrimary),
    shaderColorGlow: color('shaderColorGlow', 'shader_color_glow', d.shaderColorGlow),
    shaderColorWarm: color('shaderColorWarm', 'shader_color_warm', d.shaderColorWarm),
    shaderFlow: Math.round(num('shaderFlow', 'shader_flow', 0, 200, d.shaderFlow)),
    shaderScale: Math.round(num('shaderScale', 'shader_scale', 50, 200, d.shaderScale)),
    shaderDetail: Math.round(num('shaderDetail', 'shader_detail', 0, 100, d.shaderDetail)),
    shaderCaustic: Math.round(num('shaderCaustic', 'shader_caustic', 0, 200, d.shaderCaustic)),
    shaderGlow: Math.round(num('shaderGlow', 'shader_glow', 0, 200, d.shaderGlow)),
    shaderGrain: Math.round(num('shaderGrain', 'shader_grain', 0, 100, d.shaderGrain)),
    shaderVignette: Math.round(num('shaderVignette', 'shader_vignette', 0, 150, d.shaderVignette)),
    shaderHue: Math.round(num('shaderHue', 'shader_hue', -180, 180, d.shaderHue)),
    shaderSaturation: Math.round(num('shaderSaturation', 'shader_saturation', 0, 200, d.shaderSaturation)),
    shaderBrightness: Math.round(num('shaderBrightness', 'shader_brightness', 50, 150, d.shaderBrightness)),
    shaderContrast: Math.round(num('shaderContrast', 'shader_contrast', 50, 150, d.shaderContrast)),
    customCssEnabled: bool('customCssEnabled', 'custom_css_enabled', d.customCssEnabled),
    customCss: typeof rawCss === 'string' ? rawCss.slice(0, 20000) : d.customCss,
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

/* --------------------------------------------------------------------------
   Colour helpers for deriving accent palettes and CSS token values.
   -------------------------------------------------------------------------- */

interface Rgb { r: number; g: number; b: number }

function hexToRgb(hex: string): Rgb {
  const value = hex.replace('#', '')
  return {
    r: parseInt(value.slice(0, 2), 16),
    g: parseInt(value.slice(2, 4), 16),
    b: parseInt(value.slice(4, 6), 16),
  }
}

function rgbToHex({ r, g, b }: Rgb): string {
  const part = (n: number) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, '0')
  return `#${part(r)}${part(g)}${part(b)}`
}

function mix(a: string, b: string, weightOfB: number): string {
  const ca = hexToRgb(a)
  const cb = hexToRgb(b)
  return rgbToHex({
    r: ca.r + (cb.r - ca.r) * weightOfB,
    g: ca.g + (cb.g - ca.g) * weightOfB,
    b: ca.b + (cb.b - ca.b) * weightOfB,
  })
}

function rgba(hex: string, alpha: number): string {
  const { r, g, b } = hexToRgb(hex)
  return `rgba(${r}, ${g}, ${b}, ${Math.max(0, Math.min(1, alpha)).toFixed(3)})`
}

function rgbTriplet(hex: string): string {
  const { r, g, b } = hexToRgb(hex)
  return `${r}, ${g}, ${b}`
}

function accentTokens(accent: string, mode: 'light' | 'dark'): string {
  const isLight = mode === 'light'
  const strong = mix(accent, '#000000', isLight ? 0.2 : 0.22)
  const from = isLight ? mix(accent, '#ffffff', 0.24) : mix(accent, '#ffffff', 0.36)
  const to = isLight ? mix(accent, '#000000', 0.1) : mix(accent, '#000000', 0.18)
  const ink = isLight ? '#f7fcff' : mix(accent, '#000000', 0.86)
  const softAlpha = isLight ? 0.1 : 0.1
  const softStrongAlpha = isLight ? 0.16 : 0.16
  const borderAlpha = isLight ? 0.28 : 0.28
  const glowAlpha = isLight ? 0.32 : 0.36
  return [
    `--accent: ${accent};`,
    `--accent-strong: ${strong};`,
    `--accent-rgb: ${rgbTriplet(accent)};`,
    `--accent-soft: ${rgba(accent, softAlpha)};`,
    `--accent-soft-strong: ${rgba(accent, softStrongAlpha)};`,
    `--accent-border: ${rgba(accent, borderAlpha)};`,
    `--accent-ring: ${rgba(accent, isLight ? 0.18 : 0.18)};`,
    `--accent-glow: ${rgba(accent, glowAlpha)};`,
    `--btn-primary-from: ${from};`,
    `--btn-primary-to: ${to};`,
    `--btn-primary-ink: ${ink};`,
  ].join('\n  ')
}

function buildTokenCss(style: StyleConfig): string {
  const tintRgb = rgbTriplet(style.glassTint)
  const root = [
    `--glass-blur-base: ${style.glassBlur}px;`,
    `--glass-blur-soft-base: ${Math.round(style.glassBlur * 0.7)}px;`,
    `--glass-saturation-base: ${style.glassSaturation}%;`,
    `--glass-saturation-soft-base: ${Math.max(100, style.glassSaturation - 10)}%;`,
    `--glass-opacity-scale: ${(style.glassOpacity / 100).toFixed(2)};`,
    `--glass-brightness-base: ${(style.glassBrightness / 100).toFixed(2)};`,
    `--glass-contrast-base: ${(style.glassContrast / 100).toFixed(2)};`,
    `--glass-highlight-scale: ${(style.glassHighlight / 100).toFixed(2)};`,
    `--glass-refraction-scale: ${(style.glassRefraction / 100).toFixed(2)};`,
    `--glass-edge-scale: ${(style.glassEdge / 100).toFixed(2)};`,
    `--glass-shadow-scale: ${(style.glassShadow / 100).toFixed(2)};`,
    `--glass-tint-rgb: ${tintRgb};`,
    `--glass-tint-alpha: ${(style.glassTintStrength / 100).toFixed(2)};`,
    `--radius-base: ${style.glassRadius}px;`,
    `--grid-size: ${style.gridSize}px;`,
    `--grid-opacity: ${(style.gridOpacity / 100).toFixed(2)};`,
    `--grid-display: ${style.gridEnabled ? 'block' : 'none'};`,
    `--font-scale: ${(style.fontScale / 100).toFixed(2)};`,
  ].join('\n  ')
  const light = [
    accentTokens(style.accentLight, 'light'),
    `--ambient-fallback: ${mix(style.shaderBgLight, '#ffffff', 0.12)};`,
    `--ambient-bloom: ${rgba(mix(style.shaderColorPrimary, '#ffffff', 0.35), 0.55)};`,
    `--ambient-ember: ${rgba(mix(style.shaderColorWarm, '#ffffff', 0.3), 0.52)};`,
  ].join('\n  ')
  const dark = [
    accentTokens(style.accentDark, 'dark'),
    `--ambient-fallback: ${style.shaderBgDark};`,
    `--ambient-bloom: ${rgba(style.shaderColorPrimary, 0.26)};`,
    `--ambient-ember: ${rgba(style.shaderColorWarm, 0.18)};`,
  ].join('\n  ')
  return `:root {\n  ${root}\n}\nhtml.theme-light {\n  ${light}\n}\nhtml.theme-dark {\n  ${dark}\n}\n`
}

function applyStyleTokens(style: StyleConfig): void {
  const root = document.documentElement
  // Keep the classic inline custom properties for anyone overriding them in custom CSS.
  root.style.setProperty('--glass-blur-base', `${Math.round(style.glassBlur)}px`)
  root.style.setProperty('--glass-blur-soft-base', `${Math.round(style.glassBlur * 0.7)}px`)
  root.style.setProperty('--glass-saturation-base', `${Math.round(style.glassSaturation)}%`)
  root.style.setProperty('--glass-saturation-soft-base', `${Math.max(100, style.glassSaturation - 10)}%`)
  root.style.setProperty('--glass-opacity-scale', String(style.glassOpacity / 100))

  let element = document.getElementById(TOKEN_STYLE_ID) as HTMLStyleElement | null
  if (!element) {
    element = document.createElement('style')
    element.id = TOKEN_STYLE_ID
    document.head.appendChild(element)
  }
  const css = buildTokenCss(style)
  if (element.textContent !== css) element.textContent = css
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
      if (typeof config?.app_icon === 'string' && config.app_icon) {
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
