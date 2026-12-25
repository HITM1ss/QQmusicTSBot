<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { apiGet, apiPost } from '../api'
import ReleaseNotes from './ReleaseNotes.vue'

declare const __TSBOT_BUILD_INFO__: { version: string; revision: string }
const frontend = __TSBOT_BUILD_INFO__
const backend = ref<{ version: string; revision: string } | null>(null)
const latest = ref<{ version: string; url: string; notes?: string } | null>(null)
const updateAvailable = ref<boolean | null>(null)
type ImageSource = 'ghcr' | 'nju'
const imageSource = ref<ImageSource>('ghcr')
const sourceLabel = computed(() => imageSource.value === 'ghcr' ? '原地址（GHCR）' : '南大源')
const updater = ref<{ available: boolean; state: string; message: string; version?: string; progress?: number | null; image_source?: ImageSource } | null>(null)
const checking = ref(false)
const submitting = ref(false)
const confirming = ref(false)
const dialogElement = ref<HTMLElement | null>(null)
const error = ref('')
let timer: number | undefined
let alive = true
let refreshDeadline = 0
const updating = computed(() => submitting.value || ['pending', 'running'].includes(updater.value?.state || ''))
const mismatched = computed(() => backend.value && frontend.version !== backend.value.version)

function versionLabel(version?: string) {
  return !version || version === 'development' ? '开发版' : version
}

async function refresh() {
  const results = await Promise.allSettled([
    apiGet<{ version: string; revision: string }>('/admin/version'),
    apiGet<NonNullable<typeof updater.value>>('/admin/update/status'),
  ])
  if (!alive) return
  if (results[0].status === 'fulfilled') {
    backend.value = results[0].value
    error.value = ''
  } else if (!updating.value) error.value = '无法读取后端版本，请检查服务连接'
  if (results[1].status === 'fulfilled') {
    const status = results[1].value
    if (status.image_source && ['pending', 'running'].includes(status.state)) {
      imageSource.value = status.image_source
    }
    updater.value = results[1].value
    if (['pending', 'running'].includes(updater.value.state)) scheduleRefresh()
  }
}

function scheduleRefresh() {
  window.clearTimeout(timer)
  if (!refreshDeadline) refreshDeadline = Date.now() + 60 * 60 * 1000
  if (Date.now() > refreshDeadline) {
    error.value = '等待更新超时，请查看宿主机更新服务日志，并手动刷新状态'
    return
  }
  if (alive) timer = window.setTimeout(async () => {
    try { await refresh() } catch { /* Services may be restarting. */ }
    if (alive && updating.value) scheduleRefresh()
  }, 3000)
}

async function checkUpdate() {
  checking.value = true
  error.value = ''
  try {
    const result = await apiGet<{ current: NonNullable<typeof backend.value>; latest: NonNullable<typeof latest.value>; update_available: boolean | null }>('/admin/update/check')
    backend.value = result.current
    latest.value = result.latest
    updateAvailable.value = result.update_available
  } catch (e: any) {
    error.value = String(e?.message || e)
  } finally {
    checking.value = false
  }
}

function requestUpdate() {
  if (!latest.value || updateAvailable.value !== true || updating.value) return
  error.value = ''
  confirming.value = true
  void nextTick(() => dialogElement.value?.focus())
}

function closeConfirm() {
  if (submitting.value) return
  confirming.value = false
}

async function confirmUpdate() {
  if (!latest.value || submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    const result = await apiPost<{ version: string; image_source: ImageSource }>('/admin/update', { version: latest.value?.version, image_source: imageSource.value })
    refreshDeadline = 0
    updater.value = { available: true, state: 'pending', message: '更新请求已提交', version: result.version, image_source: result.image_source }
    confirming.value = false
    scheduleRefresh()
  } catch (e: any) {
    error.value = String(e?.message || e)
  } finally {
    submitting.value = false
  }
}

function reloadPage() { window.location.reload() }

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && confirming.value) closeConfirm()
}

