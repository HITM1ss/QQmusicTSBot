<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { apiGet, apiPost } from '../api'
import { isAdmin } from '../auth'
import { 
  Search, 
  Play, 
  Plus, 
  Heart, 
  Clock,
  Music,
  Loader2,
  User,
  Settings
} from 'lucide-vue-next'
import EmptyState from '../components/EmptyState.vue'
import LoadingSpinner from '../components/LoadingSpinner.vue'
import FloatingErrorToast from '../components/FloatingErrorToast.vue'
import { getFavoriteSongKey, getFavoriteSongs, isFavoriteSong, toggleFavoriteSong } from '../utils/favorites'
import { useTransientMessage } from '../composables/useTransientMessage'

const keywords = ref('')
const error = ref('')
const status = ref('')
const songs = ref<any[]>([])
const loading = ref(false)
const isSearchFocused = ref(false)
const qqMusicConfigured = ref(false)
const { message: actionError, showMessage: showActionError } = useTransientMessage()

// 搜索历史和分页
const searchHistory = ref<string[]>([])
const currentPage = ref(1)
const pageSize = ref(20)
const hasMore = ref(false)
const loadingMore = ref(false)

const favoriteSongKeys = ref<Set<string>>(new Set())

function refreshFavoriteSongIds() {
  favoriteSongKeys.value = new Set(getFavoriteSongs().map((song) => getFavoriteSongKey(song)).filter(Boolean))
}

function isLocalFav(song: any): boolean {
  const key = getFavoriteSongKey(song)
  if (!key) return false
  return favoriteSongKeys.value.has(key) || isFavoriteSong(song)
}

function toggleLocalFav(song: any) {
  toggleFavoriteSong(song)
  refreshFavoriteSongIds()
}

// Check QQ Music admin configuration status
async function checkQQMusicConfigStatus() {
  if (!isAdmin.value) return
  try {
    const status = await apiGet<any>('/admin/qqmusic/status')
    qqMusicConfigured.value = !!status?.admin_cookie_set
  } catch (e) {
    qqMusicConfigured.value = false
  }
}

// 搜索历史管理
function loadSearchHistory() {
  try {
    const history = localStorage.getItem('search-history')
    if (history) {
      searchHistory.value = JSON.parse(history)
    }
  } catch (e) {
    searchHistory.value = []
  }
}

function saveSearchHistory() {
  try {
    localStorage.setItem('search-history', JSON.stringify(searchHistory.value))
  } catch (e) {
    // 忽略存储错误
  }
}

function addToSearchHistory(keyword: string) {
  if (!keyword.trim()) return
  
  // 移除重复项
  const filtered = searchHistory.value.filter(item => item !== keyword)
  // 添加到开头
  searchHistory.value = [keyword, ...filtered].slice(0, 10) // 保留最近10条
  saveSearchHistory()
}

function clearSearchHistory() {
  searchHistory.value = []
  saveSearchHistory()
}

async function search(isLoadMore = false) {
  if (!keywords.value.trim()) return
  
  if (!isLoadMore) {
    loading.value = true
    error.value = ''
    status.value = ''
    songs.value = []
    currentPage.value = 1
    // 添加到搜索历史
    addToSearchHistory(keywords.value.trim())
  } else {
    loadingMore.value = true
    // 加载更多时先增加页码
    currentPage.value++
  }
  
  try {
    const res = await apiGet<{ songs: any[] }>(`/qqmusic/search/songs?keywords=${encodeURIComponent(keywords.value)}&limit=${pageSize.value}&page=${currentPage.value}`)
    const newSongs = res?.songs || []

    if (isLoadMore) {
      songs.value = [...songs.value, ...newSongs]
    } else {
      songs.value = newSongs
    }

    hasMore.value = newSongs.length === pageSize.value
  } catch (e: any) {
    error.value = String(e?.message ?? e)
    // 如果加载更多失败，回退页码
    if (isLoadMore) {
      currentPage.value--
    }
  } finally {
    loading.value = false
    loadingMore.value = false
  }
}

