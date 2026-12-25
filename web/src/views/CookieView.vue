<template>
  <div :class="embedded ? 'theme-authorization-settings' : 'view-shell'">
    <!-- Header -->
    <section v-if="!embedded" class="view-header glass-panel">
      <h1 class="page-heading">
        <Settings :size="24" class="page-heading-icon" />
        系统设置
      </h1>
      <p class="page-subtitle">管理 QQ 音乐登录状态和系统配置。</p>
    </section>

    <!-- Content -->
    <div :class="embedded ? '' : 'view-scroll scrollbar-thin'">
      <div :class="embedded ? 'space-y-4' : 'mx-auto max-w-4xl space-y-4 fade-in'">
        <!-- Status Banner -->
        <div v-if="status" class="status-info animate-fade-in" role="status">
          <Info :size="19" class="flex-shrink-0" />
          <span class="font-medium">{{ status }}</span>
        </div>

        <!-- QQ Music Admin Section -->
        <section class="theme-settings-panel">
          <div v-if="!embedded" class="pointer-events-none absolute right-0 top-0 p-6 opacity-[0.05]" aria-hidden="true">
            <Shield :size="200" class="text-black" />
          </div>

          <div class="relative z-10 p-5 md:p-7">
            <div class="mb-6 flex flex-wrap items-center justify-between gap-3 md:mb-7">
              <div class="min-w-0">
                <h2 class="settings-section-heading flex flex-wrap items-center gap-2.5">
                  QQ 音乐后台授权
                  <span
                    :class="['settings-status-badge', { 'is-passed': qqAdminVerification?.status === 'passed' }]"
                  >
                    {{ qqAdminVerification?.status === 'passed' ? '点播验证通过' : qqAdminStatus ? '已保存' : '未配置' }}
                  </span>
                </h2>
                <p class="mt-1.5 text-[13px] leading-5 text-gray-500">用于服务器端点歌播放，Cookie 加密存储在服务器，不做返回。</p>
              </div>
            </div>

            <div class="space-y-7">
              <div class="flex flex-col gap-6 md:flex-row md:items-start md:gap-8">
                <div class="min-w-0 flex-1 space-y-5">
                  <div class="flex flex-wrap gap-2">
                    <button
                      type="button"
                      @click="startQQAdminQr"
                      :disabled="qqAdminDeleting || qqAdminQrStarting || qqAdminVerifying || qqAdminAuthorizing"
                      class="btn-primary btn-compact"
                    >
                      <QrCode :size="17" />
                      扫码授权
                    </button>
                    <button type="button" @click="load" class="btn-secondary btn-compact">
                      <RefreshCw :size="16" />
                      刷新状态
                    </button>
                    <button
                      type="button"
                      @click="verifyQQAdminCookie"
                      :disabled="!qqAdminStatus || qqAdminVerifying || qqAdminAuthorizing || qqAdminDeleting"
                      class="btn-secondary btn-compact"
                    >
                      {{ qqAdminVerifying ? '正在验证点播…' : '验证周杰伦点播' }}
                    </button>
                  </div>
                  <p v-if="lastTestedAt" class="text-[13px] text-gray-500">上次测试：{{ lastTestedLabel }}</p>

                  <div
                    v-if="qqAdminVerification"
                    class="flex items-center gap-2 text-sm font-medium"
                    :class="qqAdminVerification.status === 'passed' ? 'text-green-600' : 'text-amber-700'"
                    role="status"
                  >
                    <CheckCircle2 v-if="qqAdminVerification?.status === 'passed'" :size="16" class="flex-shrink-0" />
                    <AlertCircle v-else :size="16" class="flex-shrink-0" />
                    {{ qqAdminVerification.message }}
                  </div>
                  <div v-else-if="qqAdminStatus && !lastTestedAt" class="flex items-center gap-2 text-sm font-medium text-amber-700">
                    <AlertCircle :size="16" class="flex-shrink-0" />
                    尚未验证周杰伦歌曲点播
                  </div>
                </div>

                <div
                  v-if="qqAdminQrImg"
                  class="qr-card animate-scale-in flex flex-shrink-0 flex-col items-center gap-3 self-center p-4 md:self-start"
                >
                  <img :src="qqAdminQrImg" alt="QQ 音乐登录二维码" class="h-44 w-44 rounded-xl object-contain" />
                  <span class="flex items-center gap-1.5 text-[13px] font-medium text-slate-600">
                    <Smartphone :size="15" />
                    请使用手机 QQ 扫码
                  </span>
                </div>
              </div>

              <!-- Manual Cookie Input -->
              <div class="border-t border-gray-100 pt-7">
                <h3 class="mb-3.5 flex items-center gap-2 text-sm font-semibold text-gray-900">
                  <Terminal :size="16" class="text-gray-400" />
                  手动配置
                </h3>
                <div class="flex flex-col gap-2.5 md:flex-row">
                  <input
                    v-model="qqAdminManualCookie"
                    type="text"
                    placeholder="输入 Cookie 字符串 (uin=...; p_skey=... 等)"
                    aria-label="QQ 音乐 Cookie"
                    class="input-field flex-1 font-mono text-sm"
                  />
                  <button
                    type="button"
                    @click="setQQAdminCookie"
                    :disabled="qqAdminDeleting || qqAdminSaving || qqAdminAuthorizing || qqAdminVerifying"
                    class="btn-secondary btn-compact whitespace-nowrap"
                  >
                    保存配置
                  </button>
                </div>
                <p class="mt-3 flex items-center gap-1.5 text-[13px] leading-5 text-gray-400">
                  <AlertCircle :size="13" />
                  QQ 音乐获取播放链接通常需要登录态 Cookie。
                </p>
                <button
                  type="button"
                  @click="deleteQQAdminCookie"
                  :disabled="qqAdminDeleting || qqAdminSaving || qqAdminQrStarting || qqAdminVerifying"
                  class="btn-secondary btn-danger btn-compact mt-4"
                >
                  {{ qqAdminDeleting ? '正在删除…' : '删除已保存的登录' }}
                </button>
              </div>
            </div>
          </div>
        </section>

      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { apiDelete, apiGet, apiPost } from '../api'
