<script setup lang="ts">
import { computed } from 'vue'
import { parseReleaseNotes } from '../releaseNotes'
import ReleaseNoteInline from './ReleaseNoteInline.vue'

const props = defineProps<{ notes: string }>()
const blocks = computed(() => parseReleaseNotes(props.notes || ''))
const headingTag = (level: number) => `h${Math.min(Math.max(level, 1), 6)}`
const headingClass = (level: number) => level <= 2 ? 'text-base font-semibold text-gray-900' : 'text-sm font-semibold text-gray-900'
</script>

<template>
  <div class="release-notes space-y-2 break-words text-sm leading-6 text-gray-700">
    <template v-for="(block, index) in blocks" :key="index">
      <component :is="headingTag(block.level)" v-if="block.kind === 'heading'" :class="headingClass(block.level)">
        <ReleaseNoteInline :tokens="block.tokens" />
      </component>
      <ul v-else-if="block.kind === 'list'" class="list-disc space-y-1 pl-5">
        <li v-for="(item, itemIndex) in block.items" :key="itemIndex"><ReleaseNoteInline :tokens="item" /></li>
      </ul>
      <pre v-else-if="block.kind === 'code'" class="overflow-x-auto rounded-md bg-gray-100 p-3 text-xs leading-5 text-gray-700"><code>{{ block.text }}</code></pre>
      <p v-else><ReleaseNoteInline :tokens="block.tokens" /></p>
    </template>
  </div>
</template>
