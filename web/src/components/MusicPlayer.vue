<template>
  <div class="theme-player-shell">
    <div class="theme-player-dock">
      <!-- Error display -->
      <div v-if="error" class="player-error">
        {{ error }}
      </div>

      <!-- Progress Bar -->
      <div
        class="player-progress"
        @click="isAdmin && handleProgressClick($event)"
      >
        <div class="player-progress-track">
          <div class="player-progress-fill" :style="{ width: `${progressPercent}%` }">
            <div class="player-progress-knob"></div>
          </div>
        </div>
      </div>

      <!-- Main player content -->
      <div class="player-body">
        <!-- Track info -->
        <div class="player-track">
          <button
            type="button"
            class="player-artwork group"
            title="查看歌词"
            aria-label="查看歌词"
            @click="openLyrics"
          >
            <img
              v-if="currentTrack?.artwork"
              :src="currentTrack.artwork"
              :alt="currentTrack.title"
            />
            <div v-else class="player-artwork-fallback">
              <Music2 :size="20" />
            </div>
            <div class="player-artwork-overlay">
              <Maximize2 :size="16" />
            </div>
          </button>

          <div class="player-track-info">
            <div class="player-title" @click="openLyrics">
              {{ currentTrack?.title || '未播放' }}
            </div>
            <div class="player-artist">
              {{ currentTrack?.artist || '准备播放' }}
            </div>
          </div>

          <button
            type="button"
            class="player-like-btn"
            :class="{ 'is-liked': isLiked }"
            :disabled="!currentTrack"
            :title="isLiked ? '取消本地收藏' : '本地收藏'"
            :aria-label="isLiked ? '取消本地收藏' : '本地收藏'"
            @click="toggleLike"
          >
            <Heart :size="18" :fill="isLiked ? 'currentColor' : 'none'" />
          </button>
        </div>

        <!-- Player controls (Center) -->
        <div v-if="isAdmin" class="player-center">
          <div class="player-controls-row">
            <button
              type="button"
              class="player-mode-btn"
              :class="{ 'is-active': playbackMode !== 'list' }"
              :title="playbackModeTitle"
              :aria-label="playbackModeTitle"
              @click="cyclePlaybackMode"
            >
              <component :is="playbackModeIcon" :size="18" />
              <span class="player-mode-label">{{ playbackModeLabel }}</span>
              <span v-if="playbackMode === 'repeat_one'" class="player-mode-mark">1</span>
            </button>

            <button
              type="button"
              class="player-skip-btn"
              title="上一首"
              aria-label="上一首"
              @click="skipBackward"
            >
              <SkipBack :size="21" fill="currentColor" />
            </button>

            <button
              type="button"
              class="player-play-btn"
              :title="playerState.isPlaying ? '暂停' : '播放'"
              :aria-label="playerState.isPlaying ? '暂停' : '播放'"
              @click="togglePlayPause"
            >
              <Play v-if="!playerState.isPlaying" :size="19" fill="currentColor" class="ml-0.5" />
              <Pause v-else :size="19" fill="currentColor" />
            </button>

            <button
              type="button"
              class="player-skip-btn"
              title="下一首"
              aria-label="下一首"
              @click="skipForward"
            >
              <SkipForward :size="21" fill="currentColor" />
            </button>
          </div>
        </div>

        <!-- Volume and additional controls (Right) -->
        <div class="player-right">
          <span class="player-time time-code">
            {{ formattedCurrentTime }} / {{ formattedDuration }}
          </span>

          <div v-if="isAdmin" class="player-volume-group">
            <button
              type="button"
              class="player-volume-btn"
              :title="playerState.isMuted || playerState.volume === 0 ? '取消静音' : '静音'"
              :aria-label="playerState.isMuted || playerState.volume === 0 ? '取消静音' : '静音'"
              @click="toggleMute"
            >
              <VolumeX v-if="playerState.isMuted || playerState.volume === 0" :size="19" />
              <Volume2 v-else :size="19" />
            </button>

            <div class="player-volume">
              <div class="player-volume-track" @click="(e) => setVolumeByClick(e)">
                <div
                  class="player-volume-fill"
                  :style="{ width: `${playerState.volume}%` }"
                ></div>
              </div>
              <input
                type="range"
                min="0"
                max="100"
                :value="playerState.volume"
                aria-label="音量"
                class="player-volume-input"
                @input="setVolume(($event.target as HTMLInputElement).valueAsNumber)"
              />
            </div>
          </div>

          <button
            v-if="isAdmin"
            type="button"
            class="player-fx-trigger"
            title="音效"
            aria-label="音效"
            @click="toggleFxPanel"
          >
            <MoreHorizontal :size="19" />
          </button>

          <div v-if="isAdmin && showFxPanel" class="theme-floating-panel player-fx-panel scrollbar-thin">
            <div class="mb-3 flex items-center justify-between">
              <div class="fx-title">音效</div>
              <button type="button" class="fx-close" aria-label="关闭音效面板" @click="showFxPanel = false">✕</button>
            </div>

            <div class="space-y-4">
              <div>
                <div class="fx-row-label">
                  <span>低音 (dB)</span>
                  <span class="fx-value time-code">{{ fxBassDb.toFixed(1) }}</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="18"
                  step="0.1"
                  :value="fxBassDb"
                  class="fx-range"
                  aria-label="低音增益"
                  @input="onFxBassDbInput(($event.target as HTMLInputElement).valueAsNumber)"
                />
              </div>

              <div>
                <div class="fx-row-label">
                  <span>混响</span>
                  <span class="fx-value time-code">{{ fxReverbMix.toFixed(2) }}</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.01"
                  :value="fxReverbMix"
                  class="fx-range"
                  aria-label="混响比例"
                  @input="onFxReverbMixInput(($event.target as HTMLInputElement).valueAsNumber)"
                />
              </div>

              <div>
                <div class="fx-row-label">
                  <span>声像 (L/R)</span>
                  <span class="fx-value time-code">{{ fxPan.toFixed(2) }}</span>
                </div>
                <input
                  type="range"
                  min="-1"
                  max="1"
                  step="0.01"
                  :value="fxPan"
                  class="fx-range"
                  aria-label="声像"
                  @input="onFxPanInput(($event.target as HTMLInputElement).valueAsNumber)"
                />
              </div>

              <div>
                <div class="fx-row-label">
                  <span>立体声宽度</span>
                  <span class="fx-value time-code">{{ fxWidth.toFixed(2) }}</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="3"
                  step="0.01"
                  :value="fxWidth"
                  class="fx-range"
                  aria-label="立体声宽度"
                  @input="onFxWidthInput(($event.target as HTMLInputElement).valueAsNumber)"
                />
              </div>

              <label class="fx-checkbox-row">
                <span>左右互换</span>
                <input type="checkbox" :checked="fxSwapLr" @change="onFxSwapChange(($event.target as HTMLInputElement).checked)" />
              </label>

              <div class="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  class="btn-secondary btn-compact"
                  :disabled="fxLoading"
                  @click="resetFx"
                >
                  重置
                </button>
                <button
                  type="button"
                  class="btn-primary btn-compact"
                  :disabled="fxLoading"
                  @click="reloadFx"
                >
                  刷新
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { 
  Play, 
  Pause, 
  SkipBack, 
  SkipForward, 
  Volume2, 
  VolumeX, 
  Repeat, 
  Shuffle,
  ListMusic,
  Heart,
  MoreHorizontal,
  Maximize2,
  Music2,
} from 'lucide-vue-next'
import { apiGet, apiPost, apiPut } from '../api'
import { isAdmin } from '../auth'
import { isFavoriteSong, toggleFavoriteSong } from '../utils/favorites'

