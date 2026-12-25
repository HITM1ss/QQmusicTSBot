<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { apiGet, apiPost } from '../api'
import { isAdmin } from '../auth'
import { 
  Clock, 
  Play, 
  Plus, 
  RefreshCw, 
  AlertCircle,
  Music,
  Calendar,
  Heart,
} from 'lucide-vue-next'
import FloatingErrorToast from '../components/FloatingErrorToast.vue'
import { useTransientMessage } from '../composables/useTransientMessage'
import { getFavoriteSongKey, getFavoriteSongs, isFavoriteSong, toggleFavoriteSong } from '../utils/favorites'

const error = ref('')
const history = ref<any[]>([])
const loading = ref(false)
const { message: actionError, showMessage: showActionError } = useTransientMessage()
const favoriteSongKeys = ref<Set<string>>(new Set())

function refreshFavoriteSongIds() {
  favoriteSongKeys.value = new Set(getFavoriteSongs().map((song) => getFavoriteSongKey(song)).filter(Boolean))
}

async function load() {
  loading.value = true
  error.value = ''
  
  try {
    history.value = (await apiGet<any[]>('/history')).filter(isSupportedTrack)
  } catch (e: any) {
    error.value = String(e?.message ?? e)
  } finally {
    loading.value = false
    refreshFavoriteSongIds()
  }
}

async function playTrack(track: any) {
  try {
    await apiPost(`/history/${track.id}/replay?play_now=true`)
  } catch (e: any) {
    const msg = String(e?.message ?? e)
    showActionError(`点歌失败: ${msg}`)
  }
}

async function addToQueue(track: any) {
  try {
    await apiPost(`/history/${track.id}/replay?play_now=false`)
  } catch (e: any) {
    const msg = String(e?.message ?? e)
    showActionError(`添加到队列失败: ${msg}`)
  }
}

