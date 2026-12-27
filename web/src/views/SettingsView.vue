<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Bot, Check, Eye, EyeOff, FileText, Image as ImageIcon, KeyRound, LogOut, RefreshCw, Save, ServerCog, Trash2, Upload } from 'lucide-vue-next'
import { apiDelete, apiGet, apiPut, apiPutFile, apiUrl } from '../api'
import { logout } from '../auth'
import { appConfig, applyStyle, loadAppBranding, restoreAppliedStyle, styleFromSettingsFields } from '../appConfig'
import FloatingToast from '../components/FloatingToast.vue'
import StyleSettingsPanel from '../components/StyleSettingsPanel.vue'
import CookieView from './CookieView.vue'
import UpdatePanel from '../components/UpdatePanel.vue'
import { activeSettingsGroup, normalizeSettingsGroup, SETTINGS_GROUPS } from '../settingsGroups'

interface SettingField {
  key: string
  group: string
  label: string
  type: 'string' | 'integer' | 'boolean' | 'secret' | 'password' | 'url' | 'select' | 'multiline'
  value: unknown
  configured: boolean
  sensitive: boolean
  restart: 'none' | 'voice' | 'backend'
  minimum: number | null
  maximum: number | null
  options: string[]
  help: string
  control?: string
  step?: number | null
  unit?: string
  max_length?: number | null
  default?: unknown
}

interface SettingsPayload {
  fields: SettingField[]
  assets: ManagedAsset[]
  bootstrap: Record<string, unknown>
  voice_restart_requested?: boolean
  voice_config_revision?: string
  backend_restart_required?: boolean
  apply_pending?: boolean
}

interface ManagedAsset {
  key: string
  group: string
  label: string
  configured: boolean
  url: string
  default_url: string
  version: number
  restart: 'none' | 'voice'
  accept: string
  max_size_mb: number
  storage_path: string
  help: string
}

type LogSource = 'bot' | 'teamspeak'

interface LogPayload {
  source: LogSource
  title: string
  content: string
  line_count: number
  message: string
}

const router = useRouter()
const route = useRoute()
const payload = ref<SettingsPayload | null>(null)
const activeGroup = activeSettingsGroup
activeGroup.value = normalizeSettingsGroup(route.query.group)
const draft = ref<Record<string, any>>({})
const revealed = ref<Record<string, boolean>>({})
const assetBusy = ref<Record<string, boolean>>({})
const loading = ref(true)
const saving = ref(false)
const applying = ref(false)
const error = ref('')
const activeLogSource = ref<LogSource>('bot')
const logPayload = ref<LogPayload | null>(null)
const logLines = ref(200)
const logsLoading = ref(false)
const logsClearing = ref(false)
const logsError = ref('')
const toastMessage = ref('')
const toastType = ref<'success' | 'error' | 'info'>('info')
let toastTimer: ReturnType<typeof setTimeout> | null = null
let waitGeneration = 0
let logLoadGeneration = 0

const activeFields = computed(() => payload.value?.fields.filter((field) => field.group === activeGroup.value) || [])
const activeAssets = computed(() => payload.value?.assets.filter((asset) => asset.group === activeGroup.value) || [])
const isStyleGroup = computed(() => activeGroup.value === 'style')
const styleFields = computed(() => activeFields.value.filter((field) => field.key.startsWith('style.')))
const activeNeedsVoiceRestart = computed(() => (
  activeFields.value.some((field) => field.restart === 'voice')
  || activeAssets.value.some((asset) => asset.restart === 'voice')
))

function hydrate(result: SettingsPayload) {
  payload.value = result
  const next: Record<string, any> = {}
  for (const field of result.fields) {
    next[field.key] = field.sensitive ? '' : field.value
  }
  draft.value = next
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    hydrate(await apiGet<SettingsPayload>('/admin/settings'))
  } catch (e: any) {
    error.value = String(e?.message || e)
    showToast(error.value, 'error', 8000)
  } finally {
    loading.value = false
  }
}

async function loadLogs(source = activeLogSource.value) {
  const generation = ++logLoadGeneration
  logsLoading.value = true
  logsError.value = ''
  if (logPayload.value?.source !== source) {
    logPayload.value = null
  }
  try {
    const result = await apiGet<LogPayload>(`/admin/logs/${source}?lines=${logLines.value}`)
    if (generation === logLoadGeneration) {
      logPayload.value = result
    }
  } catch (e: any) {
    if (generation === logLoadGeneration) {
      logsError.value = String(e?.message || e)
      logPayload.value = null
    }
  } finally {
    if (generation === logLoadGeneration) {
      logsLoading.value = false
    }
  }
}

