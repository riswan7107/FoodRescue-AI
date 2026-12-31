/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          bg: '#F8FAFC',
          card: '#FFFFFF',
          primary: '#16A34A',
          primaryHover: '#15803D',
          soft: '#DCFCE7',
          text: '#172B24',
          muted: '#64748B',
          orange: '#F59E0B',
          border: '#E2E8F0',
          error: '#DC2626',
          info: '#2563EB',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Noto Sans Tamil', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px 0 rgba(23, 43, 36, 0.05), 0 1px 2px -1px rgba(23, 43, 36, 0.04)',
        elevated: '0 10px 25px -5px rgba(23, 43, 36, 0.08), 0 4px 10px -4px rgba(23, 43, 36, 0.04)',
      },
    },
  },
  plugins: [],
}
