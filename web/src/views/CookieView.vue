<template>
  <div :class="embedded ? 'theme-authorization-settings' : 'h-full flex flex-col bg-gray-50'">
    <!-- Header -->
    <div v-if="!embedded" class="bg-white/80 backdrop-blur-md border-b border-gray-200 px-6 py-4 sticky top-0 z-20 shadow-sm transition-all duration-300">
      <div class="flex items-center gap-4">
        <h1 class="text-2xl font-bold text-gray-900 tracking-tight flex items-center gap-2">
          <Settings :size="28" class="text-blue-600" />
          系统设置
        </h1>
        <span class="text-sm text-gray-500 hidden md:inline-block border-l border-gray-200 pl-4 h-5 leading-5">
          管理 QQ 音乐登录状态和系统配置
        </span>
      </div>
    </div>

    <!-- Content -->
    <div :class="embedded ? '' : 'flex-1 overflow-y-auto px-4 md:px-6 py-4 md:py-6 pb-24 scrollbar-thin'">
      <div :class="embedded ? 'space-y-4' : 'max-w-4xl mx-auto space-y-6 md:space-y-8 fade-in'">
        <!-- Status Banner -->
        <div v-if="status" class="status-info animate-fade-in shadow-sm rounded-xl border-blue-100 bg-blue-50/50">
          <div class="flex-shrink-0">
            <Info :size="20" />
          </div>
          <span class="font-medium text-blue-700">{{ status }}</span>
        </div>

        <!-- QQ Music Admin Section -->
        <section class="theme-settings-panel bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden relative">
          <div v-if="!embedded" class="absolute top-0 right-0 p-6 opacity-[0.03] pointer-events-none">
            <Shield :size="200" class="text-black" />
          </div>

          <div class="p-5 md:p-8 relative z-10">
            <div class="flex items-center justify-between mb-6 md:mb-8">
              <div>
                <h2 class="text-xl font-bold text-gray-900 flex items-center gap-3">
                  QQ音乐后台授权
                  <span
                    :class="[
                      'text-xs px-2.5 py-1 rounded-full font-semibold border transition-colors',
                      qqAdminVerification?.status === 'passed'
                        ? 'bg-green-50 text-green-700 border-green-200'
                        : 'bg-gray-100 text-gray-600 border-gray-200'
                    ]"
                  >
                    {{ qqAdminVerification?.status === 'passed' ? '点播验证通过' : qqAdminStatus ? '已保存' : '未配置' }}
                  </span>
                </h2>
                <p class="text-gray-500 text-sm mt-2">用于服务器端点歌播放（Cookie 加密存储在服务器，不做返回）</p>
              </div>
            </div>

            <div class="space-y-8">
              <div class="flex flex-col md:flex-row gap-8">
                <div class="flex-1 space-y-6">
                  <div class="flex flex-wrap gap-3">
                    <button @click="startQQAdminQr" :disabled="qqAdminDeleting || qqAdminQrStarting || qqAdminVerifying || qqAdminAuthorizing" class="btn-primary shadow-blue-200">
                      <QrCode :size="18" />
                      扫码授权
                    </button>
                    <button @click="load" class="btn-secondary">
                      <RefreshCw :size="18" />
                      刷新状态
                    </button>
                    <button @click="verifyQQAdminCookie" :disabled="!qqAdminStatus || qqAdminVerifying || qqAdminAuthorizing || qqAdminDeleting" class="btn-secondary">
                      {{ qqAdminVerifying ? '正在验证点播…' : '验证周杰伦点播' }}
                    </button>
                  </div>
                  <p v-if="lastTestedAt" class="text-xs text-gray-500">上次测试：{{ lastTestedLabel }}</p>

                  <div v-if="qqAdminVerification" class="flex items-center gap-2 text-sm font-medium" :class="qqAdminVerification.status === 'passed' ? 'text-green-600' : 'text-amber-700'">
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
                  class="flex-shrink-0 flex flex-col items-center gap-4 bg-white p-6 rounded-2xl border border-gray-200 shadow-lg shadow-gray-100 animate-scale-in"
                >
                  <img :src="qqAdminQrImg" alt="qq admin qr" class="w-48 h-48 object-contain rounded-lg" />
                  <span class="text-sm text-gray-500 font-medium flex items-center gap-1.5">
                    <Smartphone :size="16" />
                    请使用手机 QQ 扫码
                  </span>
                </div>
              </div>

              <!-- Manual Cookie Input -->
              <div class="pt-8 border-t border-gray-100">
                <h3 class="text-sm font-bold text-gray-900 mb-4 flex items-center gap-2">
                  <Terminal :size="16" class="text-gray-400" />
                  手动配置
                </h3>
                <div class="flex flex-col md:flex-row gap-3">
                  <input
                    v-model="qqAdminManualCookie"
                    type="text"
                    placeholder="输入 Cookie 字符串 (uin=...; p_skey=... 等)"
                    class="input-field flex-1 font-mono text-sm"
                  />
                  <button @click="setQQAdminCookie" :disabled="qqAdminDeleting || qqAdminSaving || qqAdminAuthorizing || qqAdminVerifying" class="btn-secondary whitespace-nowrap font-medium">
                    保存配置
                  </button>
                </div>
                <p class="text-xs text-gray-400 mt-3 flex items-center gap-1.5">
                  <AlertCircle :size="12" />
                  QQ音乐获取播放链接通常需要登录态 cookie。
                </p>
                <button @click="deleteQQAdminCookie" :disabled="qqAdminDeleting || qqAdminSaving || qqAdminQrStarting || qqAdminVerifying" class="btn-secondary mt-4 text-red-600">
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
