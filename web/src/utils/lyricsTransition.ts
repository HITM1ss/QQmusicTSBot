import { nextTick } from 'vue'

export type LyricsTransitionDirection = 'enter' | 'leave'

interface ViewTransitionLike {
  ready: Promise<void>
  updateCallbackDone: Promise<void>
  finished: Promise<void>
  skipTransition(): void
}

type StartViewTransition = (callback: () => Promise<void> | void) => ViewTransitionLike

interface DockGeometry {
  top: number
  left: number
  width: number
  height: number
  radius: number
  artworkRadius: number
}

const ROOT_CLASS = 'vt-lyrics'
const VAR_NAMES = [
  '--vt-dock-top',
  '--vt-dock-left',
  '--vt-dock-width',
  '--vt-dock-height',
  '--vt-dock-radius',
  '--vt-stage-width',
  '--vt-stage-height',
  '--vt-artwork-from-radius',
  '--vt-artwork-to-radius',
]

let running = false

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms))
}

function getStartViewTransition(): StartViewTransition | null {
  if (typeof document === 'undefined') return null
  const doc = document as Document & { startViewTransition?: StartViewTransition }
  return typeof doc.startViewTransition === 'function' ? doc.startViewTransition.bind(document) : null
}

function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true
}

export function isLyricsTransitionActive(): boolean {
  return running
}

export function supportsLyricsTransition(): boolean {
  return Boolean(getStartViewTransition()) && !prefersReducedMotion()
}

function setVar(name: string, value: string | null): void {
  const style = document.documentElement.style
  if (value === null) style.removeProperty(name)
  else style.setProperty(name, value)
}

function readRadius(selector: string): number | null {
  const element = document.querySelector<HTMLElement>(selector)
  if (!element) return null
  const radius = parseFloat(window.getComputedStyle(element).borderTopLeftRadius)
  return Number.isFinite(radius) && radius > 0 ? radius : null
}

function measureDock(): DockGeometry | null {
  const dock = document.querySelector<HTMLElement>('.theme-player-dock')
  if (!dock) return null
  const rect = dock.getBoundingClientRect()
  if (!rect.width || !rect.height) return null
  const root = document.documentElement
  setVar('--vt-stage-width', `${root.clientWidth}px`)
  setVar('--vt-stage-height', `${root.clientHeight}px`)
  setVar('--vt-dock-top', `${rect.top}px`)
  setVar('--vt-dock-left', `${rect.left}px`)
  setVar('--vt-dock-width', `${rect.width}px`)
  setVar('--vt-dock-height', `${rect.height}px`)
  const radius = parseFloat(window.getComputedStyle(dock).borderTopLeftRadius)
  setVar('--vt-dock-radius', `${Number.isFinite(radius) && radius > 0 ? radius : 24}px`)
  const artworkRadius = readRadius('.theme-player-dock .player-artwork')
  return {
    top: rect.top,
    left: rect.left,
    width: rect.width,
    height: rect.height,
    radius: Number.isFinite(radius) && radius > 0 ? radius : 24,
    artworkRadius: artworkRadius ?? 15,
  }
}

function measureStage(): void {
  const root = document.documentElement
  setVar('--vt-stage-width', `${root.clientWidth}px`)
  setVar('--vt-stage-height', `${root.clientHeight}px`)
}

function clearVars(): void {
  for (const name of VAR_NAMES) setVar(name, null)
}

async function waitForElement<T extends Element>(finder: () => T | null, timeout: number): Promise<T | null> {
  const start = performance.now()
  while (performance.now() - start < timeout) {
    const element = finder()
    if (element) return element
    await sleep(10)
  }
  return null
}

/** Make sure the artwork image that gets snapshotted is decoded before capture. */
async function settleSnapshot(scope: ParentNode): Promise<void> {
  const images = Array.from(scope.querySelectorAll<HTMLImageElement>('.lyrics-artwork img, .player-artwork img'))
  await Promise.all(images.map(async (img) => {
    if (!img.complete) {
      await Promise.race([
        new Promise<void>((resolve) => {
          img.addEventListener('load', () => resolve(), { once: true })
          img.addEventListener('error', () => resolve(), { once: true })
        }),
        sleep(240),
      ])
    }
    if (typeof img.decode === 'function') {
      try {
        await Promise.race([img.decode(), sleep(200)])
      } catch {
        // Broken or unfinished images still let the transition continue.
      }
    }
  }))
  await nextTick()
  // Two short macrotasks let the browser flush layout/paint state for the snapshot.
  await sleep(36)
}

/**
 * Navigate between the workspace and the lyrics page with a shared-element
 * View Transition (dock expands to the full stage, artwork/title/controls morph).
 * Falls back to a plain navigation when View Transitions or motion are unavailable.
 */
export async function runLyricsTransition(
  direction: LyricsTransitionDirection,
  navigate: () => Promise<unknown> | unknown,
): Promise<void> {
  if (running) return
  const startViewTransition = getStartViewTransition()
  if (!startViewTransition || prefersReducedMotion()) {
    running = true
    try {
      await navigate()
    } finally {
      running = false
    }
    return
  }

  running = true
  const root = document.documentElement
  const directionClass = direction === 'enter' ? 'vt-lyrics-enter' : 'vt-lyrics-leave'
  root.classList.add(ROOT_CLASS, directionClass)
  let transition: ViewTransitionLike | null = null

  try {
    transition = startViewTransition(async () => {
      if (direction === 'enter') {
        const dock = measureDock()
        measureStage()
        setVar('--vt-artwork-from-radius', `${dock?.artworkRadius ?? 15}px`)
        await navigate()
        await nextTick()
        const stage = await waitForElement(() => document.querySelector<HTMLElement>('.lyrics-stage'), 900)
        if (stage) {
          await waitForElement(() => document.querySelector<HTMLElement>('.lyrics-artwork-frame'), 320)
          const radius = readRadius('.lyrics-artwork-frame')
          setVar('--vt-artwork-to-radius', `${radius ?? 30}px`)
          await settleSnapshot(stage)
        }
      } else {
        const radius = readRadius('.lyrics-artwork-frame')
        setVar('--vt-artwork-from-radius', `${radius ?? 30}px`)
        await navigate()
        await nextTick()
        const dock = await waitForElement(() => document.querySelector<HTMLElement>('.theme-player-dock'), 900)
        if (dock) {
          const geometry = measureDock()
          setVar('--vt-artwork-to-radius', `${geometry?.artworkRadius ?? 15}px`)
          await settleSnapshot(dock)
        }
      }
    })

    await transition.updateCallbackDone.catch(() => undefined)
    await transition.finished.catch(() => undefined)
  } catch {
    try {
      transition?.skipTransition()
    } catch {
      // Ignore: the transition is only a progressive enhancement.
    }
  } finally {
    root.classList.remove(ROOT_CLASS, directionClass)
    clearVars()
    running = false
  }
}
