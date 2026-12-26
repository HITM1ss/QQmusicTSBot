<script setup lang="ts">
import { computed, watch, type Component } from 'vue'
import {
  Code2,
  Droplets,
  Layers,
  LayoutGrid,
  Palette,
  RotateCcw,
  SlidersHorizontal,
  Sparkles,
  Waves,
} from 'lucide-vue-next'
import { applyStylePreview, normalizeStyleConfig, styleFromSettingsFields } from '../appConfig'

interface StyleField {
  key: string
  group: string
  label: string
  type: string
  value: unknown
  help: string
  control?: string
  section?: string
  step?: number | null
  unit?: string
  max_length?: number | null
  default?: unknown
  minimum: number | null
  maximum: number | null
}

interface SectionMeta {
  key: string
  title: string
  desc: string
  icon: Component
}

const props = defineProps<{
  fields: StyleField[]
  modelValue: Record<string, any>
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: Record<string, any>): void
  (e: 'reset'): void
}>()

const SECTIONS: SectionMeta[] = [
  { key: 'glass', title: '玻璃材质', desc: '模糊、亮度对比、折射描边、边缘高光、色调与圆角。', icon: Layers },
  { key: 'color', title: '主题强调色', desc: '浅色与深色主题各自的强调色，渐变、描边与光晕会自动推导。', icon: Palette },
  { key: 'backdrop', title: '背景与网格', desc: '流体背景开关与流速、网格底纹、界面字号缩放。', icon: LayoutGrid },
  { key: 'shader-color', title: '着色器配色', desc: '流体背景 WebGL 着色器的底色与各层光色。', icon: Droplets },
  { key: 'shader-motion', title: '着色器动画', desc: '流体扭曲、纹理缩放、细节层次、焦散、光晕、噪点与暗角。', icon: Waves },
  { key: 'shader-grade', title: '着色器调色', desc: '对最终画面做色相、饱和度、亮度与对比度校正。', icon: SlidersHorizontal },
  { key: 'custom', title: '自定义 CSS', desc: '追加到页面末尾的样式，可覆盖任意 CSS 变量。', icon: Code2 },
]

const COLOR_PRESETS: Record<string, string[]> = {
  accentLight: ['#1c6fb0', '#0f766e', '#6d4bc7', '#b8457a', '#c2410c', '#0e7490'],
  accentDark: ['#8ee8ff', '#7ef0c6', '#c4b5fd', '#ffb38a', '#ff9ac2', '#fde68a'],
  glassTint: ['#9fd4f2', '#ffffff', '#c9b8ff', '#ffd2b8', '#b8f5e1', '#f6c1d9', '#d9e3ea'],
  shaderBgDark: ['#050b13', '#0a0a12', '#0d1b2a', '#1a1024', '#04140f', '#1c1208'],
  shaderBgLight: ['#e4eff3', '#f3efe6', '#f6e9ef', '#e9f0e4', '#e8eaf6', '#f1f3f5'],
  shaderColorPrimary: ['#1f8fb0', '#3b6fd4', '#6d5bd0', '#c2557a', '#d97706', '#2f9e6f', '#0e7490'],
  shaderColorGlow: ['#6fd8f5', '#a5b4fc', '#f0abfc', '#fde68a', '#86efac', '#fdba74', '#ffffff'],
  shaderColorWarm: ['#d9804a', '#e85d9a', '#f2c14e', '#c084fc', '#4ade80', '#60a5fa'],
}

const draft = computed(() => props.modelValue)

const preview = computed(() => styleFromSettingsFields(
  props.fields.map((field) => ({ key: field.key, value: draft.value[field.key] })),
))

const groupedFields = computed(() => {
  const buckets = new Map<string, StyleField[]>()
  for (const field of props.fields) {
    const section = field.section || fallbackSection(field)
    if (!buckets.has(section)) buckets.set(section, [])
    buckets.get(section)!.push(field)
  }
  const ordered: Array<{ meta: SectionMeta; fields: StyleField[] }> = []
  for (const meta of SECTIONS) {
    const list = buckets.get(meta.key)
    if (list && list.length) ordered.push({ meta, fields: list })
  }
  return ordered
})

