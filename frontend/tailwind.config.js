/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // Off-white paper, dark ink, one strong red (Hermes-style: a single colour does all the work).
        troy: {
          red: "#c8102e",
          dark: "#a00d25",
          white: "#FFFFFF",
          gray: "#F5F5F5",
          ink: "#1c1917", // text; use /60, /40 for quieter text
          surface: "#ece8e1", // panels, a shade darker than the paper
          clinic: "#f5f3ee", // the page background
          sage: "#4f6357",
          line: "#dcd6cc", // hairline borders
          amber: "#b45309",
        },
      },
      fontFamily: {
        display: ["'Oswald Variable'", "sans-serif"], // big light condensed headlines
        sans: ["'Mona Sans Variable'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono Variable'", "monospace"],
      },
    },
  },
  plugins: [],
};