function selectLogSource(source: LogSource) {
  activeLogSource.value = source
  void loadLogs(source)
}

async function clearLogs() {
  const source = activeLogSource.value
  logsClearing.value = true
  logsError.value = ''
  ++logLoadGeneration
  try {
    await apiDelete(`/admin/logs/${source}`)
    logPayload.value = null
    await loadLogs(source)
    showToast('历史机器人日志已清除', 'success')
  } catch (e: any) {
    logsError.value = String(e?.message || e)
    showToast(logsError.value, 'error', 8000)
  } finally {
    logsClearing.value = false
  }
}

function showToast(message: string, type: 'success' | 'error' | 'info', duration = 4500) {
  if (toastTimer) clearTimeout(toastTimer)
  toastMessage.value = message
  toastType.value = type
  if (duration > 0) {
    toastTimer = setTimeout(() => {
      toastMessage.value = ''
      toastTimer = null
    }, duration)
  }
}

function closeToast() {
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = null
  toastMessage.value = ''
}

function delay(milliseconds: number) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds))
}

async function waitForVoiceRevision(revision: string, timeoutMs = 60000) {
  const generation = ++waitGeneration
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline && generation === waitGeneration) {
    try {
      const status = await apiGet<{ voice_connected?: boolean; voice_config_revision?: string }>('/voice/status')
      if (status.voice_connected && status.voice_config_revision === revision) return
    } catch {
      // A short connection failure is expected while Voice is restarting.
    }
    await delay(1000)
  }
  if (generation !== waitGeneration) throw new Error('等待已取消')
  throw new Error('Voice 未在 60 秒内恢复，请检查 Voice 服务日志')
}

async function persistSettings(apply: boolean) {
  if (apply) applying.value = true
  else saving.value = true
  error.value = ''
  try {
    const result = await apiPut<SettingsPayload>('/admin/settings', { values: draft.value, apply })
    hydrate(result)
    if (activeGroup.value === 'style') {
      applyStyle(styleFromSettingsFields(result.fields))
    }
    if (!apply) {
      showToast('配置已保存', 'success')
      return
    }

    await loadAppBranding()
    if (activeGroup.value === 'style') {
      applyStyle(styleFromSettingsFields(result.fields))
    }
    if (result.voice_restart_requested && result.voice_config_revision) {
      showToast('正在等待 Voice 重启', 'info', 0)
      await waitForVoiceRevision(result.voice_config_revision)
      showToast('已重启成功', 'success')
    } else if (result.backend_restart_required) {
      showToast('配置已应用，后端服务将在下次启动时使用新配置', 'success', 6500)
    } else {
      showToast('配置已应用', 'success')
    }
  } catch (e: any) {
    error.value = String(e?.message || e)
    showToast(error.value, 'error', 8000)
  } finally {
    if (apply) applying.value = false
    else saving.value = false
  }
}

async function saveConfig() {
  await persistSettings(false)
}

async function applyConfig() {
  await persistSettings(true)
}

function assetPreviewUrl(asset: ManagedAsset): string {
  const url = asset.url || asset.default_url
  if (!url) return ''
  return `${apiUrl(url)}?v=${asset.version}`
}

async function uploadAsset(asset: ManagedAsset, event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  assetBusy.value[asset.key] = true
  error.value = ''
  try {
    const result = await apiPutFile<{ voice_restart_requested?: boolean; voice_config_revision?: string }>(`/admin/assets/${asset.key}`, file)
    await load()
    if (asset.key === 'web-app-icon') await loadAppBranding()
    if (result.voice_restart_requested && result.voice_config_revision) {
      showToast('正在等待 Voice 重启', 'info', 0)
      await waitForVoiceRevision(result.voice_config_revision)
      showToast('已重启成功', 'success')
    } else {
      showToast('图片已上传并生效', 'success')
    }
  } catch (e: any) {
    error.value = String(e?.message || e)
    showToast(error.value, 'error', 8000)
  } finally {
    assetBusy.value[asset.key] = false
  }
}

