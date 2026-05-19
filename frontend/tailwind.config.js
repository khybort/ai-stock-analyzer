/** @type {import('tailwindcss').Config} */

// Tailwind reads CSS custom properties from src/design-system/tokens/*.
// No hex literals here — all colors and dimensions go through tokens.
// Components consume Tailwind classes like `bg-surface`, `text-on-surface`,
// `text-headline-lg`, `p-comfortable-padding` — which resolve to var(--*).

const tokenColor = (name) => `var(--color-${name})`;

module.exports = {
  darkMode: 'class',
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/presentation/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/presentation/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/presentation/layouts/**/*.{js,ts,jsx,tsx,mdx}',
    './src/design-system/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Core surfaces
        background: tokenColor('background'),
        surface: tokenColor('surface'),
        'surface-dim': tokenColor('surface-dim'),
        'surface-bright': tokenColor('surface-bright'),
        'surface-tint': tokenColor('surface-tint'),
        'surface-variant': tokenColor('surface-variant'),
        'surface-container-lowest': tokenColor('surface-container-lowest'),
        'surface-container-low': tokenColor('surface-container-low'),
        'surface-container': tokenColor('surface-container'),
        'surface-container-high': tokenColor('surface-container-high'),
        'surface-container-highest': tokenColor('surface-container-highest'),

        // Primary — DEFAULT is the token; numeric scale kept temporarily so
        // existing pre-migration components don't break. Remove after Phase F.
        primary: {
          DEFAULT: tokenColor('primary'),
          50: '#f0f9ff',
          100: '#e0f2fe',
          200: '#bae6fd',
          300: '#7dd3fc',
          400: '#38bdf8',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
          800: '#075985',
          900: '#0c4a6e',
        },
        'primary-container': tokenColor('primary-container'),
        'primary-fixed': tokenColor('primary-fixed'),
        'primary-fixed-dim': tokenColor('primary-fixed-dim'),
        'on-primary': tokenColor('on-primary'),
        'on-primary-container': tokenColor('on-primary-container'),
        'on-primary-fixed': tokenColor('on-primary-fixed'),
        'on-primary-fixed-variant': tokenColor('on-primary-fixed-variant'),

        // Secondary
        secondary: tokenColor('secondary'),
        'secondary-container': tokenColor('secondary-container'),
        'secondary-fixed': tokenColor('secondary-fixed'),
        'secondary-fixed-dim': tokenColor('secondary-fixed-dim'),
        'on-secondary': tokenColor('on-secondary'),
        'on-secondary-container': tokenColor('on-secondary-container'),
        'on-secondary-fixed': tokenColor('on-secondary-fixed'),
        'on-secondary-fixed-variant': tokenColor('on-secondary-fixed-variant'),

        // Tertiary
        tertiary: tokenColor('tertiary'),
        'tertiary-container': tokenColor('tertiary-container'),
        'tertiary-fixed': tokenColor('tertiary-fixed'),
        'tertiary-fixed-dim': tokenColor('tertiary-fixed-dim'),
        'on-tertiary': tokenColor('on-tertiary'),
        'on-tertiary-container': tokenColor('on-tertiary-container'),
        'on-tertiary-fixed': tokenColor('on-tertiary-fixed'),
        'on-tertiary-fixed-variant': tokenColor('on-tertiary-fixed-variant'),

        // Text on surfaces
        'on-surface': tokenColor('on-surface'),
        'on-surface-variant': tokenColor('on-surface-variant'),
        'on-background': tokenColor('on-background'),

        // Lines / outlines
        outline: tokenColor('outline'),
        'outline-variant': tokenColor('outline-variant'),
        border: tokenColor('outline-variant'),

        // States
        error: tokenColor('error'),
        'error-container': tokenColor('error-container'),
        'on-error': tokenColor('on-error'),
        'on-error-container': tokenColor('on-error-container'),

        // Inverse
        'inverse-surface': tokenColor('inverse-surface'),
        'inverse-on-surface': tokenColor('inverse-on-surface'),
        'inverse-primary': tokenColor('inverse-primary'),

        // Finance + AI
        'ai-accent': tokenColor('ai-accent'),
        'price-up': tokenColor('price-up'),
        'price-down': tokenColor('price-down'),
        'price-flat': tokenColor('price-flat'),
        buy: tokenColor('buy'),
        'strong-buy': tokenColor('strong-buy'),
        sell: tokenColor('sell'),
        'strong-sell': tokenColor('strong-sell'),
        hold: tokenColor('hold'),
        'confidence-low': tokenColor('confidence-low'),
        'confidence-mid': tokenColor('confidence-mid'),
        'confidence-high': tokenColor('confidence-high'),

        // Mesh + glass
        'mesh-indigo': tokenColor('mesh-indigo'),
        'mesh-lavender': tokenColor('mesh-lavender'),
        'glass-border': tokenColor('glass-border'),
        'glass-bg': tokenColor('glass-bg'),

        // Legacy aliases kept temporarily so old components don't crash
        // during the migration. Remove after Phase F completes.
        foreground: tokenColor('on-surface'),
        success: {
          DEFAULT: tokenColor('price-up'),
          50: '#f0fdf4',
          100: '#dcfce7',
          200: '#bbf7d0',
          300: '#86efac',
          400: '#4ade80',
          500: '#22c55e',
          600: '#16a34a',
          700: '#15803d',
          800: '#166534',
          900: '#14532d',
        },
        danger: {
          DEFAULT: tokenColor('error'),
          50: '#fef2f2',
          100: '#fee2e2',
          200: '#fecaca',
          300: '#fca5a5',
          400: '#f87171',
          500: '#ef4444',
          600: '#dc2626',
          700: '#b91c1c',
          800: '#991b1b',
          900: '#7f1d1d',
        },
      },

      borderRadius: {
        DEFAULT: 'var(--radius-default)',
        lg: 'var(--radius-lg)',
        xl: 'var(--radius-xl)',
        '2xl': 'var(--radius-2xl)',
        full: 'var(--radius-full)',
      },

      spacing: {
        unit: 'var(--space-unit)',
        xs: 'var(--space-xs)',
        base: 'var(--space-base)',
        sm: 'var(--space-sm)',
        md: 'var(--space-md)',
        lg: 'var(--space-lg)',
        xl: 'var(--space-xl)',
        gutter: 'var(--space-gutter)',
        'gutter-md': 'var(--space-gutter)',
        'compact-padding': 'var(--space-compact-padding)',
        'comfortable-padding': 'var(--space-comfortable-padding)',
        'margin-mobile': 'var(--space-margin-mobile)',
        'margin-desktop': 'var(--space-margin-desktop)',
        'margin-lg': 'var(--space-lg)',
      },

      maxWidth: {
        'container-max': 'var(--container-max)',
      },

      fontFamily: {
        sans: ['var(--font-sans)'],
        mono: ['var(--font-mono)'],
      },

      fontSize: {
        'display-lg': [
          'var(--text-display-lg)',
          {
            lineHeight: 'var(--text-display-lg-lh)',
            fontWeight: 'var(--text-display-lg-weight)',
            letterSpacing: 'var(--text-display-lg-tracking)',
          },
        ],
        'headline-2xl': [
          'var(--text-headline-2xl)',
          {
            lineHeight: 'var(--text-headline-2xl-lh)',
            fontWeight: 'var(--text-headline-2xl-weight)',
            letterSpacing: 'var(--text-headline-2xl-tracking)',
          },
        ],
        'headline-lg': [
          'var(--text-headline-lg)',
          {
            lineHeight: 'var(--text-headline-lg-lh)',
            fontWeight: 'var(--text-headline-lg-weight)',
            letterSpacing: 'var(--text-headline-lg-tracking)',
          },
        ],
        'headline-md': [
          'var(--text-headline-md)',
          {
            lineHeight: 'var(--text-headline-md-lh)',
            fontWeight: 'var(--text-headline-md-weight)',
          },
        ],
        'headline-sm': [
          'var(--text-headline-sm)',
          {
            lineHeight: 'var(--text-headline-sm-lh)',
            fontWeight: 'var(--text-headline-sm-weight)',
          },
        ],
        'body-lg': [
          'var(--text-body-lg)',
          { lineHeight: 'var(--text-body-lg-lh)', fontWeight: 'var(--text-body-lg-weight)' },
        ],
        'body-md': [
          'var(--text-body-md)',
          {
            lineHeight: 'var(--text-body-md-lh)',
            fontWeight: 'var(--text-body-md-weight)',
            letterSpacing: 'var(--text-body-md-tracking)',
          },
        ],
        'body-sm': [
          'var(--text-body-sm)',
          { lineHeight: 'var(--text-body-sm-lh)', fontWeight: 'var(--text-body-sm-weight)' },
        ],
        'data-lg': [
          'var(--text-data-lg)',
          { lineHeight: 'var(--text-data-lg-lh)', fontWeight: 'var(--text-data-lg-weight)' },
        ],
        'data-md': [
          'var(--text-data-md)',
          { lineHeight: 'var(--text-data-md-lh)', fontWeight: 'var(--text-data-md-weight)' },
        ],
        'numeric-data': [
          'var(--text-numeric-data)',
          {
            lineHeight: 'var(--text-numeric-data-lh)',
            fontWeight: 'var(--text-numeric-data-weight)',
          },
        ],
        'label-md': [
          'var(--text-label-md)',
          {
            lineHeight: 'var(--text-label-md-lh)',
            fontWeight: 'var(--text-label-md-weight)',
            letterSpacing: 'var(--text-label-md-tracking)',
          },
        ],
        'label-caps': [
          'var(--text-label-caps)',
          {
            lineHeight: 'var(--text-label-caps-lh)',
            fontWeight: 'var(--text-label-caps-weight)',
            letterSpacing: 'var(--text-label-caps-tracking)',
          },
        ],
      },

      boxShadow: {
        flat: 'var(--shadow-flat)',
        raised: 'var(--shadow-raised)',
        overlay: 'var(--shadow-overlay)',
        modal: 'var(--shadow-modal)',
        popover: 'var(--shadow-popover)',
        soft: 'var(--shadow-soft)',
        'ai-glow': 'var(--shadow-ai-glow)',
        '20px-indigo': 'var(--shadow-soft)',
      },

      transitionDuration: {
        fast: 'var(--motion-fast)',
        base: 'var(--motion-base)',
        slow: 'var(--motion-slow)',
        slower: 'var(--motion-slower)',
      },

      transitionTimingFunction: {
        standard: 'var(--easing-standard)',
        decelerate: 'var(--easing-decelerate)',
        accelerate: 'var(--easing-accelerate)',
        emphasized: 'var(--easing-emphasized)',
      },

      animation: {
        'pulse-live': 'ds-live-pulse 1.6s cubic-bezier(0.4, 0, 0.2, 1) infinite',
      },
    },
  },
  plugins: [],
};
