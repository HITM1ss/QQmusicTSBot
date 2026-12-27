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
  Github,
  HelpCircle,
  Moon,
  Sparkles,
  Sun,
  UserRound,
  Menu,
  X,
} from 'lucide-vue-next'

const sidebarOpen = ref(false)
const showHelp = ref(false)
const helpItems = [
  {
    title: '液态玻璃材质',
    desc: '半透明填充叠加多层内阴影折射描边与 45° 边缘高光，模拟光线穿过玻璃时的弯折。',
  },
  {
    title: '流体光场背景',
    desc: 'WebGL 流体着色器加浅色网格底纹为玻璃提供可折射的层次，无 WebGL 时自动回退为渐变。',
  },
  {
    title: '胶囊导航',
    desc: '左侧导航改用悬浮胶囊滑块，选中项随路由即时滑动；设置页会在同一侧栏内滑入二级菜单。',
  },
  {
    title: '拟态按压细节',
    desc: '按钮、开关、滑块与播放键吸收拟态的凹凸光影，按下时回弹下沉，手感更接近实体按键。',
  },
  {
    title: '深浅双主题',
    desc: '深海夜色（默认）与浅色海盐玻璃一键切换并记住选择，歌词页保持深色沉浸舞台。',
  },
  {
    title: '可调参数',
    desc: '管理员可在「设置 → 样式」实时预览并保存模糊、饱和度、不透明度、背景流速与自定义 CSS。',
  },
]
const appName = computed(() => appConfig.name)
const themeMode = ref<'light' | 'dark'>(getInitialTheme())
const isDarkMode = computed(() => themeMode.value === 'dark')

const route = useRoute()
const router = useRouter()
const sessionError = ref('')
const isLyricsRoute = computed(() => route.name === 'lyrics' || route.path.startsWith('/lyrics'))
const isAuthRoute = computed(() => Boolean(route.meta.authPage))
const isSettingsRoute = computed(() => route.path === '/settings' || route.path.startsWith('/settings/'))
const settingsMenuOpen = ref(false)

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

watch(() => route.fullPath, () => {
  if (!isSettingsRoute.value) sidebarOpen.value = false
}, { immediate: true })
watch(isSettingsRoute, active => {
  settingsMenuOpen.value = active
  sidebarOpen.value = active
}, { immediate: true })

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

function openSettingsMenu() {
  if (isSettingsRoute.value) settingsMenuOpen.value = true
}

function closeSettingsMenu() {
  settingsMenuOpen.value = false
  // 返回一级菜单后直接进入一级菜单的第一个选项（搜索）。
  void router.replace('/search')
}
</script>

<template>
  <div :class="['app-shell', isLyricsRoute ? 'app-shell--lyrics' : isAuthRoute ? 'app-shell--auth' : 'app-shell--workspace']">
    <AppBackground :enabled="appConfig.style.backgroundEnabled" :speed="appConfig.style.backgroundSpeed" />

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
              :inert="settingsMenuOpen"
              :class="['settings-primary-menu flex h-full flex-col', { 'settings-primary-menu-hidden': settingsMenuOpen }]"
            >
              <SidebarNavigation
                :show-settings="isAdmin"
                :is-admin="isAdmin"
                :account-name="accountName"
                :account-initial="accountInitial"
                :role-label="isAdmin ? '管理员' : '访客点歌'"
                :error="sessionError"
                @sign-out="signOut"
                @open-settings="openSettingsMenu"
              />
            </div>
            <Transition name="settings-sidebar">
              <SettingsSidebar v-if="settingsMenuOpen" @back="closeSettingsMenu" />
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

          <div class="topbar-actions">
            <button
              type="button"
              class="theme-toolbar-btn topbar-help-btn"
              title="液态玻璃主题说明"
              aria-label="液态玻璃主题说明"
              @click="showHelp = true"
            >
              <HelpCircle :size="19" />
            </button>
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

    <Teleport to="body">
      <div
        v-if="showHelp"
        class="modal-scrim glass-help-scrim"
        role="dialog"
        aria-modal="true"
        aria-labelledby="glass-help-title"
        @click.self="showHelp = false"
      >
        <section class="modal-panel glass-help-panel">
          <header class="glass-help-head">
            <div class="glass-orb glass-help-orb">
              <Sparkles :size="20" />
            </div>
            <div class="min-w-0 flex-1">
              <h2 id="glass-help-title" class="glass-help-title">液态玻璃主题 · 设计说明</h2>
              <p class="glass-help-sub">参考 yzrt 的纯 CSS 液态玻璃，用折射、双层描边与高光重塑控制台</p>
            </div>
            <button type="button" class="glass-icon-btn" aria-label="关闭主题说明" title="关闭" @click="showHelp = false">
              <X :size="18" />
            </button>
          </header>
          <div class="glass-help-grid">
            <article v-for="item in helpItems" :key="item.title" class="glass-help-card">
              <h3>{{ item.title }}</h3>
              <p>{{ item.desc }}</p>
            </article>
          </div>
          <footer class="glass-help-foot">
            <span class="glass-help-hint">可在「设置 → 样式」调整模糊、饱和度、不透明度与自定义 CSS。</span>
            <button type="button" class="btn-primary btn-compact" @click="showHelp = false">开始体验</button>
          </footer>
        </section>
      </div>
    </Teleport>
  </div>
</template>
