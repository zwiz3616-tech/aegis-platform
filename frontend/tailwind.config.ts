import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#0b1220",
          raised: "#111b2e",
          card: "#141f36",
          border: "#243456",
        },
        ink: {
          primary: "#e7ecf7",
          secondary: "#9aa8c7",
          muted: "#6b7aa0",
        },
        accent: {
          blue: "#4f7cff",
          blueMuted: "#2f4d99",
          gold: "#c9a24b",
        },
        state: {
          success: "#3fae6a",
          warning: "#d1963a",
          danger: "#d14f4f",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      borderRadius: {
        md: "8px",
        lg: "12px",
      },
    },
  },
  plugins: [],
};

export default config;
