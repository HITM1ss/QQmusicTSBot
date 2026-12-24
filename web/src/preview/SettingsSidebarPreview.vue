<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { LogOut, Music, Settings } from 'lucide-vue-next'
import SidebarNavigation from '../components/SidebarNavigation.vue'
import SettingsSidebar from '../components/SettingsSidebar.vue'
import { activeSettingsGroup, SETTINGS_GROUPS } from '../settingsGroups'
import { applyTheme, getInitialTheme } from '../theme'

const router = useRouter()
const settingsOpen = ref(false)
const autoPlay = ref(false)
const theme = ref(getInitialTheme())
let autoTimer: number | null = null

const activeLabel = computed(() => SETTINGS_GROUPS.find((group) => group.key === activeSettingsGroup.value)?.label || '')

function setSettingsOpen(open: boolean) {
  settingsOpen.value = open
  void router.replace(open ? '/settings' : '/search')
}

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
  <div class="min-h-screen bg-gray-50 p-4 md:p-8">
    <div class="mx-auto max-w-5xl space-y-4">
      <div class="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 class="text-xl font-bold text-gray-900">设置侧栏切换预览</h1>
          <p class="mt-1 text-sm text-gray-500">纯前端演示，不连接后端。点击左侧“设置”查看一级菜单向左淡出、设置菜单从右侧滑入的切换动画。</p>
        </div>
        <div class="flex gap-2">
          <button type="button" class="btn-secondary" @click="toggleAutoPlay">{{ autoPlay ? '停止自动播放' : '自动播放' }}</button>
          <button type="button" class="btn-secondary" @click="toggleTheme">{{ theme === 'dark' ? '浅色' : '深色' }}</button>
        </div>
      </div>

      <div class="flex h-[calc(100vh-9rem)] min-h-[600px] overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
        <div class="relative w-64 shrink-0 overflow-hidden border-r border-gray-200 bg-white/95">
          <div class="flex h-full flex-col overflow-hidden">
            <div class="flex items-center justify-between border-b border-gray-100 px-6 py-5">
              <div class="flex items-center gap-3">
                <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-tr from-blue-600 to-indigo-500 text-white shadow-md shadow-blue-200">
                  <Music :size="18" fill="currentColor" />
                </div>
                <h1 class="text-lg font-bold tracking-tight text-gray-900">QQ music TSBot</h1>
              </div>
            </div>
            <div class="relative min-h-0 flex-1 overflow-hidden">
              <div
                :inert="settingsOpen"
                :class="['settings-primary-menu flex h-full flex-col', { 'settings-primary-menu-hidden': settingsOpen }]"
              >
                <SidebarNavigation />
                <div class="theme-sidebar-footer border-t border-gray-100 bg-gray-50/50 p-4">
                  <p class="mb-2 px-3 text-xs text-gray-500">管理员 · admin</p>
                  <button type="button" class="nav-item w-full" :class="{ 'nav-item-active': settingsOpen }" @click="setSettingsOpen(true)">
                    <Settings :size="20" />
                    <span>设置</span>
                  </button>
                  <button type="button" class="nav-item w-full">
                    <LogOut :size="20" />
                    <span>退出登录</span>
                  </button>
                </div>
              </div>
              <Transition name="settings-sidebar">
                <SettingsSidebar v-if="settingsOpen" @back="setSettingsOpen(false)" />
              </Transition>
            </div>
          </div>
        </div>
        <div class="min-w-0 flex-1 p-6">
          <p class="text-sm text-gray-500">当前设置分组</p>
          <h2 class="mt-1 text-lg font-semibold text-gray-900">{{ activeLabel }}</h2>
          <p class="mt-4 text-sm text-gray-500">切换左侧设置分组后，这里会同步显示当前分组名。</p>
        </div>
      </div>
    </div>
  </div>
</template>
