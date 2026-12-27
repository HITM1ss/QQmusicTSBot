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
  <div class="sidebar-navigation theme-settings-sidebar">
    <nav class="sidebar-nav scrollbar-thin" aria-label="设置导航">
      <div ref="navigation" class="relative">
        <div
          v-if="selection"
          class="sidebar-nav-selection"
          :style="{ transform: `translateY(${selection.top}px)`, height: `${selection.height}px` }"
          aria-hidden="true"
        ></div>
        <div class="space-y-1">
          <div class="sidebar-section-label mt-1">系统配置</div>
          <button
            v-for="group in SETTINGS_GROUPS"
            :key="group.key"
            type="button"
            :data-settings-group="group.key"
            :class="['sidebar-nav-link', { 'sidebar-nav-link-selected': activeSettingsGroup === group.key }]"
            @click="activeSettingsGroup = group.key"
          >
            <component :is="group.icon" :size="19" />
            <span>{{ group.label }}</span>
          </button>
        </div>
      </div>
    </nav>

    <button type="button" class="sidebar-account settings-sidebar-back" title="返回音乐控制台" @click="emit('back')">
      <span class="account-avatar" aria-hidden="true">
        <ArrowLeft :size="17" />
      </span>
      <span class="account-meta">
        <span class="account-name">返回</span>
        <span class="account-role">音乐控制台</span>
      </span>
    </button>
  </div>
</template>
