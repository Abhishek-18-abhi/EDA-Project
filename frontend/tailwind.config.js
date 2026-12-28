/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#0f1218',
        surface: '#161a22',
        card: '#1c2028',
        border: '#2d333f',
        accent: '#ef6067',
        'accent-soft': '#ff777c',
        muted: '#9ca8ba',
      },
    },
  },
  plugins: [],
}
