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
  <nav class="theme-settings-sidebar" aria-label="设置导航">
    <div class="flex-1 overflow-y-auto scrollbar-thin px-3 py-5">
      <div class="sidebar-section-label">系统配置</div>
      <div ref="navigation" class="relative space-y-1">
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
          <component :is="group.icon" :size="19" />
          <span>{{ group.label }}</span>
        </button>
      </div>
    </div>
    <div class="theme-sidebar-footer settings-sidebar-footer">
      <button type="button" class="nav-item w-full" title="返回音乐控制台" @click="emit('back')">
        <ArrowLeft :size="18" />
        <span>返回</span>
      </button>
    </div>
  </nav>
</template>
