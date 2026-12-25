<template>
  <div class="view-shell">
    <!-- Header -->
    <section class="view-header glass-panel">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <h1 class="page-heading">
            <ListMusic :size="24" class="page-heading-icon" />
            播放队列
          </h1>
          <p class="page-subtitle">{{ isAdmin ? '拖动排序、置顶或移除歌曲，管理即将播放的内容。' : '查看即将播放的歌曲。' }}</p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <button
            type="button"
            @click="loadTracks"
            class="btn-secondary btn-compact"
            :disabled="loading"
          >
            <RefreshCw :size="15" :class="{ 'animate-spin': loading }" />
            <span>刷新</span>
          </button>
          <button
            v-if="isAdmin"
            type="button"
            @click="clearAllTracks"
            class="btn-secondary btn-danger btn-compact"
            :disabled="loading || !tracks.length"
          >
            <Trash2 :size="15" />
            <span class="hidden sm:inline">全部删除</span>
          </button>
          <RouterLink to="/search" class="btn-primary btn-compact">
            <Plus :size="15" />
            <span>添加歌曲</span>
          </RouterLink>
        </div>
      </div>

      <!-- Search bar -->
      <div class="relative mt-4 max-w-xl">
        <Search :size="18" class="search-leading" />
        <input
          v-model="searchQuery"
          type="text"
          placeholder="在队列中搜索..."
          aria-label="在队列中搜索"
          class="input-field w-full pl-10"
        />
      </div>
    </section>

    <!-- Content -->
    <div class="view-body">
      <div class="queue-stage glass-panel">
        <!-- Loading state -->
        <div v-if="loading && !tracks.length" class="flex flex-1 items-center justify-center">
          <LoadingSpinner text="加载队列中..." />
        </div>

        <!-- Error state -->
        <div v-else-if="error" class="p-5">
          <div class="status-error" role="alert">
            <AlertCircle :size="19" class="flex-shrink-0" />
            <div>
              <div class="font-semibold">加载失败</div>
              <div class="mt-0.5 text-sm opacity-90">{{ error }}</div>
            </div>
          </div>
        </div>

        <!-- Empty state -->
        <EmptyState
          v-else-if="!tracks.length"
          class="flex-1"
          :icon="Music"
          title="播放列表为空"
          description="添加一些歌曲开始播放吧"
        />

        <!-- Playlist content -->
        <div v-else class="flex min-h-0 flex-1 flex-col">
          <!-- Controls bar -->
          <div class="queue-controls">
            <div class="flex items-center gap-3">
              <button
                v-if="isAdmin"
                type="button"
                @click="selectAll"
                class="filter-pill"
              >
                {{ selectedTracks.size === filteredTracks.length ? '取消全选' : '全选' }}
              </button>
              <span>共 {{ filteredTracks.length }} 首歌曲</span>
            </div>

            <div v-if="isAdmin && selectedTracks.size > 0" class="fade-in flex items-center gap-2">
              <span class="font-medium text-gray-700">已选择 {{ selectedTracks.size }} 首</span>
              <button
                type="button"
                @click.stop="deleteSelected"
                class="btn-secondary btn-danger btn-compact"
              >
                <Trash2 :size="14" />
                删除
              </button>
            </div>
          </div>

          <!-- Track list -->
          <div class="queue-list scrollbar-thin">
            <VueDraggable
              v-model="tracks"
              :disabled="!isAdmin"
              @start="onDragStart"
              @end="onDragEnd"
              class="space-y-1"
              handle=".drag-handle"
            >
              <div
                v-for="(track, index) in filteredTracks"
                :key="track.id"
                :class="[
                  'queue-row group',
                  currentPlayingId === track.id ? 'queue-row--playing' : '',
                  selectedTracks.has(track.id) ? 'queue-row--selected' : '',
                ]"
                @click="isAdmin && toggleTrackSelection(track.id)"
              >
                <!-- Drag handle -->
                <div
                  v-if="isAdmin"
                  class="queue-drag-handle drag-handle"
                  title="拖动排序"
                >
                  <GripVertical :size="16" />
                </div>

                <!-- Checkbox -->
                <div v-if="isAdmin" class="flex flex-shrink-0 items-center" @click.stop>
                  <input
                    type="checkbox"
                    :checked="selectedTracks.has(track.id)"
                    class="queue-checkbox"
                    :aria-label="`选择 ${track.title}`"
                    @change="toggleTrackSelection(track.id)"
                  />
                </div>

                <!-- Album art -->
                <div class="queue-cover group/cover">
                  <img
                    v-if="track.artwork"
                    :src="track.artwork"
                    :alt="track.title"
                    loading="lazy"
                  />
                  <div v-else class="queue-cover-fallback">
                    <Music :size="16" />
                  </div>

                  <div
                    v-if="isAdmin"
                    class="cover-play-overlay cursor-pointer"
                    @click.stop="playTrack(track)"
                  >
                    <Play v-if="currentPlayingId !== track.id" :size="15" fill="currentColor" />
                    <div v-else class="flex h-3 items-end gap-0.5">
                      <div class="queue-eq-bar animate-music-bar-1"></div>
                      <div class="queue-eq-bar animate-music-bar-2"></div>
                      <div class="queue-eq-bar animate-music-bar-3"></div>
                    </div>
                  </div>
                </div>

                <!-- Track info -->
                <div class="min-w-0 flex-1">
                  <div class="queue-title">{{ track.title }}</div>
                  <div class="queue-meta">
                    <span class="truncate">{{ track.artist }}</span>
                    <span v-if="track.album" class="playlist-meta-dot hidden sm:inline-block"></span>
                    <span v-if="track.album" class="hidden truncate opacity-80 sm:inline">{{ track.album }}</span>
                  </div>
                </div>

                <!-- Duration -->
                <div class="duration-cell hidden w-12 md:block">
                  {{ formatDuration(track.duration) }}
                </div>

                <!-- Actions -->
                <div class="queue-actions">
                  <button
                    v-if="isAdmin"
                    type="button"
                    @click.stop="prioritizeTrack(track)"
                    :disabled="pinningTrackId !== null"
                    class="row-action-btn is-accent"
                    title="置顶为下一首播放"
                    aria-label="置顶为下一首播放"
                  >
                    <ArrowUpToLine :size="16" />
                  </button>

                  <button
                    type="button"
                    @click.stop="toggleLike(track)"
                    :class="['row-action-btn', track.isLiked ? 'is-liked' : 'is-warm']"
                    :title="track.isLiked ? '取消本地收藏' : '本地收藏'"
                    :aria-label="track.isLiked ? '取消本地收藏' : '本地收藏'"
                  >
                    <Heart :size="16" :fill="track.isLiked ? 'currentColor' : 'none'" />
                  </button>

                  <button
                    v-if="isAdmin"
                    type="button"
                    @click.stop="removeTrack(track.id)"
                    class="row-action-btn is-danger"
                    title="从队列移除"
                    aria-label="从队列移除"
                  >
                    <Trash2 :size="16" />
                  </button>
                </div>
              </div>
            </VueDraggable>
          </div>
        </div>
      </div>
    </div>
  </div>
  <FloatingErrorToast :message="actionError" />
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { VueDraggable } from 'vue-draggable-plus'
import { 
  Play, 
  Pause, 
  Heart, 
  Music,
  Plus,
  Search,
  RefreshCw,
  AlertCircle,
  ArrowUpToLine,
  GripVertical,
  Trash2,
  ListMusic
} from 'lucide-vue-next'
import { apiGet, apiPost, apiDelete } from '../api'
import { isAdmin } from '../auth'
import LoadingSpinner from './LoadingSpinner.vue'
import EmptyState from './EmptyState.vue'
import FloatingErrorToast from './FloatingErrorToast.vue'
import { isFavoriteSong, toggleFavoriteSong } from '../utils/favorites'
import { useTransientMessage } from '../composables/useTransientMessage'

