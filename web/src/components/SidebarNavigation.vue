<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Clock, Heart, ListMusic, LogIn, LogOut, Search, Settings } from 'lucide-vue-next'

const props = withDefaults(defineProps<{
  showSettings?: boolean
  isAdmin?: boolean
  accountName?: string
  accountInitial?: string
  roleLabel?: string
  error?: string
}>(), {
  showSettings: false,
  isAdmin: false,
  accountName: '访客模式',
  accountInitial: '访',
  roleLabel: '访客点歌',
  error: '',
})

const emit = defineEmits<{ signOut: []; openSettings: [] }>()

const groups = computed(() => {
  const result = [
    {
      title: '发现',
      items: [
        { path: '/search', label: '搜索', icon: Search },
        { path: '/playlists', label: '歌单广场', icon: ListMusic },
      ],
    },
    {
      title: '我的音乐',
      items: [
        { path: '/queue', label: '播放队列', icon: ListMusic },
        { path: '/favorites', label: '本地收藏', icon: Heart },
        { path: '/history', label: '最近播放', icon: Clock },
      ],
    },
  ]
  if (props.showSettings) {
    result.push({
      title: '系统',
      items: [{ path: '/settings', label: '设置', icon: Settings }],
    })
  }
  return result
})

const route = useRoute()
const navigation = ref<HTMLElement>()
const selection = ref<{ top: number; height: number }>()
const musicPath = (path: string) => path.startsWith('/playlist/') ? '/playlists' : path
const isSettingsPath = (path: string) => path === '/settings' || path.startsWith('/settings/')
// 设置 opens the secondary settings menu rather than a primary page: keep the
// capsule on the last music page so 设置 is not left highlighted after returning.
const selectedPath = ref<string | null>(isSettingsPath(route.path) ? null : musicPath(route.path))
const hasSelection = computed(() => Boolean(selectedPath.value) && groups.value.some(group => group.items.some(item => item.path === selectedPath.value)))
const logoutLabel = computed(() => props.isAdmin ? '退出登录' : '退出访客')

function moveSelection() {
  if (!hasSelection.value || !selectedPath.value) return
  const item = navigation.value?.querySelector<HTMLAnchorElement>(`[data-nav-path="${selectedPath.value}"]`)
  if (!item) return
  selection.value = { top: item.offsetTop, height: item.offsetHeight }
}

function selectItem(event: MouseEvent, path: string) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  if (isSettingsPath(path)) {
    emit('openSettings')
    return
  }
  selectedPath.value = path
}

watch(() => route.path, path => {
  if (isSettingsPath(path)) return
  selectedPath.value = musicPath(path)
})
watch([selectedPath, groups], moveSelection, { flush: 'post' })
onMounted(moveSelection)
</script>

<template>
  <div class="sidebar-navigation">
    <nav class="sidebar-nav scrollbar-thin" aria-label="音乐导航">
      <div ref="navigation" class="relative">
        <div
          v-if="hasSelection && selection"
          class="sidebar-nav-selection"
          :style="{ transform: `translateY(${selection.top}px)`, height: `${selection.height}px` }"
          aria-hidden="true"
        ></div>
        <div v-for="(group, index) in groups" :key="group.title" :class="['space-y-1', index ? 'mt-8' : '']">
          <div :class="['sidebar-section-label', index ? '' : 'mt-1']">{{ group.title }}</div>
          <RouterLink
            v-for="item in group.items"
            :key="item.path"
            :to="item.path"
            :data-nav-path="item.path"
            :class="['sidebar-nav-link', { 'sidebar-nav-link-selected': selectedPath === item.path }]"
            @click="selectItem($event, item.path)"
          >
            <component :is="item.icon" :size="19" />
            <span>{{ item.label }}</span>
          </RouterLink>
        </div>
      </div>
    </nav>

    <div class="sidebar-account" :class="{ 'has-error': Boolean(error) }">
      <span class="account-avatar" aria-hidden="true">{{ accountInitial }}</span>
      <div class="account-meta">
        <p class="account-name truncate">{{ accountName }}</p>
        <p class="account-role">{{ roleLabel }}</p>
      </div>
      <div class="account-actions">
        <RouterLink
          v-if="!isAdmin"
          to="/login"
          class="account-action-btn"
          title="管理员登录"
          aria-label="管理员登录"
        >
          <LogIn :size="15" />
          <span>登录</span>
        </RouterLink>
        <button
          type="button"
          class="account-action-btn account-action-danger"
          :title="logoutLabel"
          :aria-label="logoutLabel"
          @click="emit('signOut')"
        >
          <LogOut :size="15" />
          <span>退出</span>
        </button>
      </div>
    </div>
    <p v-if="error" class="account-error" role="alert">{{ error }}</p>
  </div>
</template>
