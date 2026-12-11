/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        clinical: {
          navy: '#0F172A',
          teal: '#0D9488',
          tealLight: '#CCFBF1',
          slate: '#64748B',
        },
      },
    },
  },
  plugins: [],
};