const cssField = computed(() => props.fields.find((field) => field.control === 'code'))
const cssValue = computed(() => cssField.value ? String(draft.value[cssField.value.key] ?? '') : '')
const cssLines = computed(() => cssValue.value ? cssValue.value.split('\n').length : 0)
const cssEnabledKey = computed(() => cssField.value ? cssField.value.key.replace('custom_css', 'custom_css_enabled') : 'style.custom_css_enabled')
const hasCustomCss = computed(() => Boolean(cssField.value) && cssValue.value.trim().length > 0 && Boolean(draft.value[cssEnabledKey.value] ?? true))

const swatches = computed(() => [
  { label: '强调色·浅', color: preview.value.accentLight },
  { label: '强调色·深', color: preview.value.accentDark },
  { label: '玻璃色调', color: preview.value.glassTint },
  { label: '底色·深', color: preview.value.shaderBgDark },
  { label: '底色·浅', color: preview.value.shaderBgLight },
  { label: '流体主色', color: preview.value.shaderColorPrimary },
  { label: '高光色', color: preview.value.shaderColorGlow },
  { label: '暖色光晕', color: preview.value.shaderColorWarm },
])

function fallbackSection(field: StyleField): string {
  const key = field.key.replace(/^style\./, '')
  if (key === 'custom_css' || key === 'custom_css_enabled') return 'custom'
  if (key.startsWith('shader_color') || key.startsWith('shader_bg')) return 'shader-color'
  if (key.startsWith('shader_hue') || key.startsWith('shader_saturation') || key.startsWith('shader_brightness') || key.startsWith('shader_contrast')) return 'shader-grade'
  if (key.startsWith('shader_')) return 'shader-motion'
  if (key.startsWith('accent_')) return 'color'
  if (key.startsWith('grid_') || key.startsWith('background_') || key === 'font_scale') return 'backdrop'
  return 'glass'
}

function fieldId(field: StyleField): string {
  return `style-field-${field.key.replace(/\./g, '-')}`
}

function patch(key: string, value: unknown) {
  emit('update:modelValue', { ...draft.value, [key]: value })
}

function resetDefaults() {
  const next = { ...draft.value }
  for (const field of props.fields) {
    const value = field.default
    next[field.key] = field.type === 'boolean' ? Boolean(value) : value ?? ''
  }
  emit('update:modelValue', next)
  emit('reset')
}

function rangeFill(field: StyleField): string {
  const min = field.minimum ?? 0
  const max = field.maximum ?? 100
  const value = Number(draft.value[field.key] ?? min)
  return `${Math.max(0, Math.min(100, ((value - min) / (max - min || 1)) * 100))}%`
}

function formatValue(field: StyleField): string {
  const value = draft.value[field.key]
  const unit = field.unit || ''
  return `${value ?? 0}${unit}`
}

function normalizeHex(value: unknown): string {
  const raw = String(value ?? '').trim().toLowerCase()
  return /^#[0-9a-f]{6}$/.test(raw) ? raw : '#000000'
}

function presetsFor(field: StyleField): string[] {
  const snake = field.key.replace(/^style\./, '')
  const camel = snake.replace(/_([a-z])/g, (_, ch: string) => ch.toUpperCase())
  return COLOR_PRESETS[camel] || []
}

function isColorField(field: StyleField): boolean {
  return field.control === 'color'
}

watch(
  preview,
  () => {
    applyStylePreview(normalizeStyleConfig(preview.value))
  },
  { immediate: true, deep: true },
)
</script>

