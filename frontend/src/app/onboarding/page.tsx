"use client";
import Link from "next/link";
import { useState } from "react";
import { ArrowLeft, ArrowRight, Compass, Heart, Sparkles, UserRoundPlus } from "lucide-react";
import { OnboardingArt, OnboardingSceneName } from "@/components/onboarding-art";
import { OnboardingScene } from "@/components/onboarding-scene";
import { KoraLogo } from "@/components/kora-logo";

const slides: { tag: string; title: string; body: string; detail: string; art: OnboardingSceneName; icon: typeof Sparkles }[] = [
  {
    tag: "01 · BIENVENUE",
    title: "Bienvenue sur KORA",
    body: "Une plateforme pensée pour rapprocher les personnes et les communautés du Cameroun.",
    detail: "Le lien qui nous rapproche, ici et partout.",
    art: "welcome",
    icon: Sparkles,
  },
  {
    tag: "02 · PARTAGE",
    title: "Partagez ce qui vous anime",
    body: "Publiez vos idées, vos nouvelles et vos moments. Réagissez et échangez dans les commentaires.",
    detail: "Votre voix a sa place dans la conversation.",
    art: "share",
    icon: Heart,
  },
  {
    tag: "03 · DÉCOUVERTE",
    title: "Retrouvez les voix d’ici",
    body: "Explorez des profils, suivez les personnes qui vous inspirent et retrouvez leurs publications dans votre fil.",
    detail: "Les profils que vous suivez composent votre fil.",
    art: "discover",
    icon: Compass,
  },
  {
    tag: "04 · À VOUS DE JOUER",
    title: "Votre place vous attend",
    body: "Créez votre profil, choisissez votre nom et commencez à partager avec la communauté KORA.",
    detail: "L’inscription se fait par e-mail, en quelques instants.",
    art: "profile",
    icon: UserRoundPlus,
  },
];

export default function OnboardingPage() {
  const [current, setCurrent] = useState(0);
  const slide = slides[current];
  const Icon = slide.icon;
  const next = () => setCurrent((value) => Math.min(value + 1, slides.length - 1));
  const previous = () => setCurrent((value) => Math.max(value - 1, 0));

  return (
    <main className="onboarding-page">
      <header className="onboarding-header">
        <Link href="/onboarding" className="onboarding-brand" aria-label="KORA, accueil">
          <KoraLogo showCaption={false} />
          <small>FAIT AU CAMEROUN</small>
        </Link>
        <div className="onboarding-region"><span className="onboarding-flag">CM</span> Cameroun · Afrique centrale</div>
        <Link href="/login" className="onboarding-login">Déjà membre ? <strong>Se connecter</strong></Link>
      </header>

      <section className="onboarding-wrap" aria-label="Présentation de KORA">
        <div className="onboarding-topline">
          <span>PREMIÈRE VISITE · DÉCOUVREZ KORA</span>
          <span>ÉTAPE {String(current + 1).padStart(2, "0")} / 04</span>
        </div>

        <div className="onboarding-progress" role="progressbar" aria-label="Progression de la présentation" aria-valuemin={1} aria-valuemax={4} aria-valuenow={current + 1}>
          {slides.map((item, index) => <span key={item.tag} className={index <= current ? "progress-segment filled" : "progress-segment"} />)}
        </div>

        <div className="onboarding-stage" key={current}>
          <div className="onboarding-copy">
            <div className="onboarding-kicker"><span className="step-icon"><Icon size={16} /></span>{slide.tag}</div>
            <h1>{slide.title}</h1>
            <p className="onboarding-description">{slide.body}</p>
            <div className="onboarding-detail"><span className="detail-check">✓</span>{slide.detail}</div>

            <div className="onboarding-actions">
              {current > 0 && <button type="button" className="onboarding-back" onClick={previous}><ArrowLeft size={17} /> Retour</button>}
              {current < slides.length - 1 ? (
                <button type="button" className="btn btn-primary onboarding-next" onClick={next}>
                  {current === 0 ? "Découvrir KORA" : "Continuer"}<ArrowRight size={17} />
                </button>
              ) : (
                <Link href="/register" className="btn btn-primary onboarding-next">Créer mon compte <ArrowRight size={17} /></Link>
              )}
            </div>

            {current === 0 ? <Link href="/register" className="onboarding-secondary">Créer un compte gratuitement</Link> : current === slides.length - 1 ? <Link href="/login" className="onboarding-secondary">Se connecter à un compte existant</Link> : <button type="button" className="onboarding-skip" onClick={() => setCurrent(slides.length - 1)}>Passer la présentation</button>}
          </div>

          <div className="onboarding-visual" aria-live="polite">
            <div className="visual-glow" />
            <OnboardingScene />
            <div className="visual-art-wrap"><OnboardingArt scene={slide.art} /></div>
            <div className="visual-caption"><span className="caption-dot" /> KORA · CAMEROUN</div>
            <div className="visual-badge"><span>01</span><div><strong>Un réseau, nos liens.</strong><small>Imaginé pour les personnes d’ici.</small></div></div>
          </div>
        </div>

        <nav className="onboarding-steps" aria-label="Étapes de présentation">
          {slides.map((item, index) => (
            <button key={item.tag} type="button" className={index === current ? "onboarding-step active" : "onboarding-step"} onClick={() => setCurrent(index)} aria-current={index === current ? "step" : undefined}>
              <span className="step-number">0{index + 1}</span><span className="step-name">{["Bienvenue", "Partage", "Découverte", "Profil"][index]}</span>
            </button>
          ))}
        </nav>
      </section>

      <footer className="onboarding-footer"><span>Un espace social à notre image.</span><span><span className="footer-spark">✦</span> Conçu pour le Cameroun</span></footer>
    </main>
  );
}