async function clearAsset(asset: ManagedAsset) {
  assetBusy.value[asset.key] = true
  error.value = ''
  try {
    const result = await apiDelete<{ voice_restart_requested?: boolean; voice_config_revision?: string }>(`/admin/assets/${asset.key}`)
    await load()
    if (asset.key === 'web-app-icon') await loadAppBranding()
    if (result.voice_restart_requested && result.voice_config_revision) {
      showToast('正在等待 Voice 重启', 'info', 0)
      await waitForVoiceRevision(result.voice_config_revision)
      showToast('已重启成功', 'success')
    } else {
      showToast('图片已清除，已恢复默认图标', 'success')
    }
  } catch (e: any) {
    error.value = String(e?.message || e)
    showToast(error.value, 'error', 8000)
  } finally {
    assetBusy.value[asset.key] = false
  }
}

function clearSecret(field: SettingField) {
  draft.value[field.key] = null
  field.configured = false
}

watch(activeGroup, (group) => {
  error.value = ''
  if (group === 'logs') {
    void loadLogs()
  }
  if (group !== 'style') {
    restoreAppliedStyle()
  }
})

async function signOut() {
  await logout()
  await router.replace('/login')
}

onMounted(load)
onBeforeUnmount(() => {
  waitGeneration += 1
  if (toastTimer) clearTimeout(toastTimer)
  restoreAppliedStyle()
})
</script>

