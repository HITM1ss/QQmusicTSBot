<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { THEME_EVENT } from '../theme'
import { appConfig, DEFAULT_STYLE_CONFIG, STYLE_CHANGED_EVENT } from '../appConfig'

const props = withDefaults(defineProps<{
  enabled?: boolean
  speed?: number
}>(), {
  enabled: true,
  speed: 100,
})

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
uniform float uDark;

uniform vec3 uBgDark;
uniform vec3 uBgLight;
uniform vec3 uPrimary;
uniform vec3 uGlow;
uniform vec3 uWarm;

uniform float uFlow;
uniform float uScale;
uniform float uDetail;
uniform float uCaustic;
uniform float uGlowAmt;
uniform float uGrain;
uniform float uVignette;

uniform float uHue;
uniform float uSat;
uniform float uBright;
uniform float uContrast;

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
  float persistence = mix(0.28, 0.62, uDetail);
  mat2 rot = mat2(0.8, -0.6, 0.6, 0.8);
  for (int i = 0; i < 5; i++) {
    value += amplitude * vnoise(p);
    p = rot * p * 2.03 + 11.7;
    amplitude *= persistence;
  }
  return value;
}

vec3 grade(vec3 col) {
  float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(vec3(luma), col, uSat);
  col = (col - 0.5) * uContrast + 0.5;
  col *= uBright;
  float c = cos(uHue);
  float s = sin(uHue);
  mat3 hueMat = mat3(
    0.213 + c * 0.787 - s * 0.213, 0.213 - c * 0.213 + s * 0.143, 0.213 - c * 0.213 - s * 0.787,
    0.715 - c * 0.715 - s * 0.715, 0.715 + c * 0.285 + s * 0.140, 0.715 - c * 0.715 + s * 0.715,
    0.072 - c * 0.072 + s * 0.928, 0.072 - c * 0.072 - s * 0.283, 0.072 + c * 0.928 + s * 0.072
  );
  col = hueMat * col;
  return clamp(col, 0.0, 1.0);
}

