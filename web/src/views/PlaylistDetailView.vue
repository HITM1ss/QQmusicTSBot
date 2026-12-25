<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { apiGet, apiPost } from '../api'
import { isAdmin } from '../auth'
import { 
  ArrowLeft, 
  Play, 
  Plus, 
  Clock, 
  User, 
  Music,
  Loader2,
  Calendar,
  Heart
} from 'lucide-vue-next'
import LoadingSpinner from '../components/LoadingSpinner.vue'
import EmptyState from '../components/EmptyState.vue'
import FloatingErrorToast from '../components/FloatingErrorToast.vue'
import { getFavoriteSongKey, getFavoritePlaylists, getFavoriteSongs, toggleFavoritePlaylist, toggleFavoriteSong } from '../utils/favorites'
import { useTransientMessage } from '../composables/useTransientMessage'

const route = useRoute()
const router = useRouter()
const playlistId = route.params.id as string

const loading = ref(true)
const error = ref('')
const status = ref('')
const playlist = ref<any>(null)
const tracks = ref<any[]>([])
const { message: actionError, showMessage: showActionError } = useTransientMessage()

const isFavPlaylist = ref(false)
const favSongKeys = ref<Set<string>>(new Set())

function refreshFavSongs() {
  favSongKeys.value = new Set(getFavoriteSongs().map((song) => getFavoriteSongKey(song)).filter(Boolean))
}

function isFavSong(track: any): boolean {
  const key = getFavoriteSongKey(track)
  return Boolean(key && favSongKeys.value.has(key))
}

function toggleSong(track: any) {
  toggleFavoriteSong(track)
  refreshFavSongs()
}

function refreshFavPlaylist() {
  isFavPlaylist.value = getFavoritePlaylists().some((p) => Number(p.id) === Number(playlistId))
}

function togglePlaylist() {
  if (!playlist.value) return
  toggleFavoritePlaylist({
    id: playlist.value.id,
    source: 'qqmusic',
    name: playlist.value.name,
    coverImgUrl: playlist.value.coverImgUrl,
    playCount: playlist.value.playCount,
    creator: playlist.value.creator,
  })
  refreshFavPlaylist()
}

async function loadPlaylistDetail() {
  loading.value = true
  error.value = ''
  
  try {
    const res = await apiGet<any>(`/qqmusic/playlist/${playlistId}`)
    const detail = res?.cdlist?.[0]
    if (detail) {
      playlist.value = {
        id: Number(detail.disstid || playlistId),
        name: String(detail.dissname || detail.name || playlistId),
        coverImgUrl: normalizeCoverUrl(detail.logo || detail.cover || ''),
        playCount: Number(detail.listennum || detail.play_count || 0),
        creator: { nickname: String(detail.nickname || detail.creator?.nick || '') },
        description: String(detail.desc || detail.introduction || ''),
        createTime: Number(detail.create_time || detail.createtime || 0),
      }
      tracks.value = Array.isArray(detail.songlist) ? detail.songlist : []
      refreshFavSongs()
      refreshFavPlaylist()
    } else {
      error.value = '未找到歌单信息'
    }
  } catch (e: any) {
    error.value = String(e?.message ?? e)
  } finally {
    loading.value = false
  }
}

async function playAll() {
  if (!tracks.value.length) return

  error.value = ''
  status.value = ''

  const confirmed = confirm(
    `确定要将歌单《${playlist.value?.name || '未知歌单'}》的全部 ${tracks.value.length} 首歌曲添加到播放队列吗？${isAdmin.value ? '\n\n第一首会立即开始播放，其余歌曲将依次加入队列。' : ''}`,
  )
  
  if (!confirmed) {
    return
  }

  let addedCount = 0
  const failed: string[] = []
  for (const [index, track] of tracks.value.entries()) {
    const title = getTrackTitle(track)
    status.value = `正在添加 ${index + 1}/${tracks.value.length}：${title}`
    try {
      await enqueueQQMusicTrack(track, isAdmin.value && index === 0)
      addedCount++
    } catch {
      failed.push(title)
    }
  }

  if (failed.length > 0) {
    error.value = `有 ${failed.length} 首歌曲添加失败：${failed.slice(0, 3).join('、')}${failed.length > 3 ? ' 等' : ''}`
  }

  status.value = failed.length > 0
    ? `已添加 ${addedCount} 首歌曲到播放队列，${failed.length} 首失败`
    : `已添加 ${addedCount} 首歌曲到播放队列`
  setTimeout(() => status.value = '', 5000)
}

async function enqueue(track: any, playNow: boolean = false) {
  try {
    await enqueueQQMusicTrack(track, playNow)
    
    if (!status.value) { // Don't overwrite bulk status
      status.value = `已添加 "${getTrackTitle(track)}" 到队列${playNow ? ' (正在播放)' : ''}`
      setTimeout(() => status.value = '', 3000)
    }
  } catch (e: any) {
    console.error('Failed to enqueue:', e)
    const msg = String(e?.message ?? e)
    showActionError(playNow ? `点歌失败: ${msg}` : `添加到队列失败: ${msg}`)
  }
}

