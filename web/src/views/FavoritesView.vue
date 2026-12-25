<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Heart,
  Music,
  ListMusic,
  Trash2,
  Play,
  Plus,
} from 'lucide-vue-next'
import EmptyState from '../components/EmptyState.vue'
import FloatingErrorToast from '../components/FloatingErrorToast.vue'
import { apiPost } from '../api'
import { isAdmin } from '../auth'
import { useTransientMessage } from '../composables/useTransientMessage'
import {
  getFavoriteSongKey,
  getFavoritePlaylists,
  getFavoriteSongs,
  removeFavoritePlaylist,
  removeFavoriteSong,
  toggleFavoritePlaylist,
  toggleFavoriteSong,
  type FavoritePlaylist,
  type FavoriteSong,
} from '../utils/favorites'

const router = useRouter()

const activeTab = ref<'songs' | 'playlists'>('songs')
const songs = ref<FavoriteSong[]>([])
const playlists = ref<FavoritePlaylist[]>([])
const { message: actionError, showMessage: showActionError } = useTransientMessage()

function refresh() {
  songs.value = getFavoriteSongs()
  playlists.value = getFavoritePlaylists()
}

const sortedSongs = computed(() => {
  return [...songs.value].sort((a, b) => Number(b._fav_at || 0) - Number(a._fav_at || 0))
})

const sortedPlaylists = computed(() => {
  return [...playlists.value].sort((a, b) => Number(b._fav_at || 0) - Number(a._fav_at || 0))
})

function formatDuration(durationMs?: number): string {
  const ms = Number(durationMs)
  if (!Number.isFinite(ms) || ms <= 0) return '--:--'
  const minutes = Math.floor(ms / 60000)
  const seconds = Math.floor((ms % 60000) / 1000)
  return `${minutes}:${seconds.toString().padStart(2, '0')}`
}

function isQQMusicSong(song: FavoriteSong): boolean {
  return song.source === 'qqmusic' || String(song.track_id || '').startsWith('qqmusic:') || !!song.song_mid
}

function getSongArtists(song: FavoriteSong): string {
  if (song.artist) return song.artist
  return (song.artists || []).map((artist) => artist.name).join(', ')
}

function getSongAlbum(song: FavoriteSong): string {
  return song.album || ''
}

function getSongArtwork(song: FavoriteSong): string {
  return song.artwork_url || ''
}

function getSongSourceLabel(song: FavoriteSong): string {
  return 'QQ音乐'
}

async function playSong(song: FavoriteSong) {
  try {
    if (isQQMusicSong(song)) {
      await apiPost('/queue/qqmusic', {
        song_mid: String(song.song_mid || String(song.track_id || '').split(':', 2)[1] || ''),
        title: song.name,
        artist: getSongArtists(song),
        play_now: true,
        quality: '320',
        album_mid: String(song.album_mid || ''),
        duration_ms: song.duration_ms,
      })
      return
    }
    throw new Error('不支持的音乐来源')
  } catch (e: any) {
    const msg = String(e?.message ?? e)
    showActionError(`点歌失败: ${msg}`)
  }
}

async function addToQueue(song: FavoriteSong) {
  try {
    if (isQQMusicSong(song)) {
      await apiPost('/queue/qqmusic', {
        song_mid: String(song.song_mid || String(song.track_id || '').split(':', 2)[1] || ''),
        title: song.name,
        artist: getSongArtists(song),
        play_now: false,
        quality: '320',
        album_mid: String(song.album_mid || ''),
        duration_ms: song.duration_ms,
      })
      return
    }
    throw new Error('不支持的音乐来源')
  } catch (e: any) {
    const msg = String(e?.message ?? e)
    showActionError(`添加到队列失败: ${msg}`)
  }
}

function openPlaylist(playlist: FavoritePlaylist) {
  void router.push(`/playlist/${playlist.id}`)
}

function unfavSong(song: FavoriteSong) {
  removeFavoriteSong(song)
  refresh()
}

function unfavPlaylist(id: number) {
  removeFavoritePlaylist(id)
  refresh()
}

function togglePlaylist(pl: FavoritePlaylist) {
  toggleFavoritePlaylist(pl)
  refresh()
}

function toggleSong(s: FavoriteSong) {
  toggleFavoriteSong(s)
  refresh()
}

onMounted(refresh)
</script>

