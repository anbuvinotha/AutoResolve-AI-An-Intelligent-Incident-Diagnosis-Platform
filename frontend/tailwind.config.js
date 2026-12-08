/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: {
          DEFAULT: "#0f1419",
          elevated: "#1a222c",
        },
        ink: {
          DEFAULT: "#e8eef4",
          muted: "#9aa8b5",
        },
        signal: {
          DEFAULT: "#3d9cf0",
          danger: "#e85d4c",
          ok: "#3dbf8a",
        },
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', "ui-sans-serif", "system-ui", "sans-serif"],
        display: ['"IBM Plex Sans"', "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
