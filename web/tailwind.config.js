/** Màu theo spec "3D Glass" anh Alex 30/10 */
module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: "#101E30", midnight: "#0A1626", royal: "#1479FF", electric: "#2F9BFF", cyan: "#58D5FF",
        ice: "#BDEBFF", champagne: "#E8C89D", gold: "#F4C46A", ok: "#26D991", warn: "#FFB547", bad: "#F45D67",
        ink: "#F6FAFF", sub: "#C3D2E2",
      },
      fontFamily: { sans: ["Inter", "system-ui", "sans-serif"], display: ["'Plus Jakarta Sans'", "Inter", "sans-serif"] },
    },
  },
  plugins: [],
};
