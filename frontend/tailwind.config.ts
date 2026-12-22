import type { Config } from "tailwindcss";
const config: Config = { content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"], theme: { extend: { colors: { night: "var(--night)", panel: "var(--panel)", violet: "var(--violet)", cyan: "var(--cyan)" } } }, plugins: [] };
export default config;
