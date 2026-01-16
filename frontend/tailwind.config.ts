import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // WSB theme colors
        wsb: {
          green: '#00c853',
          red: '#ff1744',
          gold: '#ffd700',
          dark: '#1a1a2e',
          darker: '#0f0f1a',
        }
      },
    },
  },
  plugins: [],
};

export default config;
