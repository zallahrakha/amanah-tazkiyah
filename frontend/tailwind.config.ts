import type { Config } from "tailwindcss";

// Palette + type scale mirror the mockups (operator_mockup.html /
// organizer_status.html). CSS variables live in globals.css; this exposes
// them as Tailwind tokens so utilities and hand-written CSS stay in sync.
const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: "var(--bg)",
        "bg-2": "var(--bg-2)",
        surface: "var(--surface)",
        "surface-warm": "var(--surface-warm)",
        ink: "var(--ink)",
        "ink-2": "var(--ink-2)",
        "ink-3": "var(--ink-3)",
        "ink-4": "var(--ink-4)",
        hairline: "var(--hairline)",
        "hairline-strong": "var(--hairline-strong)",
        accent: "var(--accent)",
        "accent-soft": "var(--accent-soft)",
        "accent-ink": "var(--accent-ink)",
        warn: "var(--warn)",
        "warn-soft": "var(--warn-soft)",
        "warn-ink": "var(--warn-ink)",
        danger: "var(--danger)",
        "danger-soft": "var(--danger-soft)",
        calm: "var(--calm)",
        "calm-soft": "var(--calm-soft)",
      },
      fontFamily: {
        display: "var(--font-display)",
        body: "var(--font-body)",
        mono: "var(--font-mono)",
      },
      borderRadius: { sm: "2px" },
      maxWidth: { shell: "1440px" },
    },
  },
  plugins: [],
};

export default config;
