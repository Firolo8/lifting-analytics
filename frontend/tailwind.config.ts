import type { Config } from 'tailwindcss';

export default {
  content: [
    './index.html',
    './src/**/*.{ts,tsx}',
  ],
  theme: {
    extend: {},
  },
  // Tailwind plugins. You can add shadcn/ui or animate plugins here as needed.
  plugins: [],
} satisfies Config;