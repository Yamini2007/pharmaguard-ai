import type { Config } from "tailwindcss";
const config: Config = { darkMode: "class", content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"], theme: { extend: { colors: { ink: "#08111f", cyan: "#36d7ff", mint: "#58f1c8" }, boxShadow: { glow: "0 0 50px rgb(54 215 255 / .18)" } } }, plugins: [] };
export default config;
