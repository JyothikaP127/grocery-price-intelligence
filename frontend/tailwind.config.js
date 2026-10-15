/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      // Karnataka Agricultural Market Intelligence palette: cream (base
      // surfaces), leaf green (primary brand/action — replaces the old
      // bare emerald-*), turmeric yellow (warm accents/highlights), and a
      // restrained terracotta (used sparingly — small accents/badges, not
      // large surfaces). Semantic names so future palette tweaks are a
      // config edit, not a find-replace across every component.
      colors: {
        cream: {
          50: "#fdfbf6",
          100: "#faf3e6",
          200: "#f3e6cc",
          300: "#e9d4a8",
        },
        leaf: {
          50: "#f1f7ef",
          100: "#dfeedb",
          200: "#bfdcb7",
          300: "#99c78d",
          400: "#6fab60",
          500: "#4f8f42",
          600: "#3d7232",
          700: "#325c2a",
          800: "#2a4a24",
          900: "#1f3519",
        },
        turmeric: {
          50: "#fdf6e0",
          100: "#faeab8",
          200: "#f4d784",
          300: "#eec14f",
          400: "#e0a52c",
          500: "#c88b1f",
          600: "#a66f18",
          700: "#845615",
        },
        terracotta: {
          50: "#fbeee6",
          100: "#f4d6c3",
          200: "#e8b494",
          300: "#d8916a",
          400: "#c3704a",
          500: "#a85735",
          600: "#8a452b",
        },
      },
    },
  },
  plugins: [],
};