async function loadMore() {
  if (loadingMore.value || !hasMore.value) return
  await search(true)
}

function selectSuggestion(suggestion: string) {
  keywords.value = suggestion
  search()
}

async function enqueue(song: any, playNow: boolean) {
  error.value = ''
  status.value = ''
  try {
    const res = await apiPost<{ ok: boolean; id: number; source_url: string }>('/queue/qqmusic', {
      song_mid: String(song.mid || song.songmid || song.song_mid),
      title: getSongTitle(song),
      artist: getSongArtist(song),
      album: getSongAlbum(song),
      play_now: playNow,
      quality: "320",
      album_mid: String(song.album?.mid || song.albummid || ""),
      cover_url: getSongArtwork(song),
      duration_ms: getSongDurationMs(song),
    })
    status.value = `已添加到播放队列 #${res.id}${playNow ? ' (正在播放)' : ''}`
    
    // Clear status after 3 seconds
    setTimeout(() => {
      status.value = ''
    }, 3000)
  } catch (e: any) {
    const msg = String(e?.message ?? e)
    showActionError(playNow ? `点歌失败: ${msg}` : `添加到队列失败: ${msg}`)
  }
}

function formatDuration(duration: number): string {
  const minutes = Math.floor(duration / 60000)
  const seconds = Math.floor((duration % 60000) / 1000)
  return `${minutes}:${seconds.toString().padStart(2, '0')}`
}

function parseDurationToMs(value: any): number | undefined {
  if (typeof value === 'number' && Number.isFinite(value) && value > 0) {
    return value > 1000 ? value : value * 1000
  }

  const raw = String(value ?? '').trim()
  if (!raw) return undefined
  if (/^\d+$/.test(raw)) {
    const seconds = Number(raw)
    return Number.isFinite(seconds) && seconds > 0 ? seconds * 1000 : undefined
  }

  const parts = raw.split(':').map((part) => Number(part))
  if (!parts.length || parts.some((part) => !Number.isFinite(part) || part < 0)) {
    return undefined
  }

  let seconds = 0
  for (const part of parts) {
    seconds = seconds * 60 + part
  }
  return seconds > 0 ? seconds * 1000 : undefined
}

function getSongKey(song: any): string {
  return String(
    song?.track_id ||
    song?.id ||
    song?.songmid ||
    song?.mid ||
    song?.name ||
    song?.title ||
    ''
  )
}

function getSongTitle(song: any): string {
  return String(song?.name || song?.songname || song?.title || song?.songorig || '').trim()
}

function getSongArtist(song: any): string {
  const artists = song?.singer || song?.artists || song?.artist
  if (Array.isArray(artists)) {
    return artists.map((a: any) => a?.name || a).filter(Boolean).join(', ')
  }
  return String(artists || '').trim()
}

function getSongAlbum(song: any): string {
  return String(song?.album?.name || song?.album?.title || song?.albumname || song?.album || '').trim()
}

function getSongArtwork(song: any): string {
  const albumMid = String(song?.album?.pmid || song?.album?.mid || song?.albummid || '').trim()
  return albumMid ? `https://y.gtimg.cn/music/photo_new/T002R300x300M000${albumMid}.jpg` : ''
}

function getSongDurationMs(song: any): number | undefined {
  if (typeof song?.interval === 'number' && Number.isFinite(song.interval) && song.interval > 0) {
    return song.interval * 1000
  }
  return parseDurationToMs(song?.duration)
}

function formatSongDuration(song: any): string {
  const durationMs = getSongDurationMs(song)
  return durationMs ? formatDuration(durationMs) : '--:--'
}

function getSearchPlaceholder(): string {
  return '搜索QQ音乐歌曲、歌手或专辑...'
}

function handleKeyPress(event: KeyboardEvent) {
  if (event.key === 'Enter') {
    search()
  }
}

function handleFocus() {
  isSearchFocused.value = true
}