async function enqueueQQMusicTrack(track: any, playNow: boolean): Promise<void> {
  const songMid = getTrackSongMid(track)
  if (!songMid) throw new Error('未找到 QQ 音乐歌曲 MID')
  await apiPost('/queue/qqmusic', {
    song_mid: songMid,
    title: getTrackTitle(track),
    artist: getTrackArtist(track),
    album: getTrackAlbum(track),
    album_mid: getTrackAlbumMid(track),
    cover_url: getTrackArtwork(track),
    duration_ms: getTrackDurationMs(track),
    quality: '320',
    play_now: playNow,
  })
}

function getTrackSongMid(track: any): string {
  return String(track?.mid || track?.songmid || track?.song_mid || '').trim()
}

function getTrackTitle(track: any): string {
  return String(
    track?.name ||
    track?.songname ||
    track?.title ||
    track?.songorig ||
    getTrackSongMid(track) ||
    '未知歌曲',
  ).trim()
}

function getTrackArtist(track: any): string {
  const artists = track?.singer || track?.artists || track?.artist
  if (Array.isArray(artists)) {
    return artists.map((artist: any) => artist?.name || artist).filter(Boolean).join(', ')
  }
  return String(artists || '').trim()
}

function getTrackAlbum(track: any): string {
  return String(track?.album?.name || track?.album?.title || track?.albumname || track?.album || '').trim()
}

function getTrackAlbumMid(track: any): string {
  return String(track?.album?.mid || track?.albummid || track?.album_mid || '').trim()
}

function getTrackArtwork(track: any): string {
  const albumMid = getTrackAlbumMid(track)
  return albumMid ? `https://y.gtimg.cn/music/photo_new/T002R300x300M000${albumMid}.jpg` : ''
}

function getTrackDurationMs(track: any): number | undefined {
  const interval = Number(track?.interval)
  if (Number.isFinite(interval) && interval > 0) return interval * 1000
  const duration = Number(track?.duration_ms ?? track?.duration)
  return Number.isFinite(duration) && duration > 0 ? (duration > 1000 ? duration : duration * 1000) : undefined
}

function normalizeCoverUrl(value: any): string {
  const raw = String(value || '').trim()
  if (raw.startsWith('//')) return `https:${raw}`
  return raw
}

function formatDuration(durationMs?: number): string {
  const ms = Number(durationMs)
  if (!Number.isFinite(ms) || ms <= 0) return '--:--'
  const minutes = Math.floor(ms / 60000)
  const seconds = Math.floor((ms % 60000) / 1000)
  return `${minutes}:${seconds.toString().padStart(2, '0')}`
}

function formatDate(timestamp: number): string {
  if (!timestamp) return ''
  return new Date(timestamp).toLocaleDateString()
}

function formatCount(count: number): string {
  if (count > 100000000) return `${(count / 100000000).toFixed(1)}亿`
  if (count > 10000) return `${(count / 10000).toFixed(1)}万`
  return String(count)
}

onMounted(() => {
  loadPlaylistDetail()
})
</script>

