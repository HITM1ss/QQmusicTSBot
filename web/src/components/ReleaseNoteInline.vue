<script setup lang="ts">
import type { InlineToken } from '../releaseNotes'

defineProps<{ tokens: InlineToken[] }>()
</script>

<template>
  <template v-for="(token, index) in tokens" :key="index">
    <strong v-if="token.kind === 'strong'" class="font-semibold text-gray-900">{{ token.text }}</strong>
    <code v-else-if="token.kind === 'code'" class="rounded bg-gray-100 px-1 py-0.5 font-mono text-xs text-gray-800">{{ token.text }}</code>
    <a v-else-if="token.kind === 'link'" :href="token.href" target="_blank" rel="noopener noreferrer" class="text-blue-600 underline">{{ token.text }}</a>
    <template v-else>{{ token.text }}</template>
  </template>
</template>
