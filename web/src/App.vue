<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { authState, isAdmin, logout } from './auth'
import MusicPlayer from './components/MusicPlayer.vue'
import AppBackground from './components/AppBackground.vue'
import BrandMark from './components/BrandMark.vue'
import SettingsSidebar from './components/SettingsSidebar.vue'
import SidebarNavigation from './components/SidebarNavigation.vue'
import { appConfig } from './appConfig'
import { applyTheme, getInitialTheme } from './theme'
import {
  Settings,
  Github,
  Moon,
  Sun,
  LogIn,
  LogOut,
  UserRound,
  Menu,
  X,
} from 'lucide-vue-next'

const sidebarOpen = ref(false)
const appName = computed(() => appConfig.name)
const themeMode = ref<'light' | 'dark'>(getInitialTheme())
const isDarkMode = computed(() => themeMode.value === 'dark')

const route = useRoute()
const router = useRouter()
const sessionError = ref('')
const isLyricsRoute = computed(() => route.name === 'lyrics' || route.path.startsWith('/lyrics'))
const isAuthRoute = computed(() => Boolean(route.meta.authPage))
const isSettingsRoute = computed(() => route.path === '/settings' || route.path.startsWith('/settings/'))
const lastNonSettingsPath = ref('/search')

const routeLabels: Record<string, string> = {
  '/search': '搜索音乐',
  '/playlists': '歌单广场',
  '/favorites': '本地收藏',
  '/queue': '播放队列',
  '/history': '最近播放',
}

const sectionTitle = computed(() => {
  if (route.path.startsWith('/playlist/')) return '歌单详情'
  if (isSettingsRoute.value) return '管理后台'
  return routeLabels[route.path] || '音乐控制台'
})

const accountName = computed(() => {
  if (!isAdmin.value) return '访客模式'
  return authState.username || '管理员'
})

const accountInitial = computed(() => {
  if (!isAdmin.value) return '访'
  const name = (authState.username || 'A').trim()
  return name ? name.slice(0, 1).toUpperCase() : 'A'
})

watch(() => route.fullPath, path => {
  if (!path.startsWith('/settings')) lastNonSettingsPath.value = path
  if (!isSettingsRoute.value) sidebarOpen.value = false
}, { immediate: true })
watch(isSettingsRoute, active => { sidebarOpen.value = active }, { immediate: true })

async function signOut() {
  sessionError.value = ''
  try {
    await logout()
    await router.replace('/login')
  } catch (e: any) {
    sessionError.value = String(e?.message || e)
  }
}

function toggleSidebar() {
  sidebarOpen.value = !sidebarOpen.value
}

function toggleTheme() {
  themeMode.value = isDarkMode.value ? 'light' : 'dark'
  applyTheme(themeMode.value)
}

function leaveSettings() {
  sidebarOpen.value = false
  void router.push(lastNonSettingsPath.value)
}
</script>