import { 
  Settings, 
  Info, 
  QrCode, 
  RefreshCw, 
  CheckCircle2, 
  Smartphone, 
  Shield, 
  Terminal, 
  AlertCircle 
} from 'lucide-vue-next'

withDefaults(defineProps<{ embedded?: boolean }>(), {
  embedded: false,
})

const qqAdminStatus = ref<boolean>(false)
const qqAdminQrKey = ref('')
const qqAdminQrImg = ref('')
const qqAdminPtqrtoken = ref('')
const qqAdminPtLoginSig = ref('')
const qqAdminAuthUrl = ref('')

const qqAdminManualCookie = ref('')
const qqAdminDeleting = ref(false)
const qqAdminSaving = ref(false)
const qqAdminQrStarting = ref(false)
const qqAdminAuthorizing = ref(false)
const qqAdminVerifying = ref(false)
interface PlaybackVerification { status: 'unverified' | 'passed' | 'failed' | 'error'; message: string; song?: string; checked_at?: number }
const qqAdminVerification = ref<PlaybackVerification | null>(null)
const lastTestedAt = ref<number | null>(null)
const now = ref(Date.now())

const status = ref('')

let qqAdminTimer: number | null = null
let relativeTimeTimer: number | null = null
const qqAdminChecks = new Set<Promise<void>>()

function getAdminHeaders(): Record<string, string> {
  return {}
}

function formatElapsed(checkedAt: number, current: number): string {
  const seconds = Math.max(0, Math.floor(current / 1000) - checkedAt)
  if (seconds < 60) return '刚刚'
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes} 分钟前`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} 小时前`
  const days = Math.floor(hours / 24)
  if (days < 30) return `${days} 天前`
  const months = Math.floor(days / 30)
  if (months < 12) return `${months} 个月前`
  return `${Math.floor(months / 12)} 年前`
}

const lastTestedLabel = computed(() => lastTestedAt.value ? formatElapsed(lastTestedAt.value, now.value) : '')

async function load() {
  status.value = ''
  try {
    const qst = await apiGet<{ admin_cookie_set: boolean; last_tested_at?: number | null }>('/admin/qqmusic/status', getAdminHeaders())
    qqAdminStatus.value = !!qst?.admin_cookie_set
    lastTestedAt.value = typeof qst?.last_tested_at === 'number' ? qst.last_tested_at : null
    if (!qqAdminStatus.value) qqAdminVerification.value = null
  } catch {
    qqAdminStatus.value = false
    qqAdminVerification.value = null
    lastTestedAt.value = null
  }

}

async function startQQAdminQr() {
  status.value = ''
  qqAdminQrStarting.value = true
  try {
    stopQQAdminPoll()
    qqAdminQrImg.value = ''
    qqAdminAuthUrl.value = ''

    const keyRes = await apiGet<any>('/qqmusic/login/qr/key')
    const imgBase64 = String(keyRes?.qr_image_base64 || '')
    qqAdminQrImg.value = imgBase64 ? `data:image/png;base64,${imgBase64}` : String(keyRes?.qr_url || '')
    qqAdminQrKey.value = String(keyRes?.qr_key || '')
    qqAdminPtqrtoken.value = String(keyRes?.ptqrtoken || '')
    qqAdminPtLoginSig.value = String(keyRes?.pt_login_sig || '')

    if (!qqAdminQrKey.value || !qqAdminPtqrtoken.value) throw new Error('failed to get qqmusic qr key')

    status.value = '请使用手机 QQ 扫描二维码'
    qqAdminTimer = window.setInterval(() => {
      if (qqAdminChecks.size) return
      const check = checkQQAdminQr()
      qqAdminChecks.add(check)
      void check.finally(() => qqAdminChecks.delete(check))
    }, 1500)
  } catch (e: any) {
    status.value = String(e?.message ?? e)
  } finally {
    qqAdminQrStarting.value = false
  }
}

