<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { LockKeyhole, LogIn, UserRound } from 'lucide-vue-next'
import { login, loginAsGuest } from '../auth'
import { appConfig } from '../appConfig'
import BrandMark from '../components/BrandMark.vue'

const route = useRoute()
const router = useRouter()
const username = ref('admin')
const password = ref('')
const error = ref('')
const submitting = ref(false)
const guestSubmitting = ref(false)

async function enterAsGuest() {
  error.value = ''
  guestSubmitting.value = true
  try {
    await loginAsGuest()
    await router.replace('/playlists')
  } catch (e: any) {
    error.value = String(e?.message || e)
  } finally {
    guestSubmitting.value = false
  }
}

async function submit() {
  error.value = ''
  submitting.value = true
  try {
    const status = await login(username.value, password.value)
    if (status.must_change_password) {
      await router.replace('/change-password')
    } else {
      await router.replace(String(route.query.redirect || '/settings'))
    }
  } catch (e: any) {
    error.value = String(e?.message || e)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="theme-auth-shell">
    <section class="theme-auth-panel glass-panel">
      <div class="auth-brand">
        <BrandMark :size="48" />
        <div class="min-w-0">
          <h1 class="auth-wordmark">{{ appConfig.name }}</h1>
          <p class="auth-subtitle">TeamSpeak 音乐控制台</p>
        </div>
      </div>

      <div class="auth-copy">
        <h2 class="auth-heading">管理员登录</h2>
        <p class="auth-lead">管理 QQ 音乐授权、播放队列与服务配置。</p>
      </div>

      <form class="space-y-4" @submit.prevent="submit">
        <label class="block">
          <span class="auth-label">用户名</span>
          <input v-model="username" autocomplete="username" class="input-field w-full" required />
        </label>
        <label class="block">
          <span class="auth-label">密码</span>
          <div class="relative">
            <LockKeyhole :size="17" class="auth-field-icon" />
            <input v-model="password" type="password" autocomplete="current-password" class="input-field w-full pl-10" required autofocus />
          </div>
        </label>
        <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
        <button type="submit" class="btn-primary w-full justify-center" :disabled="submitting || guestSubmitting">
          <LogIn :size="18" />
          {{ submitting ? '正在登录' : '登录' }}
        </button>
      </form>

      <div class="auth-guest">
        <button type="button" class="btn-secondary w-full justify-center" :disabled="submitting || guestSubmitting" @click="enterAsGuest">
          <UserRound :size="18" />
          {{ guestSubmitting ? '正在进入' : '访客登录' }}
        </button>
        <p class="auth-hint">无需账号，可搜索歌曲、浏览歌单并加入点歌队列。后台设置仅对管理员开放。</p>
      </div>

      <p class="auth-footnote">
        首次启动密码记录在后端启动日志和受保护的初始密码文件中。
      </p>
    </section>
  </main>
</template>
