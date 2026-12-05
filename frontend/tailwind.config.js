/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'media',
  theme: {
    extend: {
      colors: {
        brand: { 50: '#eef1fb', 100: '#d9dff5', 500: '#3949ab', 600: '#303f9f', 700: '#283593', 800: '#1f2a78', 900: '#1a237e' },
      },
      fontFamily: { sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'Noto Sans Devanagari', 'sans-serif'] },
    },
  },
  plugins: [],
}
