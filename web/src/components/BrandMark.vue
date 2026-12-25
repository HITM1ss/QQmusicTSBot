<script setup lang="ts">
withDefaults(defineProps<{ size?: number }>(), {
  size: 36,
})

const uid = `brand-${Math.random().toString(36).slice(2, 8)}`
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 48 48"
    fill="none"
    aria-hidden="true"
    class="brand-mark"
  >
    <defs>
      <linearGradient :id="`${uid}-bg`" x1="5" y1="3" x2="43" y2="45" gradientUnits="userSpaceOnUse">
        <stop stop-color="#dcfcff" />
        <stop offset="0.34" stop-color="#8be8f8" />
        <stop offset="0.7" stop-color="#3bb4d7" />
        <stop offset="1" stop-color="#14658c" />
      </linearGradient>
      <linearGradient :id="`${uid}-ring`" x1="4" y1="3" x2="44" y2="46" gradientUnits="userSpaceOnUse">
        <stop stop-color="#ffffff" stop-opacity="0.82" />
        <stop offset="0.48" stop-color="#ffffff" stop-opacity="0.16" />
        <stop offset="1" stop-color="#ffd2b2" stop-opacity="0.58" />
      </linearGradient>
      <radialGradient
        :id="`${uid}-sheen`"
        cx="0"
        cy="0"
        r="1"
        gradientUnits="userSpaceOnUse"
        gradientTransform="translate(15 10.5) rotate(52) scale(33)"
      >
        <stop stop-color="#ffffff" stop-opacity="0.88" />
        <stop offset="0.46" stop-color="#ffffff" stop-opacity="0.12" />
        <stop offset="1" stop-color="#ffffff" stop-opacity="0" />
      </radialGradient>
    </defs>

    <rect x="1.5" y="1.5" width="45" height="45" rx="15" :fill="`url(#${uid}-bg)`" />
    <rect
      x="2.25"
      y="2.25"
      width="43.5"
      height="43.5"
      rx="14.25"
      :fill="`url(#${uid}-sheen)`"
      :stroke="`url(#${uid}-ring)`"
      stroke-width="1.5"
    />

    <path
      d="M10.4 29.2C14.5 20.9 18.1 19.8 22 24.3C26.4 29.4 30.6 30.2 37.6 21.9"
      stroke="white"
      stroke-width="2.8"
      stroke-linecap="round"
      stroke-opacity="0.96"
    />
    <path
      d="M12.4 19.4C16.8 23.7 20.2 23.6 23.8 19.2C27.3 15 31.7 15 36 20.1"
      stroke="white"
      stroke-width="1.8"
      stroke-linecap="round"
      stroke-opacity="0.42"
    />
    <path
      d="M11.6 36.4C17.1 38.6 22.4 38.5 27.4 36.2C30.6 34.7 33.9 34.6 37.2 35.7"
      stroke="#062236"
      stroke-width="1.4"
      stroke-linecap="round"
      stroke-opacity="0.2"
    />

    <circle cx="35.4" cy="12.2" r="2.5" fill="#ffe4cf" fill-opacity="0.95" />
    <circle cx="35.4" cy="12.2" r="4.4" stroke="#ffe4cf" stroke-opacity="0.34" stroke-width="1" />
  </svg>
</template>
