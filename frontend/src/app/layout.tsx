import type { Metadata } from "next";
import "../styles/globals.css";
import "../styles/responsive.css";
import "../styles/interface.css";
import "../styles/platform.css";
import "leaflet/dist/leaflet.css";
import "../styles/location-map.css";
import "../styles/brand.css";
import "../styles/onboarding.css";
import "../styles/onboarding-detail.css";
export const metadata: Metadata = { title: "KORA — Le réseau qui nous rapproche", description: "Un espace pour partager et se retrouver au Cameroun." };
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="fr"><body>{children}</body></html>;}