const router = useRouter()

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
}

function openLyrics() {
  void router.push('/lyrics')
}

interface PlayerState {
  isPlaying: boolean
  currentTime: number
  duration: number
  volume: number
  isMuted: boolean
  isShuffled: boolean
  repeatMode: 'none' | 'one' | 'all'
}

type PlaybackMode = 'list' | 'shuffle' | 'repeat_all' | 'repeat_one'

const currentTrack = ref<Track | null>(null)
const playerState = ref<PlayerState>({
  isPlaying: false,
  currentTime: 0,
  duration: 0,
  volume: 100,
  isMuted: false,
  isShuffled: false,
  repeatMode: 'none'
})

const error = ref('')
const isLiked = ref(false)
const queue = ref<Track[]>([])
const currentTrackIndex = ref(-1)
const shuffledQueue = ref<number[]>([])

const showFxPanel = ref(false)
const fxLoading = ref(false)
const fxPan = ref(0)
const fxWidth = ref(1)
const fxSwapLr = ref(false)
const fxBassDb = ref(0)
const fxReverbMix = ref(0)
let fxDebounceTimer: number | null = null
let fxPending: { pan?: number; width?: number; swap_lr?: boolean; bass_db?: number; reverb_mix?: number } = {}
let timer: number | null = null
let pollInterval = 1000 // Dynamic polling interval
let lastUpdateTime = 0

