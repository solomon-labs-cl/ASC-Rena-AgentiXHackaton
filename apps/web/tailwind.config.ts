import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0f172a",
        mist: "#f4f6fb",
        line: "#d9e0ee",
        accent: "#0f766e"
      }
    }
  },
  plugins: []
};

export default config;

