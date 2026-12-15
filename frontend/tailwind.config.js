/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070B14",
          900: "#0B1120",
          850: "#111827",
          800: "#162033",
          700: "#1E293B",
        },
        cyanaccent: {
          400: "#22D3EE",
          500: "#06B6D4",
          600: "#0891B2",
        },
        tealaccent: {
          400: "#2DD4BF",
          500: "#14B8A6",
        },
      },
    },
  },
  plugins: [],
};