// Computed properties
const formattedCurrentTime = computed(() => formatTime(playerState.value.currentTime))
const formattedDuration = computed(() => formatTime(playerState.value.duration))
const progressPercent = computed(() => {
  if (playerState.value.duration === 0) return 0
  return (playerState.value.currentTime / playerState.value.duration) * 100
})
const playbackMode = computed<PlaybackMode>(() => {
  if (playerState.value.isShuffled) return 'shuffle'
  if (playerState.value.repeatMode === 'all') return 'repeat_all'
  if (playerState.value.repeatMode === 'one') return 'repeat_one'
  return 'list'
})
const playbackModeLabel = computed(() => {
  switch (playbackMode.value) {
    case 'shuffle':
      return '随机'
    case 'repeat_all':
      return '列表循环'
    case 'repeat_one':
      return '单曲循环'
    default:
      return '列表顺序'
  }
})
const playbackModeTitle = computed(() => `播放模式：${playbackModeLabel.value}，点击切换`)
const playbackModeIcon = computed(() => {
  switch (playbackMode.value) {
    case 'shuffle':
      return Shuffle
    case 'repeat_all':
    case 'repeat_one':
      return Repeat
    default:
      return ListMusic
  }
})
// Format time in MM:SS format
function formatTime(seconds: number): string {
  if (!seconds || isNaN(seconds)) return '0:00'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

// Player controls
async function togglePlayPause() {
  try {
    if (playerState.value.isPlaying) {
      await apiPost('/voice/pause', {})
    } else {
      await apiPost('/voice/play', {})
    }
    await loadPlayerState()
  } catch (e: any) {
    error.value = String(e?.message ?? e)
    setTimeout(() => error.value = '', 3000)
  }
}

function showError(msg: string) {
  error.value = msg
  setTimeout(() => error.value = '', 3000)
}

function toggleFxPanel() {
  showFxPanel.value = !showFxPanel.value
  if (showFxPanel.value) {
    void loadFx()
  }
}

async function loadFx() {
  fxLoading.value = true
  try {
    const fx = await apiGet<any>('/voice/fx')
    fxPan.value = Number(fx?.pan ?? 0)
    fxWidth.value = Number(fx?.width ?? 1)
    fxSwapLr.value = Boolean(fx?.swap_lr ?? false)
    fxBassDb.value = Number(fx?.bass_db ?? 0)
    fxReverbMix.value = Number(fx?.reverb_mix ?? 0)
  } catch (e: any) {
    showError(String(e?.message ?? e))
  } finally {
    fxLoading.value = false
  }
}

async function pushFx(update: { pan?: number; width?: number; swap_lr?: boolean; bass_db?: number; reverb_mix?: number }) {
  try {
    await apiPut('/voice/fx', update)
  } catch (e: any) {
    showError(String(e?.message ?? e))
  }
}

function scheduleFxUpdate(update: { pan?: number; width?: number; swap_lr?: boolean; bass_db?: number; reverb_mix?: number }) {
  fxPending = { ...fxPending, ...update }
  if (fxDebounceTimer) {
    window.clearTimeout(fxDebounceTimer)
  }
  fxDebounceTimer = window.setTimeout(() => {
    const payload = fxPending
    fxPending = {}
    fxDebounceTimer = null
    void pushFx(payload)
  }, 50)
}

function onFxPanInput(v: number) {
  fxPan.value = v
  scheduleFxUpdate({ pan: v })
}

function onFxWidthInput(v: number) {
  fxWidth.value = v
  scheduleFxUpdate({ width: v })
}

function onFxSwapChange(v: boolean) {
  fxSwapLr.value = v
  scheduleFxUpdate({ swap_lr: v })
}

function onFxBassDbInput(v: number) {
  fxBassDb.value = v
  scheduleFxUpdate({ bass_db: v })
}

function onFxReverbMixInput(v: number) {
  fxReverbMix.value = v
  scheduleFxUpdate({ reverb_mix: v })
}

async function reloadFx() {
  await loadFx()
}

async function resetFx() {
  fxPan.value = 0
  fxWidth.value = 1
  fxSwapLr.value = false
  fxBassDb.value = 0
  fxReverbMix.value = 0
  await pushFx({ pan: 0, width: 1, swap_lr: false, bass_db: 0, reverb_mix: 0 })
}

async function skipForward() {
  try {
    await apiPost('/voice/next', {})
    await loadPlayerState()
  } catch (e: any) {
    error.value = String(e?.message ?? e)
    setTimeout(() => error.value = '', 3000)
  }
}

async function skipBackward() {
  try {
    await apiPost('/voice/previous', {})
    await loadPlayerState()
  } catch (e: any) {
    error.value = String(e?.message ?? e)
    setTimeout(() => error.value = '', 3000)
  }
}

async function setVolume(volume: number) {
  try {
    playerState.value.volume = volume
    await apiPut('/voice/volume', { volume_percent: volume })
  } catch (e: any) {
    // Silent fail for volume slider drag
  }
}

function setVolumeByClick(event: MouseEvent) {
  const target = event.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  const percent = ((event.clientX - rect.left) / rect.width) * 100
  setVolume(Math.min(100, Math.max(0, percent)))
}

async function toggleMute() {
  try {
    const newVolume = playerState.value.isMuted ? playerState.value.volume || 50 : 0
    playerState.value.isMuted = !playerState.value.isMuted
    await apiPut('/voice/volume', { volume_percent: newVolume })
  } catch (e: any) {
    error.value = String(e?.message ?? e)
    setTimeout(() => error.value = '', 3000)
  }
}

async function seekTo(percent: number) {
  try {
    const seekTime = (percent / 100) * playerState.value.duration
    await apiPost('/voice/seek', { time: seekTime })
    playerState.value.currentTime = seekTime
  } catch (e: any) {
    error.value = String(e?.message ?? e)
    setTimeout(() => error.value = '', 3000)
  }
}

async function setShuffleEnabled(enabled: boolean) {
  if (enabled) {
    generateShuffledQueue()
  }
  await apiPost('/voice/shuffle', { enabled })
}

async function setRepeatMode(mode: PlayerState['repeatMode']) {
  await apiPost('/voice/repeat', { mode })
}

async function setPlaybackMode(mode: PlaybackMode) {
  const nextShuffle = mode === 'shuffle'
  const nextRepeatMode: PlayerState['repeatMode'] =
    mode === 'repeat_all' ? 'all' : mode === 'repeat_one' ? 'one' : 'none'

  const previousShuffle = playerState.value.isShuffled
  const previousRepeatMode = playerState.value.repeatMode

  playerState.value.isShuffled = nextShuffle
  playerState.value.repeatMode = nextRepeatMode

  try {
    if (previousShuffle !== nextShuffle) {
      await setShuffleEnabled(nextShuffle)
    }
    if (previousRepeatMode !== nextRepeatMode) {
      await setRepeatMode(nextRepeatMode)
    }
  } catch (e: any) {
    playerState.value.isShuffled = previousShuffle
    playerState.value.repeatMode = previousRepeatMode
    error.value = String(e?.message ?? e)
    setTimeout(() => error.value = '', 3000)
  }
}

async function cyclePlaybackMode() {
  const modes: PlaybackMode[] = ['list', 'shuffle', 'repeat_all', 'repeat_one']
  const currentIndex = modes.indexOf(playbackMode.value)
  const nextMode = modes[(currentIndex + 1) % modes.length]
  await setPlaybackMode(nextMode)
}

function generateShuffledQueue() {
  if (queue.value.length === 0) return
  
  const indices = Array.from({ length: queue.value.length }, (_, i) => i)
  
  // Fisher-Yates shuffle algorithm
  for (let i = indices.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[indices[i], indices[j]] = [indices[j], indices[i]]
  }
  
  shuffledQueue.value = indices
}



async function loadQueue() {
  try {
    queue.value = await apiGet<Track[]>('/queue')
    if (currentTrack.value) {
      currentTrackIndex.value = queue.value.findIndex(t => t.id === currentTrack.value?.id)
      const matchedTrack = queue.value.find((track) => track.id === currentTrack.value?.id)
      if (matchedTrack) {
        currentTrack.value = {
          ...matchedTrack,
          ...currentTrack.value,
          track_id: matchedTrack.track_id,
          source: matchedTrack.source,
          song_mid: matchedTrack.song_mid,
        }
        isLiked.value = isFavoriteSong(currentTrack.value)
      }
    }
  } catch (e: any) {
    // Silent fail for queue loading
  }
}

async function toggleLike() {
  if (!currentTrack.value?.track_id) return
  const liked = toggleFavoriteSong({
    source: currentTrack.value.source,
    track_id: currentTrack.value.track_id,
    song_mid: currentTrack.value.song_mid,
    name: currentTrack.value.title,
    artist: currentTrack.value.artist,
    album: currentTrack.value.album,
    artwork_url: currentTrack.value.artwork,
    duration_ms: playerState.value.duration * 1000,
  })
  isLiked.value = liked
}

// Load current player state with adaptive polling
async function loadPlayerState() {
  try {
    const state = await apiGet<any>('/voice/status')
    
    const wasPlaying = playerState.value.isPlaying
    const previousTrackId = currentTrack.value?.id
    
    playerState.value.isPlaying = state.state === 'playing'
    playerState.value.volume = Number(state.volume_percent ?? 100)
    playerState.value.currentTime = Number(state.current_time ?? 0)
    playerState.value.duration = Number(state.duration ?? 0)
    playerState.value.isShuffled = Boolean(state.is_shuffled ?? false)
    playerState.value.repeatMode = state.repeat_mode ?? 'none'
    
    // Check if track changed to update local like status
    const nextTrackId = Number(state.track_id || 0)
    if (nextTrackId && nextTrackId !== currentTrack.value?.id) {
      // Update current track index when track changes
      if (queue.value.length > 0) {
        currentTrackIndex.value = queue.value.findIndex(t => t.id === nextTrackId)
      }
    }

    if (state.now_playing_title) {
      const matchedTrack = queue.value.find((track) => track.id === nextTrackId)
      currentTrack.value = {
        id: nextTrackId,
        track_id: matchedTrack?.track_id,
        source: matchedTrack?.source,
        song_mid: matchedTrack?.song_mid,
        title: state.now_playing_title,
        artist: state.now_playing_artist || 'Unknown Artist',
        album: state.now_playing_album,
        artwork: state.artwork_url
      }

      isLiked.value = isFavoriteSong(currentTrack.value)
    } else {
      isLiked.value = false
    }
    
    // Handle track end and repeat logic
    if (state.state === 'ended' || (state.state === 'stopped' && playerState.value.currentTime >= playerState.value.duration && playerState.value.duration > 0)) {
      await handleTrackEnd()
    }
    
    // Adaptive polling logic
    updatePollInterval(wasPlaying, previousTrackId, state)
    
  } catch (e: any) {
    // Don't show error for status poll
    // Increase poll interval on error to reduce load
    pollInterval = Math.min(pollInterval * 1.5, 5000)
  }
}

function updatePollInterval(wasPlaying: boolean, previousTrackId: number | undefined, state: any) {
  const now = Date.now()
  const isPlaying = state.state === 'playing'
  const trackChanged = state.track_id !== previousTrackId
  
  // Fast polling when playing or track just changed
  if (isPlaying || trackChanged || (wasPlaying !== isPlaying)) {
    pollInterval = 1000
  }
  // Slower polling when paused/idle for more than 30 seconds
  else if (!isPlaying && (now - lastUpdateTime > 30000)) {
    pollInterval = 3000
  }
  // Medium polling when recently paused
  else if (!isPlaying) {
    pollInterval = 2000
  }
  
  lastUpdateTime = now
  
  // Restart timer with new interval if it changed
  if (timer) {
    clearInterval(timer)
    timer = window.setInterval(() => {
      void loadPlayerState()
    }, pollInterval)
  }
}

async function handleTrackEnd() {
  if (!isAdmin.value) return
  try {
    if (playerState.value.repeatMode === 'one') {
      // Repeat current track
      await apiPost('/voice/seek', { time: 0 })
      await apiPost('/voice/play', {})
    } else if (playerState.value.repeatMode === 'all' || currentTrackIndex.value < queue.value.length - 1) {
      // Play next track or loop to beginning
      await skipForward()
    }
    // If repeatMode is 'none' and we're at the end, just stop
  } catch (e: any) {
    error.value = String(e?.message ?? e)
    setTimeout(() => error.value = '', 3000)
  }
}

// Progress bar click handler
function handleProgressClick(event: MouseEvent) {
  const progressBar = event.currentTarget as HTMLElement
  const rect = progressBar.getBoundingClientRect()
  const percent = ((event.clientX - rect.left) / rect.width) * 100
  seekTo(percent)
}

onMounted(() => {
  void loadPlayerState()
  void loadQueue()
  timer = window.setInterval(() => {
    void loadPlayerState()
  }, pollInterval)
})

onUnmounted(() => {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
  if (fxDebounceTimer) {
    window.clearTimeout(fxDebounceTimer)
    fxDebounceTimer = null
  }
})
</script>

<style scoped>
@keyframes fade-in-up {
  from { opacity: 0; transform: translate(-50%, 10px); }
  to { opacity: 1; transform: translate(-50%, 0); }
}
.animate-fade-in-up {
  animation: fade-in-up 0.3s ease-out forwards;
}
</style>
