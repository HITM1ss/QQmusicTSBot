<script setup lang="ts">
import { onMounted, onUnmounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { apiGet, apiPost } from '../api'
import { isAdmin } from '../auth'
import LyricsDisplay from '../components/LyricsDisplay.vue'
import { isFavoriteSong } from '../utils/favorites'
import { isLyricsTransitionActive, runLyricsTransition } from '../utils/lyricsTransition'
import {
  mergeQueueTrack,
  playback,
  refreshPlaybackLike,
  togglePlaybackLike,
  type PlayerTrack,
  type QueueTrack,
  type RepeatMode,
} from '../playerStore'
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

// Render straight from the shared playback snapshot the dock writes to, so the
// first frame of the lyrics page already matches the dock that expanded into it.
const track = computed<PlayerTrack | null>(() => playback.track)
const trackId = computed<number>(() => track.value?.id ?? 0)
const currentTime = computed<number>(() => playback.currentTime)
const duration = computed<number>(() => playback.duration)
const artwork = computed<string>(() => track.value?.artwork ?? '')
const title = computed<string>(() => track.value?.title ?? '')
const artist = computed<string>(() => track.value?.artist ?? '')
const album = computed<string>(() => track.value?.album ?? '')
const isPlaying = computed<boolean>(() => playback.isPlaying)
const isLiked = computed<boolean>(() => playback.isLiked)
const isShuffled = computed<boolean>(() => playback.isShuffled)
const repeatMode = computed<RepeatMode>(() => playback.repeatMode)

let timer: number | null = null

async function loadCurrentQueueTrack(queueItemId: number) {
  try {
    const queue = await apiGet<QueueTrack[]>('/queue')
    const matched = queue.find((item) => Number(item?.id) === queueItemId) || null
    if (playback.track?.id !== queueItemId) return
    playback.queueTrack = matched
    if (matched) {
      playback.track = mergeQueueTrack(playback.track, matched)
    }
    refreshPlaybackLike()
  } catch {
    // ignore queue lookup errors
  }
}

async function loadState() {
  try {
    const st = await apiGet<any>('/voice/status')
    const nextTrackId = Number(st?.track_id ?? 0)
    const nextTitle = String(st?.now_playing_title || '')
    const previousTrack = playback.track
    const sameTrack = previousTrack?.id === nextTrackId

    if (nextTitle) {
      const previous = sameTrack ? previousTrack : null
      const queued = playback.queueTrack?.id === nextTrackId ? playback.queueTrack : null
      if (!queued) playback.queueTrack = null
      playback.track = mergeQueueTrack({
        id: nextTrackId,
        track_id: previous?.track_id,
        source: previous?.source,
        song_mid: previous?.song_mid,
        title: nextTitle,
        artist: String(st?.now_playing_artist || ''),
        album: String(st?.now_playing_album || ''),
        artwork: String(st?.artwork_url || ''),
      }, queued)
      if (!sameTrack || !queued) {
        await loadCurrentQueueTrack(nextTrackId)
      } else {
        refreshPlaybackLike()
      }
    } else {
      playback.track = null
      playback.queueTrack = null
      playback.isLiked = false
    }

    playback.currentTime = Number(st?.current_time ?? 0)
    playback.duration = Number(st?.duration ?? 0)
    playback.isPlaying = st?.state === 'playing'
    playback.isShuffled = Boolean(st?.is_shuffled ?? false)
    playback.repeatMode = (st?.repeat_mode ?? 'none') as RepeatMode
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
  if (isLyricsTransitionActive()) return
  const hasBackEntry = Boolean(window.history.state?.back)
  void runLyricsTransition('leave', () => (hasBackEntry ? router.back() : router.push('/search')))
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
    playback.currentTime = seekTime
  } catch (e) {
    console.error('Failed to seek:', e)
  }
}

function toggleLike() {
  if (!trackId.value) return
  togglePlaybackLike()
}

async function toggleShuffle() {
  try {
    playback.isShuffled = !playback.isShuffled
    await apiPost('/voice/shuffle', { enabled: playback.isShuffled })
    await loadState()
  } catch (e) {
    console.error('Failed to toggle shuffle:', e)
  }
}

async function toggleRepeat() {
  try {
    const modes: RepeatMode[] = ['none', 'all', 'one']
    const currentIndex = modes.indexOf(playback.repeatMode)
    playback.repeatMode = modes[(currentIndex + 1) % modes.length]
    await apiPost('/voice/repeat', { mode: playback.repeatMode })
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
                  data-lyrics-prev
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
                  data-lyrics-next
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
                data-lyrics-prev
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
                data-lyrics-next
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
