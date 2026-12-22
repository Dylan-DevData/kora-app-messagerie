"use client";

export type OnboardingSceneName = "welcome" | "share" | "discover" | "profile";

export function OnboardingArt({ scene }: { scene: OnboardingSceneName }) {
  return (
    <svg className={`onboarding-illustration illustration-${scene}`} viewBox="0 0 560 420" fill="none" role="img" aria-label={scene === "welcome" ? "Illustration d’accueil KORA" : scene === "share" ? "Illustration de partage et de conversation" : scene === "discover" ? "Illustration de profils reliés" : "Illustration d’un profil KORA"}>
      <defs>
        <linearGradient id="sky" x1="52" y1="15" x2="496" y2="398" gradientUnits="userSpaceOnUse"><stop stopColor="#264969"/><stop offset=".55" stopColor="#bc6747"/><stop offset="1" stopColor="#f0a453"/></linearGradient>
        <linearGradient id="coat" x1="205" y1="243" x2="369" y2="401" gradientUnits="userSpaceOnUse"><stop stopColor="#ea7a3d"/><stop offset="1" stopColor="#953c35"/></linearGradient>
        <linearGradient id="card" x1="77" y1="65" x2="465" y2="349" gradientUnits="userSpaceOnUse"><stop stopColor="#263750"/><stop offset="1" stopColor="#172238"/></linearGradient>
        <radialGradient id="halo" cx="0" cy="0" r="1" gradientTransform="matrix(0 158 -158 0 280 170)" gradientUnits="userSpaceOnUse"><stop stopColor="#f6a148" stopOpacity=".36"/><stop offset="1" stopColor="#f6a148" stopOpacity="0"/></radialGradient>
        <filter id="shadow" x="0" y="0" width="560" height="420" colorInterpolationFilters="sRGB" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="14"/></filter>
      </defs>
      <rect x="17" y="15" width="526" height="390" rx="29" fill="url(#card)" fillOpacity=".9" stroke="#48546a"/>
      <circle cx="281" cy="190" r="158" fill="url(#halo)"/>
      <ellipse cx="278" cy="368" rx="185" ry="18" fill="#f38b42" fillOpacity=".2" filter="url(#shadow)"/>
      {scene === "welcome" && <>
        <circle cx="398" cy="113" r="47" fill="#f6b167" fillOpacity=".88"/>
        <path d="M32 286 112 225l43 31 68-73 65 60 60-56 53 45 53-59 74 91v110H32V286Z" fill="#263a46"/>
        <path d="m32 311 76-44 52 39 67-57 66 54 64-43 61 41 57-48 83 51v72H32v-65Z" fill="#1a2b39"/>
        <path d="M71 233h28v93H71zM110 214h16v111h-16zM456 209h25v118h-25zM426 237h17v91h-17z" fill="#111d2c"/>
        <path d="M207 240c-1-45 17-74 53-76 40-1 61 27 57 75l-8 49h-93l-9-48Z" fill="#1b1721"/>
        <path d="M198 220c14-11 22-24 29-42 18 11 45 10 67-5 6 14 17 25 34 35l-4 19c-19-5-34-17-46-31-16 18-39 28-76 30l-4-6Z" fill="#e67938"/>
        <path d="M235 232c0-24 13-41 30-41 18 0 31 17 31 41v37c0 23-13 40-31 40-17 0-30-17-30-40v-37Z" fill="#a95f45"/>
        <path d="M234 246c-9-26-2-55 10-66 15 8 31 8 48-2 11 11 17 29 11 56-7-7-11-15-15-25-14 13-31 21-54 22v15Z" fill="#211921"/>
        <path d="M213 284c13-19 25-24 36-25l18 18 17-18c19 3 36 13 48 31l29 86H177l36-92Z" fill="url(#coat)"/>
        <path d="M233 267c10 11 22 17 34 17 12 0 23-5 32-16l13 16c-7 21-23 33-45 33-21 0-38-12-46-32l12-18Z" fill="#f1ad68"/>
        <path d="M244 227h2m35 0h2" stroke="#241d22" strokeWidth="4" strokeLinecap="round"/>
        <path d="M254 249c7 6 15 6 22 0" stroke="#6c342f" strokeWidth="2.5" strokeLinecap="round"/>
        <path d="M216 303h95m-105 23h114m-123 23h131" stroke="#f8b46c" strokeOpacity=".75" strokeWidth="3"/>
        <rect x="316" y="307" width="25" height="48" rx="5" transform="rotate(-12 316 307)" fill="#0f1c2b" stroke="#91b4c3" strokeWidth="2"/>
        <circle cx="329" cy="346" r="2" fill="#f4a04c"/>
        <path d="M42 346h476" stroke="#ef9251" strokeOpacity=".35"/>
      </>}
      {scene === "share" && <>
        <circle cx="280" cy="218" r="114" stroke="#e8934f" strokeOpacity=".16" strokeWidth="1.5"/>
        <path d="M120 284c-16-43-2-84 34-92 33-8 58 21 59 57l-4 97h-92l3-62Z" fill="#3d7690"/>
        <circle cx="165" cy="194" r="31" fill="#ad6c4f"/><path d="M133 198c-5-30 9-51 33-51 25 0 37 18 35 47-13-4-24-12-31-23-8 15-20 25-37 27Z" fill="#19202d"/>
        <path d="M215 278c-11-44 3-80 38-86 37-6 61 24 58 62l-3 92h-94l1-68Z" fill="#e87b3d"/>
        <circle cx="261" cy="187" r="35" fill="#d38a5d"/><path d="M226 188c-1-33 16-53 42-52 25 1 39 20 35 49-13-2-27-12-37-26-9 17-22 25-40 29Z" fill="#292128"/>
        <path d="M324 280c-9-43 6-74 37-79 32-4 52 23 49 58l-2 87h-83l-1-66Z" fill="#427866"/>
        <circle cx="362" cy="193" r="31" fill="#8c563f"/><path d="M331 196c-3-31 11-51 33-52 25-1 37 18 35 46-15-3-26-12-34-24-7 16-18 25-34 30Z" fill="#1d1b23"/>
        <path d="M150 128c-31 0-45-16-45-35s17-34 39-34c24 0 43 13 43 31 0 13-8 21-22 29l-4 24-11-17Z" fill="#f2f5f8" stroke="#71839a" strokeWidth="2"/>
        <path d="M258 104c-27 0-43-14-43-33s17-34 43-34c25 0 43 14 43 32 0 13-8 22-24 31l-4 25-15-21Z" fill="#e98143"/>
        <path d="M384 134c-25 0-40-13-40-31s16-31 40-31 40 13 40 30c0 12-8 20-22 29l-3 22-15-19Z" fill="#e9eef5" stroke="#71839a" strokeWidth="2"/>
        <path d="M126 92h37m-26-7h26m79-15h30m-18 8h18m76 24h26m-18 8h18" stroke="#607892" strokeWidth="3" strokeLinecap="round"/>
        <circle cx="145" cy="335" r="5" fill="#f28542"/><circle cx="165" cy="335" r="5" fill="#66758d"/><circle cx="185" cy="335" r="5" fill="#66758d"/>
        <rect x="384" y="259" width="111" height="48" rx="14" fill="#111c30" stroke="#465a74"/><path d="M403 281h70m-70 10h47" stroke="#8295ab" strokeWidth="4" strokeLinecap="round"/>
      </>}
      {scene === "discover" && <>
        <path d="M50 108c65-33 115-5 162-24 72-29 106 20 165-7 43-20 82-1 132 19M50 179c77-27 108 15 166-2 72-22 98 33 159 3 45-22 89-8 134 9M47 260c70-33 125 0 177-20 66-24 106 31 167 4 40-18 76-7 119 10M85 324c42-17 83-3 126-22 70-31 110 17 167-5 34-13 61-10 104 4" stroke="#6a8499" strokeOpacity=".21" strokeWidth="2"/>
        <path d="m114 290 97-86 89 35 112-100M158 131l53 73m89 35 45 80m-134-49 63 82m96-213 18 100" stroke="#8ea4b4" strokeOpacity=".18" strokeWidth="2"/>
        <circle cx="287" cy="210" r="100" stroke="#f0782a" strokeOpacity=".14" strokeWidth="2"/><circle cx="287" cy="210" r="70" stroke="#f0782a" strokeOpacity=".2" strokeWidth="2"/>
        <path d="M287 173c-23 0-41 18-41 41 0 31 41 72 41 72s41-41 41-72c0-23-18-41-41-41Z" fill="#f07728" fillOpacity=".22" stroke="#ff983e" strokeWidth="3"/><circle cx="287" cy="214" r="13" fill="#ff9c43"/>
        <circle cx="157" cy="170" r="28" fill="#314965" stroke="#86a9c3" strokeWidth="2"/><circle cx="157" cy="162" r="9" fill="#c98662"/><path d="M141 184c4-13 28-13 32 0" fill="#e28848"/>
        <circle cx="410" cy="155" r="31" fill="#4b503e" stroke="#edb36a" strokeWidth="2"/><circle cx="410" cy="147" r="10" fill="#9a6548"/><path d="M392 171c4-15 32-15 36 0" fill="#487c75"/>
        <circle cx="387" cy="300" r="27" fill="#394968" stroke="#86a9c3" strokeWidth="2"/><circle cx="387" cy="293" r="9" fill="#a66a4d"/><path d="M371 314c4-13 28-13 32 0" fill="#e28848"/>
        <circle cx="174" cy="306" r="24" fill="#55423d" stroke="#e5a35f" strokeWidth="2"/><circle cx="174" cy="300" r="8" fill="#8d583f"/><path d="M160 317c3-11 25-11 28 0" fill="#548779"/>
        <circle cx="112" cy="252" r="5" fill="#8fc4d0"/><circle cx="450" cy="234" r="5" fill="#f4ad61"/><circle cx="233" cy="111" r="5" fill="#a3cad4"/>
      </>}
      {scene === "profile" && <>
        <circle cx="280" cy="205" r="139" fill="url(#halo)"/>
        <rect x="132" y="62" width="296" height="295" rx="23" fill="#111c2e" stroke="#53617a" strokeWidth="2"/>
        <rect x="151" y="82" width="258" height="77" rx="14" fill="#202d43"/>
        <circle cx="190" cy="120" r="24" fill="#49778d"/><circle cx="190" cy="115" r="8" fill="#c2805f"/><path d="M175 133c3-12 27-12 30 0" fill="#e48043"/>
        <path d="M227 110h121m-121 15h78" stroke="#e9edf4" strokeWidth="5" strokeLinecap="round"/><path d="M171 183h175" stroke="#3c4a62" strokeWidth="1.5"/>
        <rect x="151" y="198" width="258" height="111" rx="13" fill="#202d43"/>
        <path d="M169 223h134m-134 17h201m-201 17h176" stroke="#8f9eb2" strokeWidth="4" strokeLinecap="round"/>
        <rect x="169" y="278" width="89" height="17" rx="8.5" fill="#f27625" fillOpacity=".86"/>
        <rect x="151" y="323" width="77" height="22" rx="11" fill="#34435c"/><rect x="237" y="323" width="77" height="22" rx="11" fill="#34435c"/><rect x="323" y="323" width="86" height="22" rx="11" fill="#34435c"/>
        <circle cx="392" cy="78" r="18" fill="#f27625"/><path d="m385 78 5 5 10-11" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M85 129h-18m9-9v18m420 185h-22m11-11v22" stroke="#f6a16a" strokeWidth="2" strokeLinecap="round"/>
        <circle cx="99" cy="306" r="5" fill="#f27625"/><circle cx="466" cy="107" r="4" fill="#87bfce"/>
      </>}
    </svg>
  );
}
