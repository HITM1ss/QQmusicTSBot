<script setup lang="ts">
import { Loader2 } from 'lucide-vue-next'

withDefaults(defineProps<{
  size?: number
  text?: string
  fullScreen?: boolean
}>(), {
  size: 32,
  text: 'Loading...',
  fullScreen: false
})
</script>

<template>
  <div
    class="flex flex-col items-center justify-center p-4"
    :class="{ 'loading-screen fixed inset-0 z-50': fullScreen }"
  >
    <Loader2
      class="animate-spin theme-spinner mb-3"
      :size="size"
    />
    <div v-if="text" class="theme-spinner-text">
      {{ text }}
    </div>
  </div>
</template>