<template>
  <div :class="['app-shell', isLyricsRoute ? 'app-shell--lyrics' : isAuthRoute ? 'app-shell--auth' : 'app-shell--workspace']">
    <AppBackground />

    <RouterView v-if="isAuthRoute" />

    <template v-if="isLyricsRoute">
      <div class="relative z-0 h-full">
        <RouterView v-slot="{ Component, route: currentRoute }">
          <Transition name="route-shell" mode="out-in">
            <div :key="currentRoute.fullPath" class="route-shell-stage h-full min-h-0">
              <component :is="Component" />
            </div>
          </Transition>
        </RouterView>
      </div>
    </template>

    <template v-else-if="!isAuthRoute">
      <div
        v-if="sidebarOpen"
        class="mobile-backdrop lg:hidden"
        aria-hidden="true"
        @click="toggleSidebar"
      ></div>

      <aside :class="['theme-sidebar-shell', { 'is-open': sidebarOpen }]">
        <div class="theme-sidebar-panel glass-panel">
          <div class="sidebar-brand">
            <div class="flex min-w-0 items-center gap-3">
              <BrandMark :size="38" />
              <div class="min-w-0">
                <h1 class="brand-wordmark truncate">{{ appName }}</h1>
                <p class="brand-subtitle">TeamSpeak 音乐电台</p>
              </div>
            </div>
            <button
              type="button"
              class="theme-toolbar-btn lg:hidden"
              aria-label="关闭导航"
              title="关闭导航"
              @click="toggleSidebar"
            >
              <X :size="20" />
            </button>
          </div>

          <div class="relative min-h-0 flex-1 overflow-hidden">
            <div
              :inert="isSettingsRoute"
              :class="['settings-primary-menu flex h-full flex-col', { 'settings-primary-menu-hidden': isSettingsRoute }]"
            >
              <SidebarNavigation />

              <div class="theme-sidebar-footer">
                <div class="account-block">
                  <span class="account-avatar" aria-hidden="true">{{ accountInitial }}</span>
                  <div class="min-w-0">
                    <p class="account-name truncate">{{ accountName }}</p>
                    <p class="account-role">{{ isAdmin ? '管理员' : '访客点歌' }}</p>
                  </div>
                </div>
                <div class="space-y-1">
                  <RouterLink
                    v-if="isAdmin"
                    to="/settings"
                    class="nav-item"
                    active-class="nav-item-active"
                  >
                    <Settings :size="18" />
                    <span>设置</span>
                  </RouterLink>
                  <RouterLink v-else to="/login" class="nav-item">
                    <LogIn :size="18" />
                    <span>管理员登录</span>
                  </RouterLink>
                  <button type="button" class="nav-item w-full" @click="signOut">
                    <LogOut :size="18" />
                    <span>{{ isAdmin ? '退出登录' : '退出访客' }}</span>
                  </button>
                </div>
                <p v-if="sessionError" class="account-error" role="alert">{{ sessionError }}</p>
              </div>
            </div>
            <Transition name="settings-sidebar">
              <SettingsSidebar v-if="isSettingsRoute" @back="leaveSettings" />
            </Transition>
          </div>
        </div>
      </aside>

      <div class="theme-main-shell">
        <header class="theme-topbar-shell glass-panel">
          <div class="topbar-context">
            <button
              type="button"
              class="theme-toolbar-btn lg:hidden"
              aria-label="打开导航"
              title="打开导航"
              @click="toggleSidebar"
            >
              <Menu :size="20" />
            </button>
            <span class="topbar-app-name">{{ appName }}</span>
            <span class="topbar-sep" aria-hidden="true">/</span>
            <span class="topbar-page-title">{{ sectionTitle }}</span>
            <span v-if="!isAdmin" class="guest-indicator">
              <UserRound :size="15" />
              访客点歌
            </span>
          </div>

          <div class="flex items-center gap-1">
            <a
              href="https://github.com/HITM1ss/QQmusicTSBot"
              target="_blank"
              rel="noreferrer"
              class="theme-toolbar-btn"
              title="GitHub 仓库"
              aria-label="GitHub 仓库"
            >
              <Github :size="19" />
            </a>
            <button
              type="button"
              :class="['theme-toolbar-btn', isDarkMode ? 'theme-toolbar-btn-active' : '']"
              :title="isDarkMode ? '切换到浅色模式' : '切换到夜间模式'"
              :aria-label="isDarkMode ? '切换到浅色模式' : '切换到夜间模式'"
              @click="toggleTheme"
            >
              <Moon v-if="!isDarkMode" :size="19" />
              <Sun v-else :size="19" />
            </button>
            <RouterLink
              v-if="isAdmin"
              to="/settings"
              class="theme-toolbar-btn"
              title="设置"
              aria-label="设置"
            >
              <Settings :size="19" />
            </RouterLink>
          </div>
        </header>

        <main class="relative z-0 min-h-0 flex-1">
          <RouterView v-slot="{ Component, route: currentRoute }">
            <Transition name="route-shell" mode="out-in">
              <div :key="currentRoute.fullPath" class="route-shell-stage h-full min-h-0">
                <component :is="Component" />
              </div>
            </Transition>
          </RouterView>
        </main>
      </div>
    </template>

    <MusicPlayer v-if="!isLyricsRoute && !isAuthRoute" />
  </div>
</template>
