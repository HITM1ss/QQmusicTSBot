<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { THEME_EVENT } from '../theme'

const canvas = ref<HTMLCanvasElement | null>(null)
const stage = ref<HTMLDivElement | null>(null)
const failed = ref(false)

const VERTEX_SHADER = `
attribute vec2 aPosition;
void main() {
  gl_Position = vec4(aPosition, 0.0, 1.0);
}
`

const FRAGMENT_SHADER = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif

uniform vec2 uResolution;
uniform float uTime;
uniform vec2 uPointer;
uniform float uDark;

float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 345.45));
  p += dot(p, p + 34.345);
  return fract(p.x * p.y);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
    u.y
  );
}

float fbm(vec2 p) {
  float value = 0.0;
  float amplitude = 0.5;
  mat2 rot = mat2(0.8, -0.6, 0.6, 0.8);
  for (int i = 0; i < 4; i++) {
    value += amplitude * vnoise(p);
    p = rot * p * 2.03 + 11.7;
    amplitude *= 0.5;
  }
  return value;
}

void main() {
  vec2 uv = gl_FragCoord.xy / uResolution.xy;
  vec2 p = (gl_FragCoord.xy - 0.5 * uResolution.xy) / uResolution.y;
  float t = uTime * 0.045;
  vec2 pointer = uPointer * 0.26;

  vec2 q = p + pointer;

  vec2 w1 = vec2(
    fbm(q * 1.12 + vec2(1.7, 0.4) + vec2(t * 0.85, -t * 0.55)),
    fbm(q * 1.12 + vec2(5.2, 2.8) + vec2(-t * 0.72, t * 0.78))
  );

  vec2 w2 = vec2(
    fbm(q * 1.85 + w1 * 2.15 + vec2(0.0, 3.1) + vec2(-t * 0.5, t * 0.42)),
    fbm(q * 1.85 + w1 * 2.15 + vec2(4.4, 1.2) + vec2(t * 0.42, -t * 0.52))
  );

  float field = fbm(q * 1.42 + w2 * 2.35 + vec2(t * 0.26, -t * 0.22));
  float detail = fbm(q * 2.7 + w2 * 1.4 + vec2(-t * 0.34, t * 0.3) + 4.0);

  float body = smoothstep(0.24, 0.78, field);
  float glow = smoothstep(0.42, 0.84, field + (detail - 0.5) * 0.36);

  float caustic = pow(max(0.0, sin(field * 14.0 + w1.x * 4.2 + t * 1.6)), 10.0);
  float causticFine = pow(max(0.0, sin(detail * 17.0 + w2.y * 4.8 - t * 1.2 + 1.7)), 14.0);
  float contours = smoothstep(0.085, 0.0, abs(fract((field + detail * 0.3) * 4.0 - t * 0.45) - 0.5));

  vec2 warmPos = (uv - vec2(0.74, 0.78)) * vec2(1.0, 1.25);
  float warmField = fbm(q * 1.18 + vec2(2.4, -1.6) + vec2(-t * 0.3, t * 0.2));
  float warm = smoothstep(0.46, 0.8, warmField) * (1.0 - smoothstep(0.12, 0.92, length(warmPos)));

  vec2 bloomPos = (uv - vec2(0.14, 0.12)) * vec2(1.0, 1.3);
  float bloomField = fbm(q * 0.92 + vec2(6.7, 9.1) + vec2(t * 0.2, t * 0.15));
  float bloom = smoothstep(0.42, 0.9, bloomField) * (1.0 - smoothstep(0.0, 1.08, length(bloomPos)));

  float grain = hash21(gl_FragCoord.xy) - 0.5;

  vec3 col;
  if (uDark > 0.5) {
    vec3 base = mix(vec3(0.014, 0.030, 0.052), vec3(0.026, 0.068, 0.101), uv.y);
    col = base;
    col += vec3(0.026, 0.118, 0.194) * body * 0.95;
    col = mix(col, vec3(0.036, 0.224, 0.292), glow * 0.58);
    col = mix(col, vec3(0.17, 0.43, 0.53), bloom * 0.36);
    col += vec3(0.24, 0.105, 0.04) * warm * 0.62;
    col += vec3(0.36, 0.82, 0.94) * caustic * 0.34;
    col += vec3(0.56, 0.94, 1.0) * causticFine * 0.26;
    col += vec3(0.3, 0.76, 0.9) * contours * 0.055;

    float vig = 1.0 - smoothstep(0.28, 1.08, length((uv - 0.5) * vec2(1.06, 1.0)));
    col *= 0.62 + 0.56 * vig;
    col += vec3(0.028, 0.064, 0.094) * (1.0 - vig);
    col += grain * 0.016;
  } else {
    vec3 base = mix(vec3(0.905, 0.958, 0.972), vec3(0.823, 0.918, 0.948), uv.y);
    col = base;
    col = mix(col, vec3(0.61, 0.855, 0.925), body * 0.66);
    col = mix(col, vec3(0.93, 0.985, 1.0), glow * 0.55);
    col = mix(col, vec3(0.56, 0.82, 0.905), bloom * 0.34);
    col = mix(col, vec3(0.985, 0.835, 0.74), warm * 0.58);
    col = mix(col, vec3(1.0, 1.0, 1.0), caustic * 0.62);
    col = mix(col, vec3(1.0, 1.0, 1.0), causticFine * 0.34);
    col = mix(col, vec3(0.7, 0.89, 0.945), contours * 0.08);

    float vig = 1.0 - smoothstep(0.36, 1.18, length((uv - 0.5) * vec2(1.0, 1.0)));
    col = mix(vec3(0.79, 0.885, 0.925), col, 0.42 + 0.58 * vig);
    col += grain * 0.01;
  }

  gl_FragColor = vec4(col, 1.0);
}
`

let gl: WebGLRenderingContext | null = null
let program: WebGLProgram | null = null
let buffer: WebGLBuffer | null = null
let resizeObserver: ResizeObserver | null = null
let rafId = 0
let lastFrame = 0
let startTime = 0
let disposed = false
let running = false
let reducedMotion = false
let darkTheme = true
let width = 1
let height = 1
let pointerTargetX = 0
let pointerTargetY = 0
let pointerX = 0
let pointerY = 0
let uniforms: {
  resolution: WebGLUniformLocation | null
  time: WebGLUniformLocation | null
  pointer: WebGLUniformLocation | null
  dark: WebGLUniformLocation | null
} = { resolution: null, time: null, pointer: null, dark: null }

const FRAME_INTERVAL = 1000 / 30

function compileShader(context: WebGLRenderingContext, type: number, source: string): WebGLShader | null {
  const shader = context.createShader(type)
  if (!shader) return null
  context.shaderSource(shader, source)
  context.compileShader(shader)
  if (!context.getShaderParameter(shader, context.COMPILE_STATUS)) {
    context.deleteShader(shader)
    return null
  }
  return shader
}

function setup() {
  const element = canvas.value
  if (!element) return false
  try {
    gl = element.getContext('webgl', {
      alpha: false,
      antialias: false,
      depth: false,
      stencil: false,
      powerPreference: 'low-power',
      preserveDrawingBuffer: false,
    }) as WebGLRenderingContext | null
  } catch {
    gl = null
  }
  if (!gl) return false

  const vertex = compileShader(gl, gl.VERTEX_SHADER, VERTEX_SHADER)
  const fragment = compileShader(gl, gl.FRAGMENT_SHADER, FRAGMENT_SHADER)
  if (!vertex || !fragment) return false

  program = gl.createProgram()
  if (!program) return false
  gl.attachShader(program, vertex)
  gl.attachShader(program, fragment)
  gl.linkProgram(program)
  gl.deleteShader(vertex)
  gl.deleteShader(fragment)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program)
    program = null
    return false
  }

  buffer = gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer)
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)

  const position = gl.getAttribLocation(program, 'aPosition')
  gl.useProgram(program)
  gl.enableVertexAttribArray(position)
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0)

  uniforms = {
    resolution: gl.getUniformLocation(program, 'uResolution'),
    time: gl.getUniformLocation(program, 'uTime'),
    pointer: gl.getUniformLocation(program, 'uPointer'),
    dark: gl.getUniformLocation(program, 'uDark'),
  }

  return true
}

function resize() {
  const element = canvas.value
  if (!element) return
  const rect = element.getBoundingClientRect()
  const cssWidth = Math.max(1, rect.width || window.innerWidth)
  const cssHeight = Math.max(1, rect.height || window.innerHeight)
  const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.15)
  const maxPixels = 1500000
  let scale = pixelRatio
  const pixels = cssWidth * cssHeight * scale * scale
  if (pixels > maxPixels) scale *= Math.sqrt(maxPixels / pixels)
  width = Math.max(1, Math.round(cssWidth * scale))
  height = Math.max(1, Math.round(cssHeight * scale))
  if (element.width !== width || element.height !== height) {
    element.width = width
    element.height = height
  }
  if (gl) gl.viewport(0, 0, width, height)
  if (reducedMotion) draw(18)
}

function draw(seconds: number) {
  if (!gl || !program || disposed) return
  gl.useProgram(program)
  gl.uniform2f(uniforms.resolution, width, height)
  gl.uniform1f(uniforms.time, seconds)
  gl.uniform2f(uniforms.pointer, pointerX, pointerY)
  gl.uniform1f(uniforms.dark, darkTheme ? 1 : 0)
  gl.drawArrays(gl.TRIANGLES, 0, 3)
}

function tick(now: number) {
  if (disposed || !running) return
  rafId = window.requestAnimationFrame(tick)
  if (now - lastFrame < FRAME_INTERVAL) return
  lastFrame = now
  if (!startTime) startTime = now
  const elapsed = (now - startTime) / 1000
  pointerX += (pointerTargetX - pointerX) * 0.045
  pointerY += (pointerTargetY - pointerY) * 0.045
  draw(elapsed + 12)
}

function start() {
  if (disposed || reducedMotion || running || document.hidden) return
  if (!gl) return
  running = true
  lastFrame = 0
  startTime = 0
  rafId = window.requestAnimationFrame(tick)
}

function stop() {
  running = false
  if (rafId) {
    window.cancelAnimationFrame(rafId)
    rafId = 0
  }
}

function handleVisibility() {
  if (document.hidden) stop()
  else if (reducedMotion) draw(18)
  else start()
}

function handlePointerMove(event: PointerEvent) {
  if (reducedMotion || event.pointerType === 'touch') return
  pointerTargetX = (event.clientX / Math.max(1, window.innerWidth) - 0.5) * 2
  pointerTargetY = (event.clientY / Math.max(1, window.innerHeight) - 0.5) * 2
}

function handleThemeChange() {
  darkTheme = document.documentElement.classList.contains('theme-dark')
  if (reducedMotion) draw(18)
}

function handleContextLost(event: Event) {
  event.preventDefault()
  stop()
  failed.value = true
}

let motionQuery: MediaQueryList | null = null

function handleMotionChange() {
  reducedMotion = motionQuery?.matches ?? false
  if (reducedMotion) {
    stop()
    draw(18)
  } else {
    start()
  }
}

onMounted(() => {
  darkTheme = document.documentElement.classList.contains('theme-dark')
  motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
  reducedMotion = motionQuery.matches
  if (motionQuery.addEventListener) motionQuery.addEventListener('change', handleMotionChange)
  else motionQuery.addListener(handleMotionChange)

  const element = canvas.value
  if (!element) return

  element.addEventListener('webglcontextlost', handleContextLost)
  const ok = setup()
  if (!ok) {
    failed.value = true
    return
  }
  resize()
  const stageElement = stage.value
  if (stageElement && typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => resize())
    resizeObserver.observe(stageElement)
  }
  window.addEventListener('resize', resize, { passive: true })
  window.addEventListener('pointermove', handlePointerMove, { passive: true })
  window.addEventListener(THEME_EVENT, handleThemeChange)
  document.addEventListener('visibilitychange', handleVisibility)

  if (reducedMotion) draw(18)
  else start()
})

onBeforeUnmount(() => {
  disposed = true
  stop()
  resizeObserver?.disconnect()
  resizeObserver = null
  const element = canvas.value
  element?.removeEventListener('webglcontextlost', handleContextLost)
  window.removeEventListener('resize', resize)
  window.removeEventListener('pointermove', handlePointerMove)
  window.removeEventListener(THEME_EVENT, handleThemeChange)
  document.removeEventListener('visibilitychange', handleVisibility)
  if (motionQuery) {
    if (motionQuery.removeEventListener) motionQuery.removeEventListener('change', handleMotionChange)
    else motionQuery.removeListener(handleMotionChange)
  }
  if (gl) {
    if (buffer) gl.deleteBuffer(buffer)
    if (program) gl.deleteProgram(program)
  }
  gl = null
  program = null
  buffer = null
})
</script>

<template>
  <div
    ref="stage"
    :class="['ambient-stage', { 'ambient-stage--fallback': failed }]"
    aria-hidden="true"
  >
    <canvas ref="canvas" class="ambient-canvas"></canvas>
    <div class="ambient-wash"></div>
    <div class="ambient-vignette"></div>
  </div>
</template>

<style scoped>
.ambient-stage {
  position: fixed;
  inset: 0;
  z-index: -1;
  overflow: hidden;
  pointer-events: none;
  background: var(--ambient-fallback, #050b13);
  isolation: isolate;
}

.ambient-canvas {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
}

.ambient-wash {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(58% 48% at 12% 0%, var(--ambient-bloom) 0%, transparent 68%),
    radial-gradient(46% 42% at 96% 88%, var(--ambient-ember) 0%, transparent 72%);
  mix-blend-mode: screen;
  opacity: 0.55;
}

.ambient-vignette {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(180deg, var(--ambient-top-veil) 0%, transparent 22%, transparent 76%, var(--ambient-bottom-veil) 100%);
}

.ambient-stage--fallback {
  background:
    radial-gradient(65% 55% at 14% 8%, var(--ambient-bloom), transparent 68%),
    radial-gradient(52% 48% at 88% 82%, var(--ambient-ember), transparent 72%),
    var(--ambient-fallback);
}

.ambient-stage--fallback .ambient-canvas {
  display: none;
}

@media (prefers-reduced-motion: reduce) {
  .ambient-wash {
    opacity: 0.4;
  }
}
</style>
