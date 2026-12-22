"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { Bell, Bot, CalendarDays, Camera, Compass, Home, LogOut, MapPin, MessageCircle, Search, Settings, ShoppingBag, Sparkles, Users, UserRound } from "lucide-react";
import { api, User } from "@/lib/api";
import { Avatar } from "@/components/ui";
import { KoraLogo } from "@/components/kora-logo";

const nav: { href: string; label: string; icon: typeof Home; soon?: boolean }[] = [
  { href: "/stories", label: "Stories", icon: Camera },
  { href: "/communities", label: "Communautés", icon: Users },
  { href: "/events", label: "Événements", icon: CalendarDays },
  { href: "/nearby", label: "Proximité", icon: MapPin },
  { href: "/marketplace", label: "Commerce local", icon: ShoppingBag },
  { href: "/bots", label: "Bots & API", icon: Bot },
  { href: "/assistant", label: "Assistant IA", icon: Sparkles },
  { href: "/feed", label: "Accueil", icon: Home },
  { href: "/discover", label: "Découvrir", icon: Compass },
  { href: "/notifications", label: "Notifications", icon: Bell },
  { href: "/messages", label: "Messages", icon: MessageCircle },
];

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<User | null>(null);
  const [busy, setBusy] = useState(true);
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!localStorage.getItem("koneya_token")) {
      router.replace("/login");
      return;
    }
    api<User>("/auth/me")
      .then(setMe)
      .catch(() => {
        localStorage.removeItem("koneya_token");
        void import("@/lib/matrix").then(({ clearMatrixSession }) => clearMatrixSession()).catch(() => undefined);
        router.replace("/login");
      })
      .finally(() => setBusy(false));
  }, [router]);

  const logout = async () => {
    localStorage.removeItem("koneya_token");
    await import("@/lib/matrix").then(({ clearMatrixSession }) => clearMatrixSession()).catch(() => undefined);
    router.replace("/login");
  };

  if (busy || !me) return <main className="shell-loading">Ouverture de KORA…</main>;

  return (
    <div className="app-frame">
      <header className="topbar">
        <div className="topbar-main">
          <Link href="/feed" className="brand-lockup" aria-label="KORA, accueil">
            <KoraLogo showCaption={false} />
            <span className="brand-caption">FAIT AU CAMEROUN</span>
          </Link>
          <div className="brand-intro">
            <strong>Le lien qui nous rapproche.</strong>
            <span>Connectés à ce qui compte, ici et partout.</span>
          </div>
          <div className="header-tags" aria-label="Univers KORA">
            <Link href="/feed" className={path === "/feed" ? "header-tag selected" : "header-tag"}><Home size={15} />Fil social</Link>
            <Link href="/discover" className={path === "/discover" ? "header-tag selected" : "header-tag"}><Compass size={15} />Découvertes</Link>
            <Link href="/messages" className={path === "/messages" ? "header-tag selected" : "header-tag"}><MessageCircle size={15} />Messagerie E2EE</Link>
            <span className="country-mark"><span>CM</span><span>Cameroun</span></span>
          </div>
        </div>
        <div className="topbar-tools">
          <form
            className="top-search"
            onSubmit={(event) => {
              event.preventDefault();
              router.push(`/discover?q=${encodeURIComponent(query)}`);
            }}
          >
            <Search size={17} aria-hidden="true" />
            <input
              aria-label="Rechercher des profils"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Rechercher une personne…"
            />
          </form>
          <Link href={`/profile/${me.username}`} className="account-link">
            <Avatar name={me.display_name} url={me.avatar_url} size={36} />
            <span className="account-name">{me.display_name}</span>
          </Link>
          <button onClick={logout} className="btn btn-muted logout-button" aria-label="Se déconnecter" title="Se déconnecter">
            <LogOut size={17} />
          </button>
        </div>
      </header>

      <div className="layout app-layout">
        <aside className="leftnav">
          <div className="sidebar-label">VOTRE ESPACE</div>
          <nav className="side-nav" aria-label="Navigation principale">
            {nav.map((item) => {
              const Icon = item.icon;
              if (item.soon) {
                return (
                  <div key={item.href} className="nav-item nav-disabled" aria-disabled="true" title="Bientôt disponible">
                    <Icon size={19} /><span>{item.label}</span><small>Bientôt</small>
                  </div>
                );
              }
              return (
                <Link key={item.href} href={item.href} className={`nav-item ${path === item.href ? "active" : ""}`}>
                  <Icon size={19} />{item.label}
                </Link>
              );
            })}
            <Link href={`/profile/${me.username}`} className={`nav-item ${path.startsWith("/profile") ? "active" : ""}`}>
              <UserRound size={19} />Profil
            </Link>
          </nav>
          <div className="local-note">
            <div className="local-note-kicker">KORA · CAMEROUN</div>
            <strong>Les voix d’ici ont leur place.</strong>
            <span>Un espace pour partager et se retrouver.</span>
          </div>
          <Link className="nav-item settings-link" href="/settings"><Settings size={18} />Paramètres</Link>
        </aside>

        <main className="feed-column">{children}</main>

        <aside className="rightside">
          <div className="panel side-panel">
            <div className="panel-kicker">À VOTRE RYTHME</div>
            <h2>À découvrir</h2>
            <p className="muted">Retrouvez les personnes et les voix qui font vivre KORA.</p>
            <Link href="/discover" className="btn btn-muted side-cta">Explorer les profils <Compass size={16} /></Link>
          </div>
          <div className="panel side-panel coming-panel">
            <div className="coming-icon"><Bell size={17} /></div>
            <div><h2>Messagerie privée</h2><p className="muted">Conversations E2EE via Matrix. Les notifications push restent à configurer.</p></div>
            <Link href="/messages" className="coming-label">OUVRIR LES MESSAGES</Link>
          </div>
          <div className="footer-note">KORA · un prototype en construction</div>
        </aside>
      </div>

      <nav className="mobile-nav" aria-label="Navigation principale">
        <Link href="/feed" className={path === "/feed" ? "active" : ""}><Home size={20} /><span>Accueil</span></Link>
        <Link href="/discover" className={path === "/discover" ? "active" : ""}><Compass size={20} /><span>Découvrir</span></Link>
        <Link href="/messages" className={path === "/messages" ? "active" : ""}><MessageCircle size={20} /><span>Messages</span></Link>
        <Link href={`/profile/${me.username}`} className={path.startsWith("/profile") ? "active" : ""}><UserRound size={20} /><span>Profil</span></Link>
        <Link href="/settings" className={path === "/settings" ? "active" : ""}><Settings size={20} /><span>Réglages</span></Link>
      </nav>
    </div>
  );
}