void main() {
  vec2 uv = gl_FragCoord.xy / uResolution.xy;
  vec2 p = (gl_FragCoord.xy - 0.5 * uResolution.xy) / uResolution.y;

  float flow = uFlow;
  float scale = uScale;
  float t = uTime * 0.045;
  float drift = 0.25 + 0.75 * flow;
  vec2 q = p * scale;

  vec2 w1 = vec2(
    fbm(q * 1.12 + vec2(1.7, 0.4) + vec2(t * 0.85, -t * 0.55) * drift),
    fbm(q * 1.12 + vec2(5.2, 2.8) + vec2(-t * 0.72, t * 0.78) * drift)
  );

  vec2 w2 = vec2(
    fbm(q * 1.85 + w1 * 2.15 * flow + vec2(0.0, 3.1) + vec2(-t * 0.5, t * 0.42) * drift),
    fbm(q * 1.85 + w1 * 2.15 * flow + vec2(4.4, 1.2) + vec2(t * 0.42, -t * 0.52) * drift)
  );

  float field = fbm(q * 1.42 + w2 * 2.35 * flow + vec2(t * 0.26, -t * 0.22) * drift);
  float detail = fbm(q * 2.7 + w2 * 1.4 * flow + vec2(-t * 0.34, t * 0.3) * drift + 4.0);

  float body = smoothstep(0.24, 0.78, field);
  float glow = smoothstep(0.42, 0.84, field + (detail - 0.5) * 0.36 * (0.4 + 0.6 * uDetail));

  float caustic = pow(max(0.0, sin(field * 14.0 + w1.x * 4.2 + t * 1.6)), 10.0);
  float causticFine = pow(max(0.0, sin(detail * 17.0 + w2.y * 4.8 - t * 1.2 + 1.7)), 14.0);
  float contours = smoothstep(0.085, 0.0, abs(fract((field + detail * 0.3) * 4.0 - t * 0.45) - 0.5));

  vec2 warmPos = (uv - vec2(0.74, 0.78)) * vec2(1.0, 1.25);
  float warmField = fbm(q * 1.18 + vec2(2.4, -1.6) + vec2(-t * 0.3, t * 0.2) * drift);
  float warm = smoothstep(0.46, 0.8, warmField) * (1.0 - smoothstep(0.12, 0.92, length(warmPos)));

  vec2 bloomPos = (uv - vec2(0.14, 0.12)) * vec2(1.0, 1.3);
  float bloomField = fbm(q * 0.92 + vec2(6.7, 9.1) + vec2(t * 0.2, t * 0.15) * drift);
  float bloom = smoothstep(0.42, 0.9, bloomField) * (1.0 - smoothstep(0.0, 1.08, length(bloomPos)));

  float grain = hash21(gl_FragCoord.xy) - 0.5;

  vec3 col;
  if (uDark > 0.5) {
    vec3 base = mix(uBgDark, mix(uBgDark, uPrimary, 0.12), uv.y);
    col = base;
    col += mix(uBgDark, uPrimary, 0.55) * body * 0.75 * uGlowAmt;
    col = mix(col, uPrimary * 0.5, clamp(glow * 0.58 * uGlowAmt, 0.0, 1.0));
    col = mix(col, uGlow * 0.55, clamp(bloom * 0.36 * uGlowAmt, 0.0, 1.0));
    col += uWarm * warm * 0.28 * uGlowAmt;
    col += mix(uGlow, vec3(1.0), 0.15) * caustic * 0.34 * uCaustic * (0.35 + 0.65 * min(uGlowAmt, 1.5));
    col += mix(uGlow, vec3(1.0), 0.6) * causticFine * 0.26 * uCaustic * (0.35 + 0.65 * min(uGlowAmt, 1.5));
    col += uGlow * contours * 0.06;

    float vig = 1.0 - smoothstep(0.28, 1.08, length((uv - 0.5) * vec2(1.06, 1.0)));
    float vigAmt = uVignette;
    col *= (1.0 - 0.38 * vigAmt) + 0.56 * vigAmt * vig;
    col += mix(uBgDark, uPrimary, 0.1) * (1.0 - vig) * vigAmt;
    col += grain * 0.016 * uGrain;
  } else {
    vec3 base = mix(uBgLight, mix(uBgLight, uPrimary, 0.14), uv.y);
    col = base;
    col = mix(col, mix(uPrimary, uBgLight, 0.55), clamp(body * 0.66 * (0.4 + 0.6 * uGlowAmt), 0.0, 1.0));
    col = mix(col, mix(uGlow, vec3(1.0), 0.72), clamp(glow * 0.55 * uGlowAmt, 0.0, 1.0));
    col = mix(col, mix(uPrimary, uGlow, 0.6), clamp(bloom * 0.34 * uGlowAmt, 0.0, 1.0));
    col = mix(col, mix(uWarm, vec3(1.0), 0.55), clamp(warm * 0.58 * uGlowAmt, 0.0, 1.0));
    col = mix(col, vec3(1.0), clamp(caustic * 0.62 * uCaustic, 0.0, 1.0));
    col = mix(col, vec3(1.0), clamp(causticFine * 0.34 * uCaustic, 0.0, 1.0));
    col = mix(col, mix(uPrimary, uBgLight, 0.55), contours * 0.08);

    float vig = 1.0 - smoothstep(0.36, 1.18, length((uv - 0.5) * vec2(1.0, 1.0)));
    float vigAmt = uVignette;
    col = mix(mix(col, mix(uBgLight, uPrimary, 0.25), clamp(0.58 * vigAmt, 0.0, 0.9)), col, vig);
    col += grain * 0.01 * uGrain;
  }

  col = grade(col);
  gl_FragColor = vec4(col, 1.0);
}
`

let gl: WebGLRenderingContext | null = null
let program: WebGLProgram | null = null
let buffer: WebGLBuffer | null = null
let resizeObserver: ResizeObserver | null = null
let rafId = 0
let lastFrame = 0
let elapsed = 0
let disposed = false
let running = false
let reducedMotion = false
let darkTheme = true
let width = 1
let height = 1
let speedMultiplier = 1

interface Uniforms {
  resolution: WebGLUniformLocation | null
  time: WebGLUniformLocation | null
  dark: WebGLUniformLocation | null
  bgDark: WebGLUniformLocation | null
  bgLight: WebGLUniformLocation | null
  primary: WebGLUniformLocation | null
  glow: WebGLUniformLocation | null
  warm: WebGLUniformLocation | null
  flow: WebGLUniformLocation | null
  scale: WebGLUniformLocation | null
  detail: WebGLUniformLocation | null
  caustic: WebGLUniformLocation | null
  glowAmt: WebGLUniformLocation | null
  grain: WebGLUniformLocation | null
  vignette: WebGLUniformLocation | null
  hue: WebGLUniformLocation | null
  sat: WebGLUniformLocation | null
  bright: WebGLUniformLocation | null
  contrast: WebGLUniformLocation | null
}

const uniforms: Uniforms = {
  resolution: null, time: null, dark: null,
  bgDark: null, bgLight: null, primary: null, glow: null, warm: null,
  flow: null, scale: null, detail: null, caustic: null, glowAmt: null, grain: null, vignette: null,
  hue: null, sat: null, bright: null, contrast: null,
}

const FRAME_INTERVAL = 1000 / 30

function hexToRgb(hex: string): [number, number, number] {
  const value = String(hex || '').replace('#', '')
  if (!/^[0-9a-fA-F]{6}$/.test(value)) return [0, 0, 0]
  return [
    parseInt(value.slice(0, 2), 16) / 255,
    parseInt(value.slice(2, 4), 16) / 255,
    parseInt(value.slice(4, 6), 16) / 255,
  ]
}

function styleParams() {
  const s = appConfig.style || DEFAULT_STYLE_CONFIG
  return {
    bgDark: hexToRgb(s.shaderBgDark),
    bgLight: hexToRgb(s.shaderBgLight),
    primary: hexToRgb(s.shaderColorPrimary),
    glow: hexToRgb(s.shaderColorGlow),
    warm: hexToRgb(s.shaderColorWarm),
    flow: Math.max(0, Math.min(2, (s.shaderFlow ?? 100) / 100)),
    scale: Math.max(0.5, Math.min(2, (s.shaderScale ?? 100) / 100)),
    detail: Math.max(0, Math.min(1, (s.shaderDetail ?? 75) / 100)),
    caustic: Math.max(0, Math.min(2, (s.shaderCaustic ?? 100) / 100)),
    glowAmt: Math.max(0, Math.min(2, (s.shaderGlow ?? 100) / 100)),
    grain: Math.max(0, Math.min(1, (s.shaderGrain ?? 100) / 100)),
    vignette: Math.max(0, Math.min(1.5, (s.shaderVignette ?? 100) / 100)),
    hue: ((s.shaderHue ?? 0) * Math.PI) / 180,
    sat: Math.max(0, Math.min(2, (s.shaderSaturation ?? 100) / 100)),
    bright: Math.max(0.5, Math.min(1.5, (s.shaderBrightness ?? 100) / 100)),
    contrast: Math.max(0.5, Math.min(1.5, (s.shaderContrast ?? 100) / 100)),
  }
}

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

  uniforms.resolution = gl.getUniformLocation(program, 'uResolution')
  uniforms.time = gl.getUniformLocation(program, 'uTime')
  uniforms.dark = gl.getUniformLocation(program, 'uDark')
  uniforms.bgDark = gl.getUniformLocation(program, 'uBgDark')
  uniforms.bgLight = gl.getUniformLocation(program, 'uBgLight')
  uniforms.primary = gl.getUniformLocation(program, 'uPrimary')
  uniforms.glow = gl.getUniformLocation(program, 'uGlow')
  uniforms.warm = gl.getUniformLocation(program, 'uWarm')
  uniforms.flow = gl.getUniformLocation(program, 'uFlow')
  uniforms.scale = gl.getUniformLocation(program, 'uScale')
  uniforms.detail = gl.getUniformLocation(program, 'uDetail')
  uniforms.caustic = gl.getUniformLocation(program, 'uCaustic')
  uniforms.glowAmt = gl.getUniformLocation(program, 'uGlowAmt')
  uniforms.grain = gl.getUniformLocation(program, 'uGrain')
  uniforms.vignette = gl.getUniformLocation(program, 'uVignette')
  uniforms.hue = gl.getUniformLocation(program, 'uHue')
  uniforms.sat = gl.getUniformLocation(program, 'uSat')
  uniforms.bright = gl.getUniformLocation(program, 'uBright')
  uniforms.contrast = gl.getUniformLocation(program, 'uContrast')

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
  if (!running) draw(elapsed + 12)
}

function draw(seconds: number) {
  if (!gl || !program || disposed) return
  const p = styleParams()
  gl.useProgram(program)
  gl.uniform2f(uniforms.resolution, width, height)
  gl.uniform1f(uniforms.time, seconds)
  gl.uniform1f(uniforms.dark, darkTheme ? 1 : 0)
  gl.uniform3fv(uniforms.bgDark, p.bgDark)
  gl.uniform3fv(uniforms.bgLight, p.bgLight)
  gl.uniform3fv(uniforms.primary, p.primary)
  gl.uniform3fv(uniforms.glow, p.glow)
  gl.uniform3fv(uniforms.warm, p.warm)
  gl.uniform1f(uniforms.flow, p.flow)
  gl.uniform1f(uniforms.scale, p.scale)
  gl.uniform1f(uniforms.detail, p.detail)
  gl.uniform1f(uniforms.caustic, p.caustic)
  gl.uniform1f(uniforms.glowAmt, p.glowAmt)
  gl.uniform1f(uniforms.grain, p.grain)
  gl.uniform1f(uniforms.vignette, p.vignette)
  gl.uniform1f(uniforms.hue, p.hue)
  gl.uniform1f(uniforms.sat, p.sat)
  gl.uniform1f(uniforms.bright, p.bright)
  gl.uniform1f(uniforms.contrast, p.contrast)
  gl.drawArrays(gl.TRIANGLES, 0, 3)
}

function tick(now: number) {
  if (!running || disposed) return
  rafId = window.requestAnimationFrame(tick)
  if (now - lastFrame < FRAME_INTERVAL) return
  const delta = lastFrame ? Math.min(now - lastFrame, 250) : 0
  lastFrame = now
  elapsed += (delta / 1000) * speedMultiplier
  draw(elapsed + 12)
}

function start() {
  if (disposed || reducedMotion || running || document.hidden || !props.enabled || speedMultiplier <= 0) return
  if (!gl) return
  running = true
  lastFrame = 0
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
  else start()
}

function handleThemeChange() {
  darkTheme = document.documentElement.classList.contains('theme-dark')
  if (!running) draw(elapsed + 12)
}

function handleStyleChange() {
  if (!running) draw(elapsed + 12)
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
    draw(elapsed + 12)
  } else {
    start()
  }
}

watch(() => props.speed, value => {
  speedMultiplier = Math.max(0, Math.min(4, Number(value ?? 100) / 100))
  if (speedMultiplier <= 0) {
    stop()
    draw(elapsed + 12)
  } else {
    start()
  }
})

watch(() => props.enabled, enabled => {
  if (enabled) start()
  else stop()
})

onMounted(() => {
  speedMultiplier = Math.max(0, Math.min(4, Number(props.speed ?? 100) / 100))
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
  window.addEventListener(THEME_EVENT, handleThemeChange)
  window.addEventListener(STYLE_CHANGED_EVENT, handleStyleChange)
  document.addEventListener('visibilitychange', handleVisibility)

  start()
})

onBeforeUnmount(() => {
  disposed = true
  stop()
  resizeObserver?.disconnect()
  resizeObserver = null
  const element = canvas.value
  element?.removeEventListener('webglcontextlost', handleContextLost)
  window.removeEventListener('resize', resize)
  window.removeEventListener(THEME_EVENT, handleThemeChange)
  window.removeEventListener(STYLE_CHANGED_EVENT, handleStyleChange)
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
    :class="['ambient-stage', { 'ambient-stage--fallback': failed, 'ambient-stage--off': !enabled }]"
    aria-hidden="true"
  >
    <canvas ref="canvas" class="ambient-canvas"></canvas>
    <div class="ambient-grid"></div>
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

.ambient-stage--off .ambient-canvas {
  display: none;
}

.ambient-stage--off .ambient-wash {
  opacity: 0.32;
}

.ambient-canvas {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
}

/* Blueprint grid from the reference liquid-glass page: gives the glass
   something structured to refract, and keeps the edges of panels readable.
   Size and visibility are driven by the appearance settings tokens. */
.ambient-grid {
  position: absolute;
  inset: 0;
  display: var(--grid-display, block);
  background-image:
    linear-gradient(0deg, transparent 24%, var(--grid-line, rgba(160, 214, 255, 0.05)) 25%, var(--grid-line, rgba(160, 214, 255, 0.05)) 26%, transparent 27%, transparent 74%, var(--grid-line, rgba(160, 214, 255, 0.05)) 75%, var(--grid-line, rgba(160, 214, 255, 0.05)) 76%, transparent 77%, transparent),
    linear-gradient(90deg, transparent 24%, var(--grid-line, rgba(160, 214, 255, 0.05)) 25%, var(--grid-line, rgba(160, 214, 255, 0.05)) 26%, transparent 27%, transparent 74%, var(--grid-line, rgba(160, 214, 255, 0.05)) 75%, var(--grid-line, rgba(160, 214, 255, 0.05)) 76%, transparent 77%, transparent);
  background-size: var(--grid-size, 55px) var(--grid-size, 55px);
  pointer-events: none;
}

.ambient-stage--fallback .ambient-grid {
  opacity: 0.9;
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
