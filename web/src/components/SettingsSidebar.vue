<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { ArrowLeft } from 'lucide-vue-next'
import { activeSettingsGroup, SETTINGS_GROUPS } from '../settingsGroups'

const emit = defineEmits<{ back: [] }>()
const navigation = ref<HTMLElement>()
const selection = ref<{ top: number; height: number }>()

function moveSelection() {
  const item = navigation.value?.querySelector<HTMLElement>(`[data-settings-group="${activeSettingsGroup.value}"]`)
  if (!item) return
  selection.value = { top: item.offsetTop, height: item.offsetHeight }
}

watch(activeSettingsGroup, moveSelection, { flush: 'post' })
onMounted(moveSelection)
</script>

<template>
  <nav class="theme-settings-sidebar absolute inset-0 z-20 flex flex-col bg-white backdrop-blur-sm" aria-label="设置导航">
    <div class="flex-1 overflow-y-auto scrollbar-thin px-4 py-6">
      <button type="button" class="sidebar-nav-link w-full" aria-label="返回" title="返回" @click="emit('back')">
        <ArrowLeft :size="20" />
      </button>
      <div class="mt-8">
        <div class="relative px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">系统配置</div>
        <div ref="navigation" class="relative space-y-1.5">
          <div
            v-if="selection"
            class="sidebar-nav-selection"
            :style="{ transform: `translateY(${selection.top}px)`, height: `${selection.height}px` }"
            aria-hidden="true"
          ></div>
          <button
            v-for="group in SETTINGS_GROUPS"
            :key="group.key"
            type="button"
            :data-settings-group="group.key"
            :class="['sidebar-nav-link w-full', { 'sidebar-nav-link-selected': activeSettingsGroup === group.key }]"
            @click="activeSettingsGroup = group.key"
          >
            <component :is="group.icon" :size="20" />
            <span>{{ group.label }}</span>
          </button>
        </div>
      </div>
    </div>
  </nav>
</template>
