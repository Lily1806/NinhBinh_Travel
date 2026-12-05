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
        karst: {
          50: "#f4f7f5",
          100: "#e3ece6",
          200: "#c6d9ce",
          300: "#9bbca9",
          400: "#6b9980",
          500: "#477b60",
          600: "#34624b",
          700: "#294e3c",
          800: "#223f31",
          900: "#1c3429",
          950: "#0f1e17",
        },
        limestone: {
          50: "#faf8f4",
          100: "#f3efe6",
          200: "#e5decb",
          300: "#d4c8ab",
          400: "#bfa982",
          500: "#a98e62",
        },
      },
      fontFamily: {
        sans: ["var(--font-be-vietnam)", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