function handleBlur() {
  // 延迟隐藏建议，允许点击建议项
  setTimeout(() => {
    isSearchFocused.value = false
  }, 200)
}

onMounted(() => {
  refreshFavoriteSongIds()
  checkQQMusicConfigStatus()
  loadSearchHistory()
})
</script>

<template>
  <div class="view-shell">
    <!-- Header -->
    <section class="view-header glass-panel">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <h1 class="page-heading">
            <Search :size="24" class="page-heading-icon" />
            {{ isAdmin ? '搜索媒体' : '访客点歌' }}
          </h1>
          <p class="page-subtitle">
            {{ isAdmin ? '搜索 QQ 音乐歌曲、歌手或专辑，加入队列或立即播放。' : '搜索喜欢的歌曲，加入点歌队列。' }}
          </p>
        </div>

        <div v-if="isAdmin" class="flex items-center pt-1">
          <div v-if="qqMusicConfigured" class="inline-flex items-center gap-1.5 text-[13px] font-medium text-green-600">
            <User :size="15" />
            <span>QQ 音乐已配置</span>
          </div>
          <a
            v-else
            href="/cookie"
            class="btn-secondary btn-compact"
          >
            <Settings :size="15" />
            配置 QQ 音乐
          </a>
        </div>
      </div>

      <!-- Search bar -->
      <div class="relative mt-4 max-w-2xl">
        <div class="search-box">
          <Search :size="19" class="search-leading" />
          <input
            v-model="keywords"
            type="text"
            :placeholder="getSearchPlaceholder()"
            class="input-field search-input"
            aria-label="搜索 QQ 音乐"
            @keypress="handleKeyPress"
            @focus="handleFocus"
            @blur="handleBlur"
          />
          <button
            type="button"
            @click="() => search()"
            :disabled="loading || !keywords.trim()"
            class="search-submit"
          >
            <Loader2 v-if="loading" :size="16" class="animate-spin" />
            <span v-else>搜索</span>
          </button>
        </div>

        <!-- Search suggestions and history -->
        <transition name="search-pop">
          <div
            v-if="isSearchFocused && !keywords.trim() && searchHistory.length > 0"
            class="search-suggestions glass-panel"
          >
            <div class="suggestion-header">
              <span>搜索历史</span>
              <button
                type="button"
                class="suggestion-clear"
                title="清除历史"
                @click="clearSearchHistory"
              >
                清除
              </button>
            </div>
            <div
              v-for="historyItem in searchHistory"
              :key="historyItem"
              class="suggestion-item"
              @click="selectSuggestion(historyItem)"
            >
              <Clock :size="16" />
              <span>{{ historyItem }}</span>
            </div>
          </div>
        </transition>
      </div>
    </section>

    <!-- Content -->
    <div class="view-scroll scrollbar-thin">
      <div class="mx-auto w-full max-w-6xl">
        <!-- Status messages -->
        <div v-if="error" class="status-error mb-5" role="alert">
          <div class="flex-shrink-0 font-semibold">搜索失败</div>
          <div class="min-w-0 break-words text-sm opacity-90">{{ error }}</div>
        </div>

        <div v-if="status" class="status-success mb-5" role="status">
          <div class="font-medium">{{ status }}</div>
        </div>

        <!-- Loading state -->
        <div v-if="loading" class="flex h-64 items-center justify-center">
          <LoadingSpinner :size="38" text="正在搜索..." />
        </div>

        <!-- Empty state -->
        <EmptyState
          v-else-if="!songs.length && !error && keywords && !loading"
          :icon="Music"
          title="未找到相关内容"
          description="尝试使用不同的关键词重新搜索"
          action-text="清除搜索条件"
          @action="keywords = ''"
        />

        <!-- Initial state -->
        <div v-else-if="!songs.length && !keywords" class="search-intro glass-panel">
          <div class="glass-orb search-intro-orb">
            <Search :size="28" />
          </div>
          <h2>{{ isAdmin ? '搜索喜欢的音乐' : '点一首想听的歌' }}</h2>
          <p>{{ isAdmin ? '搜索 QQ 音乐歌曲、歌手或专辑，可以直接播放或加入队列。' : '搜索喜欢的歌曲，点击加号加入点歌队列。' }}</p>
        </div>

        <!-- Search results -->
        <div v-else class="fade-in space-y-4">
          <div class="flex items-end justify-between gap-3 px-1">
            <h2 class="section-heading">搜索结果</h2>
            <span class="result-count">共 {{ songs.length }} 首</span>
          </div>

          <div class="glass-panel glass-table-card">
            <table class="glass-table">
              <thead class="hidden md:table-header-group">
                <tr>
                  <th class="w-14 text-center">#</th>
                  <th>标题</th>
                  <th class="hidden md:table-cell">歌手</th>
                  <th class="hidden lg:table-cell">专辑</th>
                  <th class="w-20 text-right">时长</th>
                  <th class="w-24"></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(song, index) in songs"
                  :key="getSongKey(song)"
                  class="song-row"
                >
                  <td class="index-cell w-12 md:w-14">{{ index + 1 }}</td>
                  <td>
                    <div class="flex items-center gap-3">
                      <div class="song-thumb group/cover">
                        <img
                          v-if="getSongArtwork(song)"
                          :src="getSongArtwork(song)"
                          :alt="getSongTitle(song)"
                        />
                        <div v-else class="song-thumb-fallback">
                          <Music :size="17" />
                        </div>
                        <div
                          v-if="isAdmin"
                          class="cover-play-overlay cursor-pointer"
                          @click="enqueue(song, true)"
                        >
                          <Play :size="16" fill="currentColor" />
                        </div>
                      </div>

                      <div class="min-w-0">
                        <div class="song-title line-clamp-1" :title="getSongTitle(song)">{{ getSongTitle(song) }}</div>
                        <div class="song-meta line-clamp-1 md:hidden">{{ getSongArtist(song) }}</div>
                      </div>
                    </div>
                  </td>
                  <td class="hidden md:table-cell">
                    <div class="song-meta line-clamp-1 max-w-[150px]" :title="getSongArtist(song)">
                      {{ getSongArtist(song) }}
                    </div>
                  </td>
                  <td class="hidden lg:table-cell">
                    <div class="song-meta line-clamp-1 max-w-[150px]" :title="getSongAlbum(song)">{{ getSongAlbum(song) }}</div>
                  </td>
                  <td class="duration-cell">{{ formatSongDuration(song) }}</td>
                  <td>
                    <div class="row-actions">
                      <button
                        type="button"
                        @click="enqueue(song, false)"
                        class="row-action-btn is-accent"
                        title="添加到队列"
                        aria-label="添加到队列"
                      >
                        <Plus :size="18" />
                      </button>
                      <button
                        type="button"
                        @click.stop="toggleLocalFav(song)"
                        :class="['row-action-btn', isLocalFav(song) ? 'is-liked' : 'is-warm']"
                        :title="isLocalFav(song) ? '取消本地收藏' : '本地收藏'"
                        :aria-label="isLocalFav(song) ? '取消本地收藏' : '本地收藏'"
                      >
                        <Heart :size="18" :fill="isLocalFav(song) ? 'currentColor' : 'none'" />
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Load more button -->
          <div v-if="songs.length > 0 && hasMore" class="mt-6 flex justify-center">
            <button
              type="button"
              @click="loadMore"
              :disabled="loadingMore"
              class="btn-secondary"
            >
              <Loader2 v-if="loadingMore" :size="16" class="animate-spin" />
              <span>{{ loadingMore ? '加载中...' : '加载更多' }}</span>
            </button>
          </div>

          <!-- Results info -->
          <div v-if="songs.length > 0" class="mt-2 text-center text-sm text-gray-500">
            已显示 {{ songs.length }} 首结果
            <span v-if="!hasMore">（已全部加载）</span>
          </div>
        </div>
      </div>
    </div>
  </div>
  <FloatingErrorToast :message="actionError" />
</template>