async function checkQQAdminQr() {
  try {
    if (!qqAdminQrKey.value || !qqAdminPtqrtoken.value) return
    const r = await apiPost<any>('/qqmusic/login/qr/check', {
      qr_key: qqAdminQrKey.value,
      ptqrtoken: qqAdminPtqrtoken.value,
      pt_login_sig: qqAdminPtLoginSig.value,
    })
    const st = String(r?.status || '')

    if (st === 'waiting') {
      status.value = '请使用手机 QQ 扫描二维码'
      return
    }
    if (st === 'scanning') {
      status.value = '已扫码，请在手机上确认登录'
      return
    }
    if (st === 'expired') {
      status.value = '二维码已过期，请重新获取'
      stopQQAdminPoll()
      return
    }
    if (st === 'success') {
      stopQQAdminPoll()
      qqAdminAuthorizing.value = true
      const authUrl = String(r?.auth_url || '')
      if (!authUrl) throw new Error('authorized but auth_url is empty')

      qqAdminAuthUrl.value = authUrl
      status.value = '正在获取音乐凭据并验证周杰伦歌曲点播…'
      const result = await apiPost<{ admin_cookie_set: boolean; verification: PlaybackVerification }>('/admin/qqmusic/qr/confirm', { auth_url: authUrl }, getAdminHeaders())
      qqAdminStatus.value = result.admin_cookie_set
      qqAdminVerification.value = result.verification
      lastTestedAt.value = result.verification.checked_at ?? Math.floor(Date.now() / 1000)
      status.value = result.verification.message
      qqAdminQrImg.value = ''
      return
    }

    status.value = st === 'error' ? String(r?.message || '检查二维码状态失败') : `qqmusic qr unknown: status=${st}`
  } catch (e: any) {
    status.value = String(e?.message ?? e)
  } finally {
    qqAdminAuthorizing.value = false
  }
}

async function verifyQQAdminCookie() {
  qqAdminVerifying.value = true
  status.value = '正在验证周杰伦歌曲的标准播放地址…'
  try {
    const result = await apiPost<{ verification: PlaybackVerification }>('/admin/qqmusic/verify', {}, getAdminHeaders())
    qqAdminVerification.value = result.verification
    lastTestedAt.value = result.verification.checked_at ?? Math.floor(Date.now() / 1000)
    status.value = result.verification.message
  } catch (e: any) {
    status.value = String(e?.message ?? e)
  } finally {
    qqAdminVerifying.value = false
  }
}

async function setQQAdminCookie() {
  status.value = ''
  qqAdminSaving.value = true
  try {
    const cookie = qqAdminManualCookie.value
    if (!cookie.trim()) throw new Error('cookie is empty')
    await apiPost<any>('/admin/qqmusic/cookie', { cookie }, getAdminHeaders())
    qqAdminManualCookie.value = ''
    qqAdminVerification.value = null
    status.value = 'qqmusic admin cookie saved server-side'
    await load()
  } catch (e: any) {
    status.value = String(e?.message ?? e)
  } finally {
    qqAdminSaving.value = false
  }
}

async function deleteQQAdminCookie() {
  if (!window.confirm('确定要删除保存的 QQ 音乐登录信息吗？删除后需要重新授权。')) return
  qqAdminDeleting.value = true
  stopQQAdminPoll()
  qqAdminQrImg.value = ''
  try {
    await Promise.all(qqAdminChecks)
    await apiDelete('/admin/qqmusic/cookie', getAdminHeaders())
    qqAdminManualCookie.value = ''
    qqAdminStatus.value = false
    qqAdminVerification.value = null
    lastTestedAt.value = null
    status.value = '已删除保存的 QQ 音乐登录信息'
  } catch (e: any) {
    status.value = String(e?.message ?? e)
  } finally {
    qqAdminDeleting.value = false
  }
}

function stopQQAdminPoll() {
  if (qqAdminTimer !== null) {
    clearInterval(qqAdminTimer)
    qqAdminTimer = null
  }
}

onMounted(() => {
  void load()
  relativeTimeTimer = window.setInterval(() => { now.value = Date.now() }, 30000)
})
onUnmounted(() => {
  stopQQAdminPoll()
  if (relativeTimeTimer !== null) {
    window.clearInterval(relativeTimeTimer)
    relativeTimeTimer = null
  }
})
</script>
