import { reactive } from 'vue'
import { isFavoriteSong, toggleFavoriteSong } from './utils/favorites'

export type RepeatMode = 'none' | 'one' | 'all'

export interface PlayerTrack {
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

export interface QueueTrack {
  id: number
  track_id?: string
  source?: 'qqmusic'
  song_mid?: string
  title?: string
  name?: string
  artist?: string
  album?: string
  artwork?: string
  duration?: number
}

export interface PlaybackState {
  track: PlayerTrack | null
  queueTrack: QueueTrack | null
  isPlaying: boolean
  currentTime: number
  duration: number
  volume: number
  isMuted: boolean
  isShuffled: boolean
  repeatMode: RepeatMode
  isLiked: boolean
}

/**
 * Shared playback snapshot for the player dock and the lyrics stage.
 *
 * Both views render from this single reactive store: the lyrics page seeds its
 * first render from it (so entering the dock-to-lyrics view transition already
 * shows the right track, artwork and play state), and the dock picks the state
 * back up when the lyrics page closes.
 */
export const playback = reactive<PlaybackState>({
  track: null,
  queueTrack: null,
  isPlaying: false,
  currentTime: 0,
  duration: 0,
  volume: 100,
  isMuted: false,
  isShuffled: false,
  repeatMode: 'none',
  isLiked: false,
})

/** Copy queue item identifiers onto the current track so favorites can be matched. */
export function mergeQueueTrack(track: PlayerTrack, queueTrack: QueueTrack | null | undefined): PlayerTrack {
  if (!queueTrack) return track
  return {
    ...track,
    track_id: track.track_id || queueTrack.track_id,
    source: track.source || queueTrack.source,
    song_mid: track.song_mid || queueTrack.song_mid,
    album: track.album || queueTrack.album,
    artwork: track.artwork || queueTrack.artwork,
  }
}

/** Re-read the local favorites list for the current track. */
export function refreshPlaybackLike(): boolean {
  const track = playback.track
  if (!track?.track_id && !track?.song_mid) {
    playback.isLiked = false
    return false
  }
  playback.isLiked = isFavoriteSong({
    source: track.source,
    track_id: track.track_id,
    song_mid: track.song_mid,
  })
  return playback.isLiked
}

/** Toggle the local favorite flag for the current track and return the new state. */
export function togglePlaybackLike(): boolean {
  const track = playback.track
  if (!track?.track_id && !track?.song_mid) return playback.isLiked
  const liked = toggleFavoriteSong({
    source: track.source,
    track_id: track.track_id,
    song_mid: track.song_mid,
    name: track.title,
    artist: track.artist,
    album: track.album,
    artwork_url: track.artwork,
    duration_ms: playback.duration * 1000,
  })
  playback.isLiked = liked
  return liked
}
