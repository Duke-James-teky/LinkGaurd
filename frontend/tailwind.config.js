/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        // Surface ramp. Values come from the dark-only CSS variables in
        // src/index.css, so components share one vocabulary.
        ink: {
          950: 'rgb(var(--ink-950) / <alpha-value>)',
          900: 'rgb(var(--ink-900) / <alpha-value>)',
          850: 'rgb(var(--ink-850) / <alpha-value>)',
          800: 'rgb(var(--ink-800) / <alpha-value>)',
          700: 'rgb(var(--ink-700) / <alpha-value>)',
          600: 'rgb(var(--ink-600) / <alpha-value>)',
        },
        // Translucent fills used for cards, rows and hover states.
        tint: {
          weak: 'var(--fill-weak)',
          DEFAULT: 'var(--fill)',
          strong: 'var(--fill-strong)',
        },
        // Strongest readable text (titles on surfaces).
        strong: 'var(--strong)',
        // Explicit semantic text roles for shared components and new screens.
        fg: {
          strong: 'var(--strong)',
          body: 'rgb(var(--slate-300))',
          secondary: 'rgb(var(--slate-400))',
          muted: 'rgb(var(--slate-500))',
        },
        // Text placed on a saturated accent button (always dark ink).
        onaccent: '#04121b',
        signal: {
          50: '#ecfeff',
          100: '#cffafe',
          200: '#a5f3fc',
          300: '#67e8f9',
          400: '#22d3ee',
          500: '#06b6d4',
          600: '#0891b2',
          700: '#0e7490',
          blue: '#0ea5e9',
          cyan: '#22d3ee',
          mint: '#2dd4bf',
          violet: '#2dd4bf',
        },
        mint: {
          50: '#f0fdfa',
          100: '#ccfbf1',
          200: '#99f6e4',
          300: '#5eead4',
          400: '#2dd4bf',
          500: '#14b8a6',
          600: '#0d9488',
          700: '#0f766e',
        },
        navy: {
          50: '#eef4fb',
          100: '#d8e5f4',
          200: '#b3cbe8',
          300: '#82a9d6',
          400: '#4f82be',
          500: '#2d64a2',
          600: '#1e4d85',
          700: '#143a67',
          800: '#0b2545',
          900: '#071a33',
          950: '#020814',
        },
        accent: {
          50: 'rgba(34, 211, 238, 0.08)',
          100: 'rgba(34, 211, 238, 0.16)',
          200: 'rgba(34, 211, 238, 0.30)',
          300: '#67e8f9',
          400: '#22d3ee',
          500: '#06b6d4',
          600: '#0891b2',
          700: '#0e7490',
          800: '#155e75',
          900: '#164e63',
        },
        // Compatibility text classes use deliberate role aliases (strong/body/secondary/muted).
        // New shared components can use fg-* semantic utilities instead of legacy slate numbers.
        slate: {
          100: 'rgb(var(--slate-100) / <alpha-value>)',
          200: 'rgb(var(--slate-200) / <alpha-value>)',
          300: 'rgb(var(--slate-300) / <alpha-value>)',
          400: 'rgb(var(--slate-400) / <alpha-value>)',
          500: 'rgb(var(--slate-500) / <alpha-value>)',
          600: 'rgb(var(--slate-600) / <alpha-value>)',
          700: 'rgb(var(--slate-700) / <alpha-value>)',
          800: 'rgb(var(--slate-800) / <alpha-value>)',
        },
        // ~3:1 against ink-950 and against the brightest glass-card fill, so
        // form controls and panel edges stay identifiable without a glow.
        edge: 'rgb(var(--edge) / <alpha-value>)',
        // Invalid-field border: light red that out-contrasts edge by the same
        // margin the accent hover/focus states use (3.73:1), so an error field
        // reads stronger than an idle one while staying clearly red.
        danger: 'var(--danger)',
        // Internal rules: table rows, modal headers, list dividers.
        line: 'var(--line)',
        red: {
          50: 'rgba(248, 113, 113, 0.10)',
          100: 'rgba(248, 113, 113, 0.16)',
          200: 'rgba(248, 113, 113, 0.30)',
          700: '#fca5a5',
          800: '#fecaca',
          900: '#fee2e2',
        },
        emerald: {
          50: 'rgba(52, 211, 153, 0.10)',
          100: 'rgba(52, 211, 153, 0.16)',
          200: 'rgba(52, 211, 153, 0.30)',
          700: '#6ee7b7',
          800: '#a7f3d0',
          900: '#d1fae5',
        },
        green: {
          50: 'rgba(52, 211, 153, 0.10)',
          100: 'rgba(52, 211, 153, 0.16)',
          200: 'rgba(52, 211, 153, 0.30)',
          700: '#6ee7b7',
          800: '#a7f3d0',
          900: '#d1fae5',
        },
        amber: {
          50: 'rgba(251, 191, 36, 0.10)',
          100: 'rgba(251, 191, 36, 0.16)',
          200: 'rgba(251, 191, 36, 0.30)',
          700: '#fcd34d',
          800: '#fde68a',
          900: '#fef3c7',
        },
        orange: {
          50: 'rgba(251, 146, 60, 0.10)',
          100: 'rgba(251, 146, 60, 0.16)',
          200: 'rgba(251, 146, 60, 0.30)',
          700: '#fdba74',
          800: '#fed7aa',
          900: '#ffedd5',
        },
        sky: {
          50: 'rgba(56, 189, 248, 0.10)',
          100: 'rgba(56, 189, 248, 0.16)',
          200: 'rgba(56, 189, 248, 0.30)',
          700: '#7dd3fc',
          800: '#bae6fd',
          900: '#e0f2fe',
        },
      },
      // One typography system for the whole product: the native system interface
      // font on every platform. `display` is kept as an alias so existing classes
      // do not create a second typeface.
      fontFamily: {
        sans: [
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          'Segoe UI',
          'sans-serif',
        ],
        display: [
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          'Segoe UI',
          'sans-serif',
        ],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
      // Readable, rhythmic scale. Body and UI text sit at 15px rather than 14px,
      // with generous leading for long paragraphs.
      fontSize: {
        '2xs': ['0.6875rem', { lineHeight: '1.05rem', letterSpacing: '0.04em' }],
        xs: ['0.75rem', { lineHeight: '1.15rem' }],
        sm: ['0.9375rem', { lineHeight: '1.5rem' }],
        base: ['1rem', { lineHeight: '1.7rem' }],
        lg: ['1.0625rem', { lineHeight: '1.7rem' }],
        xl: ['1.25rem', { lineHeight: '1.8rem', letterSpacing: '-0.01em' }],
        '2xl': ['1.5rem', { lineHeight: '2rem', letterSpacing: '-0.014em' }],
        '3xl': ['1.875rem', { lineHeight: '2.35rem', letterSpacing: '-0.018em' }],
        '4xl': ['2.25rem', { lineHeight: '2.65rem', letterSpacing: '-0.022em' }],
        '5xl': ['3rem', { lineHeight: '3.3rem', letterSpacing: '-0.026em' }],
      },
      boxShadow: {
        card: 'var(--shadow-card)',
        panel: 'var(--shadow-panel)',
        glow: '0 0 34px -8px rgba(34,211,238,0.55), 0 0 90px -30px rgba(59,130,246,0.5)',
        'glow-sm': '0 0 22px -8px rgba(34,211,238,0.6)',
        'glow-mint': '0 0 28px -10px rgba(52,245,197,0.55)',
        'inner-glow': 'inset 0 1px 0 rgba(255,255,255,0.07)',
      },
      keyframes: {
        'fade-up': {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        'page-in': {
          '0%': { opacity: '0', transform: 'translateY(8px) scale(0.998)' },
          '100%': { opacity: '1', transform: 'translateY(0) scale(1)' },
        },
        'pulse-ring': {
          '0%': { transform: 'scale(0.9)', opacity: '0.55' },
          '70%': { transform: 'scale(1.35)', opacity: '0' },
          '100%': { opacity: '0' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-14px)' },
        },
        drift: {
          '0%': { transform: 'translate3d(0,0,0)', opacity: '0' },
          '15%': { opacity: '0.7' },
          '85%': { opacity: '0.4' },
          '100%': { transform: 'translate3d(24px,-90px,0)', opacity: '0' },
        },
        scan: {
          '0%': { transform: 'translateY(-110%)', opacity: '0' },
          '12%': { opacity: '1' },
          '88%': { opacity: '1' },
          '100%': { transform: 'translateY(110%)', opacity: '0' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        'spin-slow': {
          from: { transform: 'rotate(0deg)' },
          to: { transform: 'rotate(360deg)' },
        },
        'spin-reverse': {
          from: { transform: 'rotate(360deg)' },
          to: { transform: 'rotate(0deg)' },
        },
        'pulse-soft': {
          '0%, 100%': { opacity: '0.45' },
          '50%': { opacity: '1' },
        },
        'gradient-pan': {
          '0%, 100%': { backgroundPosition: '0% 50%' },
          '50%': { backgroundPosition: '100% 50%' },
        },
        'sweep': {
          '0%': { transform: 'translateX(-120%)' },
          '100%': { transform: 'translateX(120%)' },
        },
        'ping-slow': {
          '0%': { transform: 'scale(0.8)', opacity: '0.6' },
          '80%, 100%': { transform: 'scale(2.2)', opacity: '0' },
        },
      },
      animation: {
        'fade-up': 'fade-up 0.45s cubic-bezier(0.16, 1, 0.3, 1) both',
        'page-in': 'page-in 0.5s cubic-bezier(0.16, 1, 0.3, 1) both',
        'pulse-ring': 'pulse-ring 2.4s cubic-bezier(0.24, 0, 0.38, 1) infinite',
        float: 'float 7s ease-in-out infinite',
        drift: 'drift 12s linear infinite',
        scan: 'scan 2.6s cubic-bezier(0.4, 0, 0.2, 1) infinite',
        shimmer: 'shimmer 2.4s linear infinite',
        'spin-slow': 'spin-slow 48s linear infinite',
        'spin-reverse': 'spin-reverse 64s linear infinite',
        'pulse-soft': 'pulse-soft 3.5s ease-in-out infinite',
        'gradient-pan': 'gradient-pan 8s ease infinite',
        sweep: 'sweep 2.2s ease-in-out infinite',
        'ping-slow': 'ping-slow 2.8s cubic-bezier(0, 0, 0.2, 1) infinite',
      },
    },
  },
  plugins: [],
}