<template>
  <div class="view-shell">
    <section class="view-header glass-panel flex flex-wrap items-center justify-between gap-3">
      <div class="min-w-0">
        <h1 class="page-heading">
          <Heart :size="24" class="page-heading-icon page-heading-icon--warm" fill="currentColor" />
          本地收藏
        </h1>
        <p class="page-subtitle">保存喜欢的歌曲和歌单，随时点播或加入队列。</p>
      </div>

      <div class="segmented-control" role="group" aria-label="收藏类型">
        <button
          type="button"
          :aria-pressed="activeTab === 'songs'"
          :class="['segment-tab', { 'segment-tab-active': activeTab === 'songs' }]"
          @click="activeTab = 'songs'"
        >
          <Music :size="15" />
          <span>歌曲</span>
        </button>

        <button
          type="button"
          :aria-pressed="activeTab === 'playlists'"
          :class="['segment-tab', { 'segment-tab-active': activeTab === 'playlists' }]"
          @click="activeTab = 'playlists'"
        >
          <ListMusic :size="15" />
          <span>歌单</span>
        </button>
      </div>
    </section>

    <div class="view-scroll scrollbar-thin">
      <div class="mx-auto w-full max-w-[1600px]">
        <template v-if="activeTab === 'songs'">
          <EmptyState
            v-if="sortedSongs.length === 0"
            :icon="Music"
            title="暂无本地收藏歌曲"
            description="你可以在 QQ 音乐搜索结果里点击心形收藏到本地"
          />

          <div v-else class="glass-panel glass-table-card mx-auto max-w-6xl">
            <table class="glass-table">
              <thead class="hidden md:table-header-group">
                <tr>
                  <th class="w-14 text-center">#</th>
                  <th>标题</th>
                  <th class="hidden md:table-cell">歌手</th>
                  <th class="hidden lg:table-cell">专辑</th>
                  <th class="hidden w-20 text-right sm:table-cell">时长</th>
                  <th class="w-28"></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(song, index) in sortedSongs"
                  :key="getFavoriteSongKey(song) || song.id"
                  class="song-row"
                >
                  <td class="index-cell w-10 md:w-14">{{ index + 1 }}</td>
                  <td>
                    <div class="flex items-center gap-3">
                      <div class="song-thumb">
                        <img
                          v-if="getSongArtwork(song)"
                          :src="getSongArtwork(song)"
                          :alt="song.name"
                        />
                        <div v-else class="song-thumb-fallback">
                          <Music :size="17" />
                        </div>
                      </div>
                      <div class="min-w-0">
                        <div class="song-title line-clamp-1" :title="song.name">{{ song.name }}</div>
                        <div class="song-meta line-clamp-1 md:hidden">
                          {{ getSongArtists(song) || '未知作者' }}
                        </div>
                        <div class="mt-1 hidden md:flex">
                          <span class="source-tag">{{ getSongSourceLabel(song) }}</span>
                        </div>
                      </div>
                    </div>
                  </td>
                  <td class="hidden md:table-cell">
                    <div class="song-meta line-clamp-1 max-w-[150px]">{{ getSongArtists(song) }}</div>
                  </td>
                  <td class="hidden lg:table-cell">
                    <div class="song-meta line-clamp-1 max-w-[150px]">{{ getSongAlbum(song) }}</div>
                  </td>
                  <td class="duration-cell hidden sm:table-cell">{{ formatDuration(song.duration_ms) }}</td>
                  <td>
                    <div class="row-actions">
                      <button
                        type="button"
                        class="row-action-btn is-accent"
                        title="添加到队列"
                        aria-label="添加到队列"
                        @click="addToQueue(song)"
                      >
                        <Plus :size="18" />
                      </button>

                      <button
                        v-if="isAdmin"
                        type="button"
                        class="row-action-btn is-accent"
                        title="立即播放"
                        aria-label="立即播放"
                        @click="playSong(song)"
                      >
                        <Play :size="18" />
                      </button>

                      <button
                        type="button"
                        class="row-action-btn is-danger"
                        title="取消收藏"
                        aria-label="取消收藏"
                        @click="unfavSong(song)"
                      >
                        <Trash2 :size="18" />
                      </button>

                      <button
                        type="button"
                        class="row-action-btn is-liked"
                        title="已收藏"
                        aria-label="已收藏"
                        @click="toggleSong(song)"
                      >
                        <Heart :size="18" fill="currentColor" />
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </template>

        <template v-else>
          <EmptyState
            v-if="sortedPlaylists.length === 0"
            :icon="ListMusic"
            title="暂无本地收藏歌单"
            description="你可以在歌单广场或歌单详情页点击心形收藏到本地"
          />

          <div v-else class="playlist-grid">
            <article
              v-for="pl in sortedPlaylists"
              :key="pl.id"
              class="playlist-card group"
            >
              <div
                class="playlist-cover cursor-pointer"
                @click="openPlaylist(pl)"
              >
                <img
                  v-if="pl.coverImgUrl"
                  :src="pl.coverImgUrl"
                  :alt="pl.name"
                  loading="lazy"
                />
                <div v-else class="song-thumb-fallback h-full w-full">
                  <ListMusic :size="28" />
                </div>
              </div>

              <div class="playlist-card-body min-w-0">
                <h3
                  class="playlist-title line-clamp-2 cursor-pointer"
                  :title="pl.name"
                  @click="openPlaylist(pl)"
                >
                  {{ pl.name }}
                </h3>
                <p class="playlist-creator">{{ pl.creator?.nickname }}</p>

                <div class="mt-2.5 flex items-center gap-1.5">
                  <button
                    type="button"
                    class="btn-secondary btn-compact flex-1"
                    @click="openPlaylist(pl)"
                  >
                    查看
                  </button>
                  <button
                    type="button"
                    class="row-action-btn is-danger"
                    title="取消收藏"
                    aria-label="取消收藏"
                    @click="unfavPlaylist(pl.id)"
                  >
                    <Trash2 :size="15" />
                  </button>
                  <button
                    type="button"
                    class="row-action-btn is-liked"
                    title="已收藏"
                    aria-label="已收藏"
                    @click="togglePlaylist(pl)"
                  >
                    <Heart :size="15" fill="currentColor" />
                  </button>
                </div>
              </div>
            </article>
          </div>
        </template>
      </div>
    </div>
  </div>
  <FloatingErrorToast :message="actionError" />
</template>