<template>
  <div class="style-settings">
    <!-- Live preview -->
    <section class="style-preview glass-panel" aria-label="样式实时预览">
      <div class="style-preview-header">
        <div class="glass-orb style-preview-orb">
          <Sparkles :size="20" />
        </div>
        <div class="min-w-0">
          <h3 class="style-preview-title">实时预览</h3>
          <p class="style-preview-desc">调整参数会立即应用到界面预览；保存并应用后对全部访客生效。</p>
        </div>
        <button type="button" class="btn-secondary btn-compact style-reset-btn" @click="resetDefaults">
          <RotateCcw :size="15" />
          恢复默认
        </button>
      </div>

      <div class="style-preview-samples">
        <div class="style-preview-chip">
          <span class="source-tag">玻璃卡片</span>
          <span class="style-preview-text">
            模糊 {{ Math.round(preview.glassBlur) }}px · 饱和度 {{ Math.round(preview.glassSaturation) }}% · 不透明度 {{ Math.round(preview.glassOpacity) }}% · 圆角 {{ Math.round(preview.glassRadius) }}px
          </span>
        </div>
        <div class="style-preview-actions">
          <span class="btn-primary btn-compact">主要按钮</span>
          <span class="btn-secondary btn-compact">次要按钮</span>
          <span class="filter-pill filter-pill-active">筛选标签</span>
          <span class="filter-pill">普通标签</span>
          <span class="source-tag">来源标签</span>
        </div>
        <div class="style-preview-input input-field">输入框样式示例</div>
      </div>

      <div class="style-swatch-row" aria-hidden="true">
        <span v-for="swatch in swatches" :key="swatch.label" class="style-swatch">
          <span class="style-swatch-dot" :style="{ background: swatch.color }"></span>
          {{ swatch.label }}
        </span>
      </div>

      <p class="style-preview-note">
        着色器：{{ preview.backgroundEnabled ? '动态流体' : '静态渐变' }} · 流速 {{ preview.backgroundSpeed }}% · 流动 {{ preview.shaderFlow }}% · 色相 {{ preview.shaderHue }}° · 饱和度 {{ preview.shaderSaturation }}% · 亮度 {{ preview.shaderBrightness }}% · 对比度 {{ preview.shaderContrast }}%
      </p>
      <p class="style-preview-note">
        背景：{{ preview.gridEnabled ? '网格底纹' : '无网格' }} {{ preview.gridSize }}px · 玻璃色调 {{ preview.glassTint }}（{{ preview.glassTintStrength }}%）· 自定义 CSS {{ hasCustomCss ? '已启用' : '未启用' }}
      </p>
    </section>

    <div class="style-group-stack">
      <section v-for="group in groupedFields" :key="group.meta.key" class="style-group">
        <header class="style-group-head">
          <span class="style-group-icon">
            <component :is="group.meta.icon" :size="17" />
          </span>
          <div class="min-w-0">
            <h3 class="style-group-title">{{ group.meta.title }}</h3>
            <p class="style-group-desc">{{ group.meta.desc }}</p>
          </div>
        </header>

        <div class="style-group-body">
          <template v-for="field in group.fields" :key="field.key">
            <!-- Switch -->
            <div v-if="field.control === 'switch'" class="style-field-row style-switch-row">
              <div class="min-w-0">
                <label :for="fieldId(field)" class="style-field-label">{{ field.label }}</label>
                <p v-if="field.help" class="style-field-help">{{ field.help }}</p>
              </div>
              <button
                :id="fieldId(field)"
                type="button"
                role="switch"
                :aria-checked="Boolean(draft[field.key])"
                :aria-label="field.label"
                :class="['style-switch', { 'is-on': Boolean(draft[field.key]) }]"
                @click="patch(field.key, !draft[field.key])"
              >
                <span class="style-switch-thumb"></span>
              </button>
            </div>

            <!-- Color -->
            <div v-else-if="isColorField(field)" class="style-field-row">
              <div class="style-range-head">
                <label :for="fieldId(field)" class="style-field-label">{{ field.label }}</label>
                <span class="style-range-value style-color-code">{{ normalizeHex(draft[field.key]) }}</span>
              </div>
              <p v-if="field.help" class="style-field-help">{{ field.help }}</p>
              <div class="style-color-row">
                <span class="style-color-well">
                  <input
                    :id="fieldId(field)"
                    type="color"
                    :value="normalizeHex(draft[field.key])"
                    :aria-label="field.label"
                    @input="patch(field.key, ($event.target as HTMLInputElement).value)"
                  />
                </span>
                <div class="style-color-presets">
                  <button
                    v-for="preset in presetsFor(field)"
                    :key="preset"
                    type="button"
                    :class="['style-color-preset', { 'is-active': normalizeHex(draft[field.key]) === preset }]"
                    :style="{ background: preset }"
                    :title="`使用 ${preset}`"
                    :aria-label="`${field.label} 预设 ${preset}`"
                    @click="patch(field.key, preset)"
                  ></button>
                </div>
              </div>
            </div>

            <!-- Range -->
            <div v-else-if="field.control === 'range'" class="style-field-row style-range-row">
              <div class="style-range-head">
                <div class="min-w-0">
                  <label :for="fieldId(field)" class="style-field-label">{{ field.label }}</label>
                  <p v-if="field.help" class="style-field-help">{{ field.help }}</p>
                </div>
                <span class="style-range-value time-code">{{ formatValue(field) }}</span>
              </div>
              <div class="style-range-line">
                <span class="style-range-minmax">{{ field.minimum ?? 0 }}{{ field.unit }}</span>
                <input
                  :id="fieldId(field)"
                  type="range"
                  class="style-range"
                  :min="field.minimum ?? 0"
                  :max="field.maximum ?? 100"
                  :step="field.step ?? 1"
                  :value="Number(draft[field.key] ?? 0)"
                  :aria-label="field.label"
                  :style="{ '--range-fill': rangeFill(field) }"
                  @input="patch(field.key, Number(($event.target as HTMLInputElement).value))"
                />
                <span class="style-range-minmax">{{ field.maximum ?? 100 }}{{ field.unit }}</span>
              </div>
            </div>

            <!-- Custom CSS -->
            <div v-else-if="field.control === 'code'" class="style-field-row style-css-panel">
              <div class="flex flex-wrap items-start justify-between gap-3">
                <div class="min-w-0">
                  <label :for="fieldId(field)" class="style-field-label">{{ field.label }}</label>
                  <p v-if="field.help" class="style-field-help">{{ field.help }}</p>
                </div>
                <label class="inline-flex items-center gap-2 text-sm text-gray-600 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    class="w-4 h-4"
                    :checked="Boolean(draft[cssEnabledKey])"
                    @change="patch(cssEnabledKey, ($event.target as HTMLInputElement).checked)"
                  />
                  <span>启用</span>
                </label>
              </div>
              <div class="style-css-editor mt-3">
                <div class="style-css-toolbar">
                  <span class="inline-flex items-center gap-1.5"><Code2 :size="14" /> 自定义 CSS</span>
                  <span class="style-css-counter">{{ cssLines }} 行 · {{ cssValue.length }} / {{ field.max_length ?? 20000 }} 字符</span>
                </div>
                <textarea
                  :id="fieldId(field)"
                  :value="cssValue"
                  :maxlength="field.max_length ?? 20000"
                  rows="11"
                  spellcheck="false"
                  autocomplete="off"
                  autocapitalize="off"
                  class="style-css-input"
                  placeholder="/* 例如 */&#10;:root { --accent: #ffb38a; }&#10;.btn-primary { letter-spacing: 0.02em; }"
                  @input="patch(field.key, ($event.target as HTMLTextAreaElement).value)"
                />
                <p v-if="hasCustomCss" class="style-css-hint">自定义 CSS 已注入预览，保存并应用后持久化到服务器。</p>
              </div>
            </div>

            <!-- Generic fallback -->
            <div v-else class="style-field-row">
              <label :for="fieldId(field)" class="style-field-label">{{ field.label }}</label>
              <p v-if="field.help" class="style-field-help">{{ field.help }}</p>
              <input
                :id="fieldId(field)"
                :value="draft[field.key]"
                class="input-field mt-2"
                @input="patch(field.key, ($event.target as HTMLInputElement).value)"
              />
            </div>
          </template>
        </div>
      </section>
    </div>
  </div>
</template>
