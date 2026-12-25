<script setup lang="ts">
import { type Component } from 'vue'

defineProps<{
  icon?: Component
  title?: string
  description?: string
  actionText?: string
}>()

defineEmits<{
  (e: 'action'): void
}>()
</script>

<template>
  <div class="empty-state fade-in">
    <div v-if="icon" class="empty-orb">
      <component :is="icon" :size="30" />
    </div>

    <h3 v-if="title" class="empty-title">
      {{ title }}
    </h3>

    <p v-if="description" class="empty-description">
      {{ description }}
    </p>

    <slot />

    <button
      v-if="actionText"
      type="button"
      @click="$emit('action')"
      class="btn-primary"
    >
      {{ actionText }}
    </button>
  </div>
</template>
