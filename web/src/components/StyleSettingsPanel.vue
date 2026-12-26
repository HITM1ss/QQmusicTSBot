<script setup lang="ts">
import { computed, watch } from 'vue'
import { Code2, Palette, RotateCcw } from 'lucide-vue-next'
import { applyStylePreview, normalizeStyleConfig, styleFromSettingsFields } from '../appConfig'

interface StyleField {
  key: string
  group: string
  label: string
  type: string
  value: unknown
  help: string
  control?: string
  step?: number | null
  unit?: string
  max_length?: number | null
  default?: unknown
  minimum: number | null
  maximum: number | null
}

const props = defineProps<{
  fields: StyleField[]
  modelValue: Record<string, any>
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: Record<string, any>): void
  (e: 'reset'): void
}>()

const draft = computed(() => props.modelValue)

const preview = computed(() => styleFromSettingsFields(
  props.fields.map((field) => ({ key: field.key, value: draft.value[field.key] })),
))

const switches = computed(() => props.fields.filter((field) => field.control === 'switch' && field.key !== 'style.custom_css_enabled'))
const sliders = computed(() => props.fields.filter((field) => field.control === 'range'))
const cssField = computed(() => props.fields.find((field) => field.control === 'code'))
const cssValue = computed(() => cssField.value ? String(draft.value[cssField.value.key] ?? '') : '')
const cssLines = computed(() => cssValue.value ? cssValue.value.split('\n').length : 0)
const cssEnabledKey = computed(() => cssField.value ? cssField.value.key.replace('custom_css', 'custom_css_enabled') : 'style.custom_css_enabled')
const hasCustomCss = computed(() => Boolean(cssField.value) && cssValue.value.trim().length > 0 && Boolean(draft.value[cssEnabledKey.value] ?? true))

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
          <Palette :size="20" />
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
          <span class="style-preview-text">模糊 {{ Math.round(preview.glassBlur) }}px · 饱和度 {{ Math.round(preview.glassSaturation) }}% · 不透明度 {{ Math.round(preview.glassOpacity) }}%</span>
        </div>
        <div class="style-preview-actions">
          <span class="btn-primary btn-compact">主要按钮</span>
          <span class="btn-secondary btn-compact">次要按钮</span>
          <span class="filter-pill filter-pill-active">筛选标签</span>
          <span class="filter-pill">普通标签</span>
        </div>
        <div class="style-preview-input input-field">输入框样式示例</div>
        <p class="style-preview-note">
          背景：{{ preview.backgroundEnabled ? '动态流体' : '静态渐变' }} · 流速 {{ preview.backgroundSpeed }}% · 自定义 CSS {{ hasCustomCss ? '已启用' : '未启用' }}
        </p>
      </div>
    </section>

    <!-- Switches -->
    <section v-if="switches.length" class="theme-settings-panel style-switch-grid">
      <div v-for="field in switches" :key="field.key" class="style-switch-row p-4 md:p-5">
        <div class="min-w-0">
          <label :for="field.key" class="text-sm font-semibold text-gray-800">{{ field.label }}</label>
          <p v-if="field.help" class="text-[13px] leading-5 text-gray-500 mt-1">{{ field.help }}</p>
        </div>
        <button
          :id="field.key"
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
    </section>

    <!-- Sliders -->
    <section v-if="sliders.length" class="theme-settings-panel divide-y divide-gray-100">
      <div v-for="field in sliders" :key="field.key" class="style-field-row p-4 md:p-5">
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <div class="min-w-0">
            <label :for="field.key" class="text-sm font-semibold text-gray-800">{{ field.label }}</label>
            <p v-if="field.help" class="text-[13px] leading-5 text-gray-500 mt-1">{{ field.help }}</p>
          </div>
          <span class="style-range-value time-code">{{ draft[field.key] }}{{ field.unit }}</span>
        </div>
        <input
          :id="field.key"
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
      </div>
    </section>

    <!-- Custom CSS -->
    <section v-if="cssField" class="theme-settings-panel p-4 md:p-5 style-css-panel">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <label :for="cssField.key" class="text-sm font-semibold text-gray-800">{{ cssField.label }}</label>
          <p v-if="cssField.help" class="text-[13px] leading-5 text-gray-500 mt-1">{{ cssField.help }}</p>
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
          <span class="style-css-counter">{{ cssLines }} 行 · {{ cssValue.length }} / {{ cssField.max_length ?? 20000 }} 字符</span>
        </div>
        <textarea
          :id="cssField.key"
          :value="cssValue"
          :maxlength="cssField.max_length ?? 20000"
          rows="11"
          spellcheck="false"
          autocomplete="off"
          autocapitalize="off"
          class="style-css-input"
          placeholder="/* 例如 */&#10;:root { --accent: #ffb38a; }&#10;.btn-primary { letter-spacing: 0.02em; }"
          @input="patch(cssField.key, ($event.target as HTMLTextAreaElement).value)"
        />
        <p v-if="hasCustomCss" class="style-css-hint">自定义 CSS 已注入预览，保存并应用后持久化到服务器。</p>
      </div>
    </section>
  </div>
</template>