onMounted(() => {
  void refresh()
  window.addEventListener('keydown', onKeydown)
})
onUnmounted(() => {
  alive = false
  window.clearTimeout(timer)
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <section class="theme-settings-panel p-5 md:p-6 space-y-5">
    <dl class="grid grid-cols-1 sm:grid-cols-2 gap-4">
      <div>
        <dt class="text-[13px] text-gray-500">前端版本</dt>
        <dd class="mt-1 font-mono text-gray-900">{{ versionLabel(frontend.version) }} <span v-if="frontend.revision" class="font-sans text-[13px] text-gray-400">{{ frontend.revision.slice(0, 7) }}</span></dd>
      </div>
      <div>
        <dt class="text-[13px] text-gray-500">后端版本</dt>
        <dd class="mt-1 font-mono text-gray-900">{{ backend ? versionLabel(backend.version) : '读取中…' }} <span v-if="backend?.revision" class="font-sans text-[13px] text-gray-400">{{ backend.revision.slice(0, 7) }}</span></dd>
      </div>
    </dl>
    <p v-if="mismatched" class="status-warning">前后端版本不同，请确认服务已更新并刷新页面。</p>
    <div class="border-t border-gray-100 pt-4 space-y-3">
      <p v-if="latest" class="text-sm text-gray-700">
        最新稳定版：<a :href="latest.url" target="_blank" rel="noopener noreferrer" class="font-medium text-blue-600 underline underline-offset-2">{{ latest.version }}</a>
        <span class="ml-2">{{ updateAvailable === null ? '开发版无法自动比较版本' : updateAvailable ? '有可用更新' : '后端已是最新版本' }}</span>
      </p>
      <div v-if="latest && updateAvailable === true" class="glass-inset p-4 space-y-2">
        <h3 class="text-sm font-semibold text-gray-900">{{ latest.version }} 更新内容</h3>
        <ReleaseNotes v-if="latest.notes?.trim()" :notes="latest.notes" class="max-h-64 overflow-y-auto pr-1 scrollbar-thin" />
        <p v-else class="text-sm text-gray-500">该版本暂未提供更新说明，<a :href="latest.url" target="_blank" rel="noopener noreferrer" class="text-blue-600 underline underline-offset-2">在 GitHub Release 查看详情</a>。</p>
      </div>
      <p v-if="updater" class="text-sm" :class="updater.state === 'failed' ? 'text-red-600' : 'text-gray-500'">{{ updater.message }}<span v-if="updater.version">（{{ updater.version }}）</span><span v-if="updater.progress != null">...{{ updater.progress }}%</span></p>
      <p v-if="updater && !updater.available" class="text-[13px] leading-5 text-gray-500">在 Linux 宿主机的部署目录运行 sudo bash scripts/install-updater.sh，完成一次性安装后即可使用一键更新。</p>
      <p v-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>
      <fieldset :disabled="updating" class="space-y-2">
        <legend class="mb-2 text-sm font-semibold text-gray-700">从何处拉取镜像</legend>
        <label class="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
          <input v-model="imageSource" type="radio" name="update-image-source" value="ghcr" class="h-4 w-4" />
          <span>原地址（GHCR）</span>
        </label>
        <label class="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
          <input v-model="imageSource" type="radio" name="update-image-source" value="nju" class="h-4 w-4" />
          <span>南大源</span>
        </label>
        <p class="text-[13px] leading-5 text-gray-500">{{ imageSource === 'ghcr' ? '拉取失败或超过 10 分钟后自动改用南大源，南大源最多等待 40 分钟。' : '本次更新直接从南大源拉取镜像，最多等待 40 分钟。' }}</p>
      </fieldset>
      <div class="flex flex-wrap gap-2.5">
        <button type="button" class="btn-secondary btn-compact" :disabled="checking || updating" @click="checkUpdate">{{ checking ? '正在检查…' : '检查更新' }}</button>
        <button type="button" class="btn-primary btn-compact" :disabled="!updater?.available || !updateAvailable || updating" @click="requestUpdate">{{ updating ? '正在更新…' : '一键更新' }}</button>
        <button type="button" class="btn-secondary btn-compact" @click="refresh">刷新状态</button>
        <button v-if="updater?.state === 'success'" type="button" class="btn-secondary btn-compact" @click="reloadPage">刷新页面</button>
      </div>
    </div>
  </section>

  <Teleport to="body">
    <div v-if="confirming" class="modal-scrim" @click.self="closeConfirm">
      <div ref="dialogElement" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="update-confirm-title" class="modal-panel flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden outline-none">
        <div class="flex items-start justify-between gap-4 border-b border-gray-200 p-5">
          <div>
            <h2 id="update-confirm-title" class="text-lg font-semibold text-gray-900">确认更新到 {{ latest?.version }}</h2>
            <p class="mt-1 text-sm text-gray-500">从{{ sourceLabel }}拉取镜像。更新前会备份数据库，服务将短暂中断。</p>
          </div>
          <button type="button" class="btn-icon" aria-label="关闭更新确认" :disabled="submitting" @click="closeConfirm">✕</button>
        </div>
        <div class="min-h-0 flex-1 space-y-3 overflow-y-auto p-5 scrollbar-thin">
          <h3 class="text-sm font-semibold text-gray-700">{{ latest?.version }} 更新内容</h3>
          <ReleaseNotes v-if="latest?.notes?.trim()" :notes="latest.notes" />
          <p v-else class="text-sm text-gray-500">该版本暂未提供更新说明，<a :href="latest?.url" target="_blank" rel="noopener noreferrer" class="text-blue-600 underline underline-offset-2">在 GitHub Release 查看详情</a>。</p>
          <p v-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3 border-t border-gray-200 p-5">
          <a :href="latest?.url" target="_blank" rel="noopener noreferrer" class="text-sm text-blue-600 underline underline-offset-2">在 GitHub 查看 Release</a>
          <div class="flex gap-2.5">
            <button type="button" class="btn-secondary btn-compact" :disabled="submitting" @click="closeConfirm">取消</button>
            <button type="button" class="btn-primary btn-compact" :disabled="submitting" @click="confirmUpdate">{{ submitting ? '正在提交…' : '确认更新' }}</button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>
