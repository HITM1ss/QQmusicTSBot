<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SidebarNavigation from '../components/SidebarNavigation.vue'
import SettingsSidebar from '../components/SettingsSidebar.vue'
import AppBackground from '../components/AppBackground.vue'
import BrandMark from '../components/BrandMark.vue'
import { activeSettingsGroup, SETTINGS_GROUPS } from '../settingsGroups'
import { appConfig } from '../appConfig'
import { applyTheme, getInitialTheme } from '../theme'

const router = useRouter()
const route = useRoute()
const settingsOpen = ref(false)
const autoPlay = ref(false)
const theme = ref(getInitialTheme())
let autoTimer: number | null = null

const activeLabel = computed(() => SETTINGS_GROUPS.find((group) => group.key === activeSettingsGroup.value)?.label || '')

function setSettingsOpen(open: boolean) {
  settingsOpen.value = open
  if (open) void router.replace('/settings')
}

function openSettingsMenu() {
  if (route.path === '/settings' || route.path.startsWith('/settings/')) settingsOpen.value = true
}

function closeSettingsMenu() {
  settingsOpen.value = false
  if (route.path !== '/search') void router.replace('/search')
}

// Real navigation to /settings (including the primary menu link) opens the settings layer.
watch(() => route.path, path => {
  if (path === '/settings' || path.startsWith('/settings/')) settingsOpen.value = true
}, { immediate: true })

function toggleAutoPlay() {
  autoPlay.value = !autoPlay.value
  if (autoTimer !== null) {
    window.clearInterval(autoTimer)
    autoTimer = null
  }
  if (autoPlay.value) {
    autoTimer = window.setInterval(() => setSettingsOpen(!settingsOpen.value), 1600)
  }
}

function toggleTheme() {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
  applyTheme(theme.value)
}

onUnmounted(() => {
  if (autoTimer !== null) window.clearInterval(autoTimer)
})
</script>

<template>
  <div class="app-shell app-shell--auth min-h-screen p-4 md:p-8">
    <AppBackground :enabled="appConfig.style.backgroundEnabled" :speed="appConfig.style.backgroundSpeed" />
    <div class="relative z-0 mx-auto max-w-5xl space-y-4">
      <div class="flex flex-wrap items-end justify-between gap-3">
        <div class="min-w-0">
          <h1 class="page-heading">设置侧栏切换预览</h1>
          <p class="page-subtitle">纯前端演示，不连接后端。点击左侧“设置”查看一级菜单向左淡出、设置菜单从右侧滑入的切换动画；点击二级菜单底部的“返回”会切回一级菜单并进入第一个选项“搜索”，“设置”不会保持高亮。</p>
        </div>
        <div class="flex gap-2">
          <button type="button" class="btn-secondary btn-compact" @click="toggleAutoPlay">{{ autoPlay ? '停止自动播放' : '自动播放' }}</button>
          <button type="button" class="btn-secondary btn-compact" @click="toggleTheme">{{ theme === 'dark' ? '浅色' : '深色' }}</button>
        </div>
      </div>

      <div class="glass-panel flex h-[calc(100vh-9rem)] min-h-[600px] overflow-hidden rounded-[26px]">
        <div class="preview-sidebar relative w-64 shrink-0 overflow-hidden">
          <div class="flex h-full flex-col overflow-hidden">
            <div class="sidebar-brand">
              <div class="flex min-w-0 items-center gap-3">
                <BrandMark :size="38" />
                <div class="min-w-0">
                  <h1 class="brand-wordmark truncate">QQ music TSBot</h1>
                  <p class="brand-subtitle">TeamSpeak 音乐电台</p>
                </div>
              </div>
            </div>
            <div class="relative min-h-0 flex-1 overflow-hidden">
              <div
                :inert="settingsOpen"
                :class="['settings-primary-menu flex h-full flex-col', { 'settings-primary-menu-hidden': settingsOpen }]"
              >
                <SidebarNavigation
                  show-settings
                  is-admin
                  account-name="admin"
                  account-initial="A"
                  role-label="管理员"
                  @sign-out="setSettingsOpen(false)"
                  @open-settings="openSettingsMenu"
                />
              </div>
              <Transition name="settings-sidebar">
                <SettingsSidebar v-if="settingsOpen" @back="closeSettingsMenu" />
              </Transition>
            </div>
          </div>
        </div>
        <div class="min-w-0 flex-1 p-6 md:p-8">
          <p class="text-sm text-gray-500">当前设置分组</p>
          <h2 class="page-heading mt-1">{{ activeLabel }}</h2>
          <p class="mt-4 max-w-md text-sm leading-6 text-gray-500">切换左侧设置分组后，这里会同步显示当前分组名。顶部按钮可切换深浅主题并自动演示切换动画。</p>
        </div>
      </div>
    </div>
  </div>
</template>