interface Track {
  id: number
  track_id?: string
  source?: 'qqmusic'
  song_mid?: string
  title: string
  artist: string
  album?: string
  duration?: number
  artwork?: string
  isLiked?: boolean
}

const tracks = ref<Track[]>([])
const loading = ref(false)
const error = ref('')
const { message: actionError, showMessage: showActionError } = useTransientMessage()
const searchQuery = ref('')
const selectedTracks = ref<Set<number>>(new Set())
const currentPlayingId = ref<number | null>(null)
const isDragging = ref(false)
const pinningTrackId = ref<number | null>(null)
let refreshTimer: number | null = null

// Filter tracks based on search
const filteredTracks = computed(() => {
  if (!searchQuery.value) return tracks.value
  
  const query = searchQuery.value.toLowerCase()
  return tracks.value.filter(track => 
    track.title.toLowerCase().includes(query) ||
    track.artist.toLowerCase().includes(query) ||
    track.album?.toLowerCase().includes(query)
  )
})

// Load playlist tracks
async function loadTracks() {
  loading.value = true
  error.value = ''
  
  try {
    const next = (await apiGet<Track[]>('/queue')).filter(isSupportedTrack)
    applyQueueUpdate(markQueueFavorites(next))
  } catch (e: any) {
    error.value = String(e?.message ?? e)
  } finally {
    loading.value = false
  }
}

function markQueueFavorites(list: Track[]): Track[] {
  return list.map((t) => ({
    ...t,
    isLiked: isFavoriteSong(t.id),
  }))
}

function isSupportedTrack(track: Track): boolean {
  return track.source === 'qqmusic'
}

function applyQueueUpdate(next: Track[]) {
  const cur = tracks.value
  if (cur.length === next.length) {
    let same = true
    for (let i = 0; i < cur.length; i++) {
      if (cur[i]?.id !== next[i]?.id) {
        same = false
        break
      }
    }
    if (same) {
      for (let i = 0; i < cur.length; i++) {
        Object.assign(cur[i], next[i])
      }
      return
    }
  }
  tracks.value = next
}

