/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        truthlens: {
          bg: '#080D19',
          surface: '#111827',
          card: '#172033',
          primary: '#6366F1',
          cyan: '#06B6D4',
          text: '#F8FAFC',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        card: '0 4px 24px -4px rgba(15, 23, 42, 0.25)',
      },
    },
  },
  plugins: [],
};