function formatDateTime(dateString: string): string {
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

function getRelativeTime(dateString: string): string {
  const date = new Date(dateString)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
  const diffDays = Math.floor(diffHours / 24)
  
  if (diffHours < 1) return '刚刚'
  if (diffHours < 24) return `${diffHours}小时前`
  if (diffDays < 7) return `${diffDays}天前`
  return formatDateTime(dateString)
}

function isSupportedTrack(track: any): boolean {
  return track?.source === 'qqmusic'
}

function getTrackArtwork(track: any): string {
  const raw = String(track?.artwork || '').trim()
  return raw || ''
}

function isLocalFav(track: any): boolean {
  const key = getFavoriteSongKey(track)
  if (!key) return false
  return favoriteSongKeys.value.has(key) || isFavoriteSong(track)
}

function toggleLocalFav(track: any) {
  toggleFavoriteSong(track)
  refreshFavoriteSongIds()
}

onMounted(() => {
  refreshFavoriteSongIds()
  load()
})
</script>

<template>
  <div class="view-shell">
    <!-- Header -->
    <section class="view-header glass-panel flex flex-wrap items-center justify-between gap-3">
      <div class="min-w-0">
        <h1 class="page-heading">
          <Clock :size="24" class="page-heading-icon" />
          最近播放
        </h1>
        <p class="page-subtitle">记录您最近收听的 200 首歌曲。</p>
      </div>
      <button
        type="button"
        @click="load"
        :disabled="loading"
        class="btn-secondary btn-compact"
      >
        <RefreshCw :size="16" :class="{ 'animate-spin': loading }" />
        <span>刷新</span>
      </button>
    </section>

    <!-- Content -->
    <div class="view-scroll scrollbar-thin">
      <!-- Loading state -->
      <div v-if="loading && !history.length" class="flex h-64 items-center justify-center">
        <div class="flex flex-col items-center gap-3">
          <div class="theme-spinner h-8 w-8 animate-spin rounded-full border-2 border-current border-t-transparent"></div>
          <div class="theme-spinner-text">加载记录中...</div>
        </div>
      </div>

      <!-- Error state -->
      <div v-else-if="error" class="status-error mx-auto my-10 max-w-lg" role="alert">
        <AlertCircle :size="19" class="flex-shrink-0" />
        <div>
          <div class="font-semibold">加载失败</div>
          <div class="min-w-0 break-words text-sm opacity-90">{{ error }}</div>
        </div>
      </div>

      <!-- Empty state -->
      <div v-else-if="!history.length" class="empty-state">
        <div class="empty-orb">
          <Clock :size="30" />
        </div>
        <div class="empty-title">暂无播放记录</div>
        <div class="empty-description">开始播放音乐后，这里会显示您的播放历史</div>
      </div>

      <!-- History content -->
      <div v-else class="mx-auto max-w-6xl fade-in">
        <div class="glass-panel glass-table-card">
          <table class="glass-table">
            <thead class="hidden md:table-header-group">
              <tr>
                <th class="w-14 text-center">#</th>
                <th>标题</th>
                <th class="hidden md:table-cell">歌手</th>
                <th class="hidden lg:table-cell">专辑</th>
                <th class="w-32 text-right">播放时间</th>
                <th class="w-24"></th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(track, index) in history"
                :key="track.id"
                class="song-row"
              >
                <td class="index-cell hidden w-12 sm:table-cell md:w-14">{{ index + 1 }}</td>
                <td>
                  <div class="flex items-center gap-3">
                    <!-- Thumbnail -->
                    <div class="song-thumb group/cover">
                      <img
                        v-if="getTrackArtwork(track)"
                        :src="getTrackArtwork(track)"
                        :alt="track.title"
                      />
                      <div v-else class="song-thumb-fallback">
                        <Music :size="17" />
                      </div>
                      <div
                        v-if="isAdmin"
                        class="cover-play-overlay cursor-pointer"
                        @click="playTrack(track)"
                      >
                        <Play :size="16" fill="currentColor" />
                      </div>
                    </div>

                    <div class="min-w-0">
                      <div class="song-title line-clamp-1" :title="track.title">{{ track.title }}</div>
                      <div class="song-meta line-clamp-1 md:hidden">{{ track.artist }}</div>
                    </div>
                  </div>
                </td>
                <td class="hidden md:table-cell">
                  <div class="song-meta line-clamp-1 max-w-[150px]">{{ track.artist }}</div>
                </td>
                <td class="hidden lg:table-cell">
                  <div class="song-meta line-clamp-1 max-w-[150px]">{{ track.album }}</div>
                </td>
                <td class="text-right">
                  <div class="flex flex-col items-end">
                    <span class="time-code text-[13px] font-medium text-gray-600">{{ getRelativeTime(track.played_at) }}</span>
                    <span class="time-code mt-0.5 hidden text-gray-400 sm:block">{{ formatDateTime(track.played_at).split(' ')[1] }}</span>
                  </div>
                </td>
                <td>
                  <div class="row-actions">
                    <button
                      type="button"
                      @click="addToQueue(track)"
                      class="row-action-btn is-accent"
                      title="添加到队列"
                      aria-label="添加到队列"
                    >
                      <Plus :size="18" />
                    </button>
                    <button
                      v-if="isAdmin"
                      type="button"
                      @click="playTrack(track)"
                      class="row-action-btn is-accent"
                      title="立即播放"
                      aria-label="立即播放"
                    >
                      <Play :size="18" />
                    </button>
                    <button
                      type="button"
                      @click="toggleLocalFav(track)"
                      :class="['row-action-btn', isLocalFav(track) ? 'is-liked' : 'is-warm']"
                      :title="isLocalFav(track) ? '取消本地收藏' : '本地收藏'"
                      :aria-label="isLocalFav(track) ? '取消本地收藏' : '本地收藏'"
                    >
                      <Heart :size="18" :fill="isLocalFav(track) ? 'currentColor' : 'none'" />
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
  <FloatingErrorToast :message="actionError" />
</template>