async function refreshTracksSilently() {
  try {
    const next = (await apiGet<Track[]>('/queue')).filter(isSupportedTrack)
    applyQueueUpdate(markQueueFavorites(next))
  } catch {
    // ignore
  }
}

// Play specific track
async function playTrack(track: Track) {
  try {
    await apiPost(`/queue/${track.id}/play`, {})
    currentPlayingId.value = track.id
  } catch (e: any) {
    showActionError(`播放失败: ${String(e?.message ?? e)}`)
  }
}

// Move a song to the next playable position without stopping the current song.
async function prioritizeTrack(track: Track) {
  if (pinningTrackId.value !== null) return

  pinningTrackId.value = track.id
  try {
    await apiPost(`/queue/${track.id}/prioritize`, {})
    await loadTracks()
  } catch (e: any) {
    showActionError(`置顶失败: ${String(e?.message ?? e)}`)
  } finally {
    pinningTrackId.value = null
  }
}

// Remove track from queue
async function removeTrack(trackId: number) {
  try {
    await apiDelete(`/queue/${trackId}`)
    tracks.value = tracks.value.filter(t => t.id !== trackId)
    if (selectedTracks.value.has(trackId)) {
        selectedTracks.value.delete(trackId)
    }
  } catch (e: any) {
    showActionError(`移除失败: ${String(e?.message ?? e)}`)
  }
}

async function deleteSelected() {
  const ids = Array.from(selectedTracks.value)
  if (!ids.length) return
  try {
    tracks.value = tracks.value.filter(t => !selectedTracks.value.has(t.id))
    selectedTracks.value.clear()
    
    await Promise.all(ids.map(id => apiDelete(`/queue/${id}`)))
  } catch (e: any) {
    showActionError(`批量删除失败: ${String(e?.message ?? e)}`)
    void loadTracks()
  }
}

async function clearAllTracks() {
  const total = tracks.value.length
  if (!total) return

  const confirmed = confirm(`确定要删除播放队列中的全部 ${total} 首歌曲吗？

当前播放中的歌曲也会停止。`)
  if (!confirmed) {
    return
  }

  const previousTracks = [...tracks.value]
  const previousSelected = new Set(selectedTracks.value)
  const previousCurrentPlayingId = currentPlayingId.value

  try {
    tracks.value = []
    selectedTracks.value.clear()
    currentPlayingId.value = null
    await apiDelete('/queue')
  } catch (e: any) {
    tracks.value = previousTracks
    selectedTracks.value = previousSelected
    currentPlayingId.value = previousCurrentPlayingId
    showActionError(`清空队列失败: ${String(e?.message ?? e)}`)
  }
}

// Toggle track like status
async function toggleLike(track: Track) {
  const liked = toggleFavoriteSong({
    source: track.source,
    track_id: track.track_id,
    song_mid: track.song_mid,
    name: track.title,
    artist: track.artist,
    album: track.album,
    artwork_url: track.artwork,
    duration_ms: track.duration ? Number(track.duration) * 1000 : undefined,
  })
  track.isLiked = liked
}

// Handle drag end - reorder tracks
function onDragStart() {
  isDragging.value = true
}

function onDragEnd() {
  isDragging.value = false
  // Update track order on server
  updateTrackOrder()
}

async function updateTrackOrder() {
  try {
    const trackIds = tracks.value.map(t => t.id)
    await apiPost('/queue/reorder', { track_ids: trackIds })
  } catch (e: any) {
    showActionError(`保存顺序失败: ${String(e?.message ?? e)}`)
  }
}

// Select/deselect tracks
function toggleTrackSelection(trackId: number) {
  if (selectedTracks.value.has(trackId)) {
    selectedTracks.value.delete(trackId)
  } else {
    selectedTracks.value.add(trackId)
  }
}

// Select all tracks
function selectAll() {
  if (selectedTracks.value.size === filteredTracks.value.length) {
    selectedTracks.value.clear()
  } else {
    filteredTracks.value.forEach(track => selectedTracks.value.add(track.id))
  }
}

// Format duration
function formatDuration(seconds?: number): string {
  if (!seconds) return '--:--'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

onMounted(() => {
    void loadTracks()
    refreshTimer = window.setInterval(() => {
        if (isDragging.value) return
        void refreshTracksSilently()
    }, 5000)
})

onUnmounted(() => {
  if (refreshTimer !== null) {
    window.clearInterval(refreshTimer)
    refreshTimer = null
  }
})
</script>

<style scoped>
@keyframes music-bar {
  0%, 100% { height: 20%; }
  50% { height: 80%; }
}

.animate-music-bar-1 {
  animation: music-bar 0.8s ease-in-out infinite;
}
.animate-music-bar-2 {
  animation: music-bar 0.8s ease-in-out infinite 0.2s;
}
.animate-music-bar-3 {
  animation: music-bar 0.8s ease-in-out infinite 0.4s;
}

.animate-fade-in {
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-5px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
