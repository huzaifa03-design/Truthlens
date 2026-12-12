/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        safenet: {
          primary: '#5636B8',
          secondary: '#7655D6',
          bg: '#F8F7FF',
          darkBg: '#0E0F1D',
          darkCard: '#17192E',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        card: '0 4px 20px -2px rgba(86, 54, 184, 0.08)',
      },
    },
  },
  plugins: [],
};