<template>
  <div class="theme-settings-shell">
    <header class="theme-settings-header glass-panel">
      <div class="min-w-0">
        <h1 class="page-heading">
          <ServerCog :size="22" class="page-heading-icon" />
          系统配置
        </h1>
        <p class="page-subtitle">{{ isStyleGroup ? '磨砂玻璃、动态背景与自定义 CSS' : '运行配置与服务连接' }}</p>
      </div>
      <div class="ml-auto flex flex-wrap items-center justify-end gap-1.5">
        <template v-if="isStyleGroup">
          <button class="btn-secondary btn-compact settings-header-action" type="button" :disabled="loading || saving || applying" @click="saveConfig">
            <Save :size="16" />
            {{ saving ? '正在保存' : '保存配置' }}
          </button>
          <button class="btn-primary btn-compact settings-header-action" type="button" :disabled="loading || saving || applying" @click="applyConfig">
            <RefreshCw :size="16" :class="applying ? 'animate-spin' : ''" />
            {{ applying ? '正在应用' : '应用配置' }}
          </button>
        </template>
        <template v-else-if="!['authorization', 'logs', 'updates'].includes(activeGroup)">
          <button class="btn-secondary btn-compact settings-header-action" type="button" :disabled="loading || saving || applying" @click="saveConfig">
            <Save :size="16" />
            {{ saving ? '正在保存' : '保存配置' }}
          </button>
          <button class="btn-primary btn-compact settings-header-action" type="button" :disabled="loading || saving || applying" @click="applyConfig">
            <RefreshCw :size="16" :class="applying ? 'animate-spin' : ''" />
            {{ applying ? '正在应用' : '应用配置' }}
          </button>
        </template>
        <RouterLink to="/change-password" class="theme-toolbar-btn" title="修改管理员密码" aria-label="修改管理员密码">
          <KeyRound :size="19" />
        </RouterLink>
        <button type="button" class="theme-toolbar-btn" title="退出管理员登录" aria-label="退出管理员登录" @click="signOut">
          <LogOut :size="19" />
        </button>
      </div>
    </header>

    <div class="flex-1 min-h-0 flex flex-col">
      <main class="theme-settings-workspace scrollbar-thin">
        <div class="max-w-3xl mx-auto">
          <div v-if="loading" class="py-20 text-center text-gray-500">正在加载配置...</div>
          <template v-else-if="payload">
            <div class="mb-5 flex flex-wrap items-center justify-between gap-2">
              <h2 class="settings-section-heading">{{ SETTINGS_GROUPS.find((item) => item.key === activeGroup)?.label }}</h2>
              <span v-if="activeNeedsVoiceRestart" class="theme-settings-restart">应用时自动重启 Voice</span>
            </div>

            <section v-if="activeGroup === 'logs'" class="theme-settings-panel">
              <div class="p-4 md:p-5 border-b border-gray-100 flex flex-col gap-4">
                <div class="flex flex-wrap items-center gap-2">
                  <div class="segmented-control" role="group" aria-label="日志来源">
                    <button
                      type="button"
                      :aria-pressed="activeLogSource === 'bot'"
                      :class="['segment-tab', { 'segment-tab-active': activeLogSource === 'bot' }]"
                      :disabled="logsClearing"
                      @click="selectLogSource('bot')"
                    >
                      <Bot :size="15" />
                      机器人日志
                    </button>
                    <button
                      type="button"
                      :aria-pressed="activeLogSource === 'teamspeak'"
                      :class="['segment-tab', { 'segment-tab-active': activeLogSource === 'teamspeak' }]"
                      :disabled="logsClearing"
                      @click="selectLogSource('teamspeak')"
                    >
                      <FileText :size="15" />
                      TS 服务器日志
                    </button>
                  </div>
                  <div class="ml-auto flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      class="btn-secondary btn-danger btn-compact"
                      :disabled="logsLoading || logsClearing || activeLogSource !== 'bot'"
                      :title="activeLogSource === 'bot' ? '清除后端和 Voice 的历史日志，继续记录新日志' : 'TS 服务器日志仅支持查看，请在 TS 宿主机清除'"
                      @click="clearLogs"
                    >
                      <Trash2 :size="15" />
                      {{ logsClearing ? '正在清除...' : '清除日志' }}
                    </button>
                    <label class="text-[13px] text-gray-500 flex items-center gap-2 whitespace-nowrap">
                      显示
                      <select v-model.number="logLines" class="input-field settings-select py-1.5 text-sm" :disabled="logsLoading || logsClearing" @change="loadLogs()">
                        <option :value="100">100 行</option>
                        <option :value="200">200 行</option>
                        <option :value="500">500 行</option>
                      </select>
                    </label>
                    <button type="button" class="btn-secondary btn-compact" :disabled="logsLoading || logsClearing" @click="loadLogs()">
                      <RefreshCw :size="15" :class="logsLoading ? 'animate-spin' : ''" />
                      刷新
                    </button>
                  </div>
                </div>
                <p class="text-[13px] leading-5 text-gray-500">
                  仅管理员可查看和清除机器人日志。TS 服务器日志仅支持查看，需要在“ServerQuery 兼容”中配置有读取权限的账号。
                </p>
              </div>

              <div class="p-4 md:p-5">
                <div v-if="logsLoading && !logPayload" class="py-12 text-center text-sm text-gray-500">正在读取日志...</div>
                <div v-else-if="logsError" class="status-error mb-3" role="alert">{{ logsError }}</div>
                <template v-else>
                  <div v-if="logPayload?.message" class="status-warning mb-3">{{ logPayload.message }}</div>
                  <pre class="log-console">{{ logPayload?.content || '暂无可显示日志。' }}</pre>
                  <p v-if="logPayload" class="mt-3 text-[13px] leading-5 text-gray-400">已读取 {{ logPayload.line_count }} 行；新日志使用北京时间（UTC+8），旧版机器人日志保留原时间。密码、Cookie 和 Token 会自动隐藏。</p>
                </template>
              </div>
            </section>

            <CookieView v-if="activeGroup === 'authorization'" embedded />
            <UpdatePanel v-if="activeGroup === 'updates'" />

            <StyleSettingsPanel
              v-if="isStyleGroup && styleFields.length"
              :fields="styleFields"
              :model-value="draft"
              @update:model-value="draft = $event"
            />

            <section v-if="activeAssets.length" class="theme-settings-panel divide-y divide-gray-100 mb-6">
              <div v-for="asset in activeAssets" :key="asset.key" class="p-4 md:p-5 grid md:grid-cols-[240px_minmax(0,1fr)] gap-3 md:gap-6 items-center">
                <div>
                  <div class="text-sm font-semibold text-gray-800">{{ asset.label }}</div>
                  <p class="text-[13px] leading-5 text-gray-500 mt-1">{{ asset.help }}</p>
                  <p class="text-[13px] text-gray-400 mt-1 font-mono break-all">{{ asset.storage_path }}</p>
                </div>
                <div class="flex flex-wrap items-center gap-3 min-w-0">
                  <div class="asset-preview">
                    <img v-if="assetPreviewUrl(asset)" :src="assetPreviewUrl(asset)" :alt="asset.label" />
                    <ImageIcon v-else :size="22" />
                  </div>
                  <div class="min-w-0 flex-1">
                    <div class="text-sm text-gray-700">{{ asset.configured ? '已上传' : (asset.default_url ? '使用默认图标' : '尚未上传') }}</div>
                    <div class="text-[13px] text-gray-500 mt-1">PNG、JPEG、WebP、GIF，最大 {{ asset.max_size_mb }} MiB</div>
                  </div>
                  <div class="flex items-center gap-1.5">
                    <label :class="['btn-secondary btn-compact cursor-pointer', assetBusy[asset.key] ? 'opacity-50 pointer-events-none' : '']">
                      <Upload :size="16" />
                      {{ asset.configured ? '更换' : '上传' }}
                      <input type="file" class="sr-only" :accept="asset.accept" :disabled="assetBusy[asset.key]" @change="uploadAsset(asset, $event)" />
                    </label>
                    <button v-if="asset.configured" type="button" class="row-action-btn is-danger" :disabled="assetBusy[asset.key]" title="清除上传的图片，恢复默认图标" aria-label="恢复默认图标" @click="clearAsset(asset)">
                      <Trash2 :size="17" />
                    </button>
                  </div>
                </div>
              </div>
            </section>

            <section v-if="activeFields.length && !isStyleGroup" class="theme-settings-panel divide-y divide-gray-100">
              <div v-for="field in activeFields" :key="field.key" class="p-4 md:p-5 grid md:grid-cols-[240px_minmax(0,1fr)] gap-2 md:gap-6 items-center">
                <div>
                  <label :for="field.key" class="text-sm font-semibold text-gray-800">{{ field.label }}</label>
                  <p v-if="field.help" class="text-[13px] leading-5 text-gray-500 mt-1">{{ field.help }}</p>
                  <p v-if="field.sensitive && field.configured" class="text-[13px] text-green-600 mt-1 flex items-center gap-1"><Check :size="13" /> 已配置</p>
                </div>

                <label v-if="field.type === 'boolean'" class="inline-flex items-center gap-3 cursor-pointer">
                  <input v-model="draft[field.key]" type="checkbox" class="w-4 h-4" />
                  <span class="text-sm text-gray-600">{{ draft[field.key] ? '启用' : '停用' }}</span>
                </label>

                <select v-else-if="field.type === 'select'" :id="field.key" v-model="draft[field.key]" class="input-field w-full">
                  <option v-for="option in field.options" :key="option" :value="option">{{ option }}</option>
                </select>

                <textarea v-else-if="field.type === 'multiline'" :id="field.key" v-model="draft[field.key]" rows="4" class="input-field w-full resize-y" />

                <div v-else-if="field.sensitive" class="flex gap-2 min-w-0">
                  <div class="relative flex-1 min-w-0">
                    <input
                      :id="field.key"
                      v-model="draft[field.key]"
                      :type="revealed[field.key] ? 'text' : 'password'"
                      :placeholder="field.configured ? '留空表示保持当前值' : '尚未配置'"
                      autocomplete="new-password"
                      class="input-field w-full pr-10 font-mono text-sm"
                    />
                    <button type="button" class="absolute right-2.5 top-1/2 -translate-y-1/2 row-action-btn" :title="revealed[field.key] ? '隐藏' : '显示'" :aria-label="revealed[field.key] ? '隐藏内容' : '显示内容'" @click="revealed[field.key] = !revealed[field.key]">
                      <EyeOff v-if="revealed[field.key]" :size="17" />
                      <Eye v-else :size="17" />
                    </button>
                  </div>
                  <button v-if="field.configured" type="button" class="btn-secondary btn-danger btn-compact" @click="clearSecret(field)">清除</button>
                </div>

                <input
                  v-else
                  :id="field.key"
                  v-model="draft[field.key]"
                  :type="field.type === 'integer' ? 'number' : field.type === 'url' ? 'url' : 'text'"
                  :min="field.minimum ?? undefined"
                  :max="field.maximum ?? undefined"
                  class="input-field w-full"
                />
              </div>
            </section>

            <section v-if="activeGroup === 'backend'" class="glass-panel mt-6 rounded-3xl p-5">
              <h3 class="settings-section-heading mb-4 text-base">启动配置（只读）</h3>
              <dl class="grid sm:grid-cols-2 gap-x-6 gap-y-3 text-sm">
                <div v-for="(value, key) in payload.bootstrap" :key="key" class="min-w-0">
                  <dt class="text-gray-500">{{ key }}</dt>
                  <dd class="text-gray-800 font-mono break-all mt-0.5">{{ value }}</dd>
                </div>
              </dl>
            </section>

          </template>
          <p v-if="error && !payload" class="text-red-600 mt-4" role="alert">{{ error }}</p>
        </div>
      </main>
    </div>
    <FloatingToast :message="toastMessage" :type="toastType" @close="closeToast" />
  </div>
</template>
