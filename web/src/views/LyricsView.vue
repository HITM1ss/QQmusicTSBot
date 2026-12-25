<script setup lang="ts">
import { onMounted, onUnmounted, ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { apiGet, apiPost } from '../api'
import { isAdmin } from '../auth'
import LyricsDisplay from '../components/LyricsDisplay.vue'
import { isFavoriteSong, toggleFavoriteSong } from '../utils/favorites'
import {
  ArrowLeft,
  Play,
  Pause,
  SkipBack,
  SkipForward,
  Heart,
  Music2,
  Shuffle,
  Repeat
} from 'lucide-vue-next'

const router = useRouter()

const trackId = ref<number>(0)
const currentTime = ref<number>(0)
const duration = ref<number>(0)
const artwork = ref<string>('')
const title = ref<string>('')
const artist = ref<string>('')
const album = ref<string>('')
const isPlaying = ref<boolean>(false)
const isLiked = ref<boolean>(false)
const currentQueueTrack = ref<any>(null)
const isShuffled = ref<boolean>(false)
const repeatMode = ref<'none' | 'one' | 'all'>('none')

let timer: number | null = null

async function loadCurrentQueueTrack(queueItemId: number) {
  if (!queueItemId) {
    currentQueueTrack.value = null
    return
  }
  const queue = await apiGet<any[]>('/queue')
  currentQueueTrack.value = queue.find((item) => Number(item?.id) === queueItemId) || null
}

async function loadState() {
  try {
    const st = await apiGet<any>('/voice/status')
    const nextTrackId = Number(st?.track_id ?? 0)
    if (nextTrackId !== trackId.value) {
      trackId.value = nextTrackId
      await loadCurrentQueueTrack(nextTrackId)
    }
    currentTime.value = Number(st?.current_time ?? 0)
    duration.value = Number(st?.duration ?? 0)
    artwork.value = String(st?.artwork_url || '')
    title.value = String(st?.now_playing_title || '')
    artist.value = String(st?.now_playing_artist || '')
    album.value = String(st?.now_playing_album || '')
    isPlaying.value = st?.state === 'playing'
    isShuffled.value = Boolean(st?.is_shuffled ?? false)
    repeatMode.value = st?.repeat_mode ?? 'none'
    isLiked.value = currentQueueTrack.value ? isFavoriteSong(currentQueueTrack.value) : false
  } catch {
    // ignore
  }
}

const backdropStyle = computed(() => {
  if (!artwork.value) {
    return {
      background: 'linear-gradient(135deg, #0b3248 0%, #0b6a82 48%, #2b1f2a 100%)'
    }
  }
  return {
    backgroundImage: `url(${artwork.value})`,
  }
})

const progressPercent = computed(() => {
  if (!duration.value) return 0
  return (currentTime.value / duration.value) * 100
})

function formatTime(seconds: number): string {
  if (!seconds || isNaN(seconds)) return '0:00'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

function goBack() {
  router.back()
}

async function togglePlayPause() {
  try {
    if (isPlaying.value) {
      await apiPost('/voice/pause', {})
    } else {
      await apiPost('/voice/play', {})
    }
    await loadState()
  } catch (e) {
    console.error('Failed to toggle playback:', e)
  }
}

async function skipForward() {
  try {
    await apiPost('/voice/next', {})
    await loadState()
  } catch (e) {
    console.error('Failed to skip forward:', e)
  }
}

async function skipBackward() {
  try {
    await apiPost('/voice/previous', {})
    await loadState()
  } catch (e) {
    console.error('Failed to skip backward:', e)
  }
}

async function seekTo(event: MouseEvent) {
  try {
    const target = event.currentTarget as HTMLElement
    const rect = target.getBoundingClientRect()
    const percent = ((event.clientX - rect.left) / rect.width)
    const seekTime = percent * duration.value
    await apiPost('/voice/seek', { time: seekTime })
    currentTime.value = seekTime
  } catch (e) {
    console.error('Failed to seek:', e)
  }
}

async function toggleLike() {
  if (!trackId.value || !currentQueueTrack.value) return
  const liked = toggleFavoriteSong({
    source: currentQueueTrack.value.source,
    track_id: currentQueueTrack.value.track_id,
    song_mid: currentQueueTrack.value.song_mid,
    name: title.value,
    artist: artist.value,
    album: album.value,
    artwork_url: artwork.value,
    duration_ms: duration.value * 1000,
  })
  isLiked.value = liked
}

async function toggleShuffle() {
  try {
    isShuffled.value = !isShuffled.value
    await apiPost('/voice/shuffle', { enabled: isShuffled.value })
    await loadState()
  } catch (e) {
    console.error('Failed to toggle shuffle:', e)
  }
}

async function toggleRepeat() {
  try {
    const modes: ('none' | 'one' | 'all')[] = ['none', 'all', 'one']
    const currentIndex = modes.indexOf(repeatMode.value)
    repeatMode.value = modes[(currentIndex + 1) % modes.length]
    await apiPost('/voice/repeat', { mode: repeatMode.value })
    await loadState()
  } catch (e) {
    console.error('Failed to toggle repeat:', e)
  }
}

onMounted(() => {
  void loadState()
  timer = window.setInterval(() => {
    void loadState()
  }, 1000)
})

onUnmounted(() => {
  if (timer !== null) {
    window.clearInterval(timer)
    timer = null
  }
})

</script>

<template>
  <div class="lyrics-stage">
    <!-- Ambient artwork glow -->
    <div
      class="lyrics-artwork-backdrop"
      :style="backdropStyle"
    ></div>
    <div class="lyrics-veil"></div>

    <div class="lyrics-shell">
      <!-- Minimal header -->
      <header class="lyrics-topbar">
        <button
          type="button"
          @click="goBack"
          class="glass-icon-btn"
          title="返回"
          aria-label="返回"
        >
          <ArrowLeft :size="20" />
        </button>

        <div class="lyrics-mobile-label md:hidden">正在播放</div>
        <div class="h-10 w-10 md:hidden" aria-hidden="true"></div>
      </header>

      <!-- Main content -->
      <div class="lyrics-body">
        <!-- Left Side: Album Art & Info (Desktop) -->
        <aside class="lyrics-side">
          <div class="lyrics-artwork-frame">
            <div class="lyrics-artwork">
              <img
                v-if="artwork"
                :src="artwork"
                :alt="title"
              />
              <div v-else class="lyrics-artwork-fallback">
                <Music2 :size="56" />
              </div>
            </div>
          </div>

          <div class="lyrics-track-info">
            <h1 class="lyrics-title">
              {{ title || '暂无播放' }}
            </h1>
            <div class="lyrics-artist">
              {{ artist || '等待播放' }}
            </div>
            <div v-if="album" class="lyrics-album">
              {{ album }}
            </div>
          </div>

          <div class="lyrics-spacer"></div>

          <!-- Integrated Player Controls -->
          <div class="lyrics-controls">
            <!-- Progress Bar -->
            <div class="lyrics-progress-row">
              <span class="lyrics-time">{{ formatTime(currentTime) }}</span>
              <div
                class="lyrics-progress"
                @click="isAdmin && seekTo($event)"
              >
                <div class="lyrics-progress-track">
                  <div
                    class="lyrics-progress-fill"
                    :style="{ width: `${progressPercent}%` }"
                  ></div>
                </div>
                <div
                  class="lyrics-progress-knob"
                  :style="{ left: `${progressPercent}%` }"
                ></div>
              </div>
              <span class="lyrics-time">{{ formatTime(duration) }}</span>
            </div>

            <!-- Buttons -->
            <div class="lyrics-controls-row">
              <div class="flex items-center gap-1">
                <button
                  v-if="isAdmin"
                  type="button"
                  @click="toggleShuffle"
                  :class="['lyrics-mode-btn', { 'is-active': isShuffled }]"
                  title="随机播放"
                  aria-label="随机播放"
                >
                  <Shuffle :size="19" />
                </button>
              </div>

              <div class="lyrics-transport">
                <button
                  v-if="isAdmin"
                  type="button"
                  @click="skipBackward"
                  class="lyrics-skip-btn"
                  title="上一首"
                  aria-label="上一首"
                >
                  <SkipBack :size="24" fill="currentColor" />
                </button>

                <button
                  v-if="isAdmin"
                  type="button"
                  @click="togglePlayPause"
                  class="lyrics-play-btn"
                  :title="isPlaying ? '暂停' : '播放'"
                  :aria-label="isPlaying ? '暂停' : '播放'"
                >
                  <Play v-if="!isPlaying" :size="23" fill="currentColor" class="ml-0.5" />
                  <Pause v-else :size="23" fill="currentColor" />
                </button>

                <button
                  v-if="isAdmin"
                  type="button"
                  @click="skipForward"
                  class="lyrics-skip-btn"
                  title="下一首"
                  aria-label="下一首"
                >
                  <SkipForward :size="24" fill="currentColor" />
                </button>
              </div>

              <div class="flex items-center gap-1">
                <button
                  v-if="isAdmin"
                  type="button"
                  @click="toggleRepeat"
                  :class="['lyrics-mode-btn', { 'is-active': repeatMode !== 'none' }]"
                  title="循环播放"
                  aria-label="循环播放"
                >
                  <Repeat :size="19" />
                  <span v-if="repeatMode === 'one'" class="lyrics-repeat-mark">1</span>
                </button>

                <button
                  type="button"
                  @click="toggleLike"
                  :class="['lyrics-like-btn', { 'is-liked': isLiked }]"
                  title="收藏"
                  aria-label="收藏"
                >
                  <Heart :size="19" :fill="isLiked ? 'currentColor' : 'none'" />
                </button>
              </div>
            </div>
          </div>
        </aside>

        <!-- Right Side: Lyrics + Mobile Player -->
        <div class="lyrics-content">
          <LyricsDisplay
            :key="trackId"
            :track-id="trackId"
            :current-time="currentTime"
            :is-visible="true"
            :show-header="false"
            theme="apple-music"
            class="mask-gradient min-h-0 flex-1 pb-24 md:pb-0"
          />

          <!-- Mobile Player Controls (Fixed Bottom) -->
          <div class="lyrics-mobile-dock md:hidden">
            <div class="flex items-center justify-between gap-3">
              <div class="min-w-0 flex-1">
                <div class="lyrics-mobile-title truncate">{{ title || '暂无播放' }}</div>
                <div class="lyrics-mobile-artist truncate">{{ artist || '等待播放' }}</div>
              </div>
              <button
                type="button"
                @click="toggleLike"
                :class="['lyrics-like-btn', { 'is-liked': isLiked }]"
                title="收藏"
                aria-label="收藏"
              >
                <Heart :size="22" :fill="isLiked ? 'currentColor' : 'none'" />
              </button>
            </div>

            <div class="lyrics-mobile-progress" @click="isAdmin && seekTo($event)">
              <div class="lyrics-progress-track">
                <div
                  class="lyrics-progress-fill"
                  :style="{ width: `${progressPercent}%` }"
                ></div>
              </div>
            </div>

            <div class="lyrics-mobile-buttons">
              <button
                v-if="isAdmin"
                type="button"
                @click="toggleShuffle"
                :class="['lyrics-mode-btn', { 'is-active': isShuffled }]"
                title="随机播放"
                aria-label="随机播放"
              >
                <Shuffle :size="19" />
              </button>

              <button
                v-if="isAdmin"
                type="button"
                @click="skipBackward"
                class="lyrics-skip-btn"
                title="上一首"
                aria-label="上一首"
              >
                <SkipBack :size="23" fill="currentColor" />
              </button>

              <button
                v-if="isAdmin"
                type="button"
                @click="togglePlayPause"
                class="lyrics-play-btn"
                :title="isPlaying ? '暂停' : '播放'"
                :aria-label="isPlaying ? '暂停' : '播放'"
              >
                <Play v-if="!isPlaying" :size="22" fill="currentColor" class="ml-0.5" />
                <Pause v-else :size="22" fill="currentColor" />
              </button>

              <button
                v-if="isAdmin"
                type="button"
                @click="skipForward"
                class="lyrics-skip-btn"
                title="下一首"
                aria-label="下一首"
              >
                <SkipForward :size="23" fill="currentColor" />
              </button>

              <button
                v-if="isAdmin"
                type="button"
                @click="toggleRepeat"
                :class="['lyrics-mode-btn', { 'is-active': repeatMode !== 'none' }]"
                title="循环播放"
                aria-label="循环播放"
              >
                <Repeat :size="19" />
                <span v-if="repeatMode === 'one'" class="lyrics-repeat-mark">1</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mask-gradient {
  mask-image: linear-gradient(to bottom, 
    transparent 0%, 
    black 10%, 
    black 80%, 
    transparent 100%
  );
  -webkit-mask-image: linear-gradient(to bottom, 
    transparent 0%, 
    black 10%, 
    black 80%, 
    transparent 100%
  );
}
</style>
