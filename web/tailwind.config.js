/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./preview.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['var(--font-sans)'],
        mono: ['var(--font-mono)'],
      },
      colors: {
        primary: {
          50: '#ecfbff',
          100: '#d4f6ff',
          200: '#aeeeff',
          300: '#7ee3f7',
          400: '#4ed2ec',
          500: '#26bcd9',
          600: '#1598b6',
          700: '#147a94',
          800: '#166279',
          900: '#175264',
        },
      },
      fontSize: {
        xs: ['0.8125rem', { lineHeight: '1.25rem' }],
        sm: ['0.875rem', { lineHeight: '1.4rem' }],
        base: ['0.9375rem', { lineHeight: '1.6' }],
        lg: ['1.0625rem', { lineHeight: '1.5' }],
        xl: ['1.25rem', { lineHeight: '1.35' }],
        '2xl': ['1.5rem', { lineHeight: '1.2' }],
        '3xl': ['1.875rem', { lineHeight: '1.15' }],
        '4xl': ['2.25rem', { lineHeight: '1.1' }],
        '5xl': ['3rem', { lineHeight: '1.05' }],
      },
    },
  },
  plugins: [],
}