<template>
  <div class="view-shell overflow-hidden">
    <!-- Hero Background (Blurred) -->
    <div v-if="playlist" class="playlist-hero-backdrop" aria-hidden="true">
      <div
        class="playlist-hero-image"
        :style="{ backgroundImage: `url(${playlist.coverImgUrl})` }"
      ></div>
    </div>

    <!-- Header / Nav -->
    <div class="playlist-detail-header">
      <button
        type="button"
        @click="router.back()"
        class="glass-icon-btn"
        title="返回"
        aria-label="返回"
      >
        <ArrowLeft :size="20" />
      </button>

      <button
        v-if="playlist"
        type="button"
        class="glass-icon-btn"
        :class="{ 'is-liked': isFavPlaylist }"
        :title="isFavPlaylist ? '取消本地收藏' : '本地收藏歌单'"
        :aria-label="isFavPlaylist ? '取消本地收藏' : '本地收藏歌单'"
        @click="togglePlaylist"
      >
        <Heart :size="20" :fill="isFavPlaylist ? 'currentColor' : 'none'" />
      </button>
    </div>

    <div class="view-scroll scrollbar-thin">
      <div v-if="loading" class="flex h-64 items-center justify-center">
        <LoadingSpinner text="加载歌单详情..." />
      </div>

      <div v-else-if="error" class="flex h-64 items-center justify-center">
        <div class="glass-panel max-w-md rounded-3xl p-6 text-center">
          <div class="font-semibold text-red-600">加载失败</div>
          <div class="mt-1 text-sm text-red-600">{{ error }}</div>
          <button type="button" @click="loadPlaylistDetail" class="btn-secondary btn-compact mt-4">重试</button>
        </div>
      </div>

      <div v-else-if="playlist" class="mx-auto max-w-6xl">
        <!-- Playlist Info Header -->
        <div class="flex flex-col items-center gap-6 pb-8 pt-2 md:mb-10 md:flex-row md:items-end md:gap-8">
          <!-- Cover -->
          <div class="playlist-detail-cover glass-panel group">
            <div class="relative h-full w-full overflow-hidden rounded-[20px]">
              <img
                :src="playlist.coverImgUrl + '?param=400y400'"
                :alt="playlist.name"
              />
              <div class="absolute inset-0 bg-black/0 transition-colors duration-300 group-hover:bg-black/10"></div>
              <div class="play-count-badge">
                <Play :size="10" fill="currentColor" />
                {{ formatCount(playlist.playCount) }}
              </div>
            </div>
          </div>

          <!-- Info -->
          <div class="flex min-w-0 flex-1 flex-col items-center text-center md:items-start md:text-left">
            <h2 class="playlist-detail-title">{{ playlist.name }}</h2>

            <div class="playlist-detail-meta">
              <img
                v-if="playlist.creator?.avatarUrl"
                :src="playlist.creator.avatarUrl + '?param=50y50'"
                class="h-7 w-7 rounded-full border border-white/20 object-cover"
                alt=""
              />
              <span class="font-semibold text-gray-800">{{ playlist.creator?.nickname }}</span>
              <span class="playlist-meta-dot"></span>
              <span>{{ formatDate(playlist.createTime) }} 创建</span>
              <span class="playlist-meta-dot"></span>
              <span>{{ tracks.length }} 首歌曲</span>
            </div>

            <p v-if="playlist.description" class="playlist-detail-desc">
              {{ playlist.description }}
            </p>

            <div class="mt-5 flex w-full flex-col items-stretch gap-2.5 sm:w-auto sm:flex-row sm:items-center">
              <button
                type="button"
                @click="playAll"
                class="btn-primary px-6 py-2.5"
              >
                <Play :size="18" fill="currentColor" />
                {{ isAdmin ? '播放全部' : '全部加入队列' }}
              </button>
              <button
                type="button"
                @click="togglePlaylist"
                class="btn-secondary px-5"
                :class="{ 'is-liked': isFavPlaylist }"
              >
                <Heart :size="18" :fill="isFavPlaylist ? 'currentColor' : 'none'" />
                {{ isFavPlaylist ? '已收藏' : '本地收藏' }}
              </button>
            </div>
          </div>
        </div>

        <!-- Track List -->
        <div class="glass-panel glass-table-card">
          <div v-if="status" class="status-success m-4 mb-0" role="status">
            {{ status }}
          </div>

          <table class="glass-table">
            <thead class="hidden md:table-header-group">
              <tr>
                <th class="w-14 text-center">#</th>
                <th>标题</th>
                <th class="hidden md:table-cell">歌手</th>
                <th class="hidden lg:table-cell">专辑</th>
                <th class="hidden w-20 text-right sm:table-cell">时长</th>
                <th class="w-24"></th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(track, index) in tracks"
                :key="track.mid || track.songmid || track.song_mid || track.id || index"
                class="song-row"
              >
                <td class="index-cell hidden w-12 sm:table-cell md:w-14">{{ index + 1 }}</td>
                <td>
                  <div class="song-title line-clamp-1">{{ getTrackTitle(track) }}</div>
                  <div class="song-meta line-clamp-1 md:hidden">{{ getTrackArtist(track) }}</div>
                </td>
                <td class="hidden md:table-cell">
                  <div class="song-meta line-clamp-1 max-w-[200px]">{{ getTrackArtist(track) }}</div>
                </td>
                <td class="hidden lg:table-cell">
                  <div class="song-meta line-clamp-1 max-w-[200px]">{{ getTrackAlbum(track) }}</div>
                </td>
                <td class="duration-cell hidden sm:table-cell">
                  {{ formatDuration(getTrackDurationMs(track)) }}
                </td>
                <td>
                  <div class="row-actions">
                    <button
                      v-if="isAdmin"
                      type="button"
                      @click="enqueue(track, true)"
                      class="row-action-btn is-accent"
                      title="立即播放"
                      aria-label="立即播放"
                    >
                      <Play :size="18" />
                    </button>
                    <button
                      type="button"
                      @click="enqueue(track, false)"
                      class="row-action-btn is-accent"
                      title="添加到队列"
                      aria-label="添加到队列"
                    >
                      <Plus :size="18" />
                    </button>
                    <button
                      type="button"
                      @click="toggleSong(track)"
                      :class="['row-action-btn', isFavSong(track) ? 'is-liked' : 'is-warm']"
                      :title="isFavSong(track) ? '取消本地收藏' : '本地收藏'"
                      :aria-label="isFavSong(track) ? '取消本地收藏' : '本地收藏'"
                    >
                      <Heart :size="18" :fill="isFavSong(track) ? 'currentColor' : 'none'" />
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>

          <div v-if="!tracks.length" class="empty-state py-14">
            <div class="empty-orb">
              <Music :size="28" />
            </div>
            <div class="empty-title">暂无歌曲</div>
          </div>
        </div>
      </div>
    </div>
  </div>
  <FloatingErrorToast :message="actionError" />
</template>
