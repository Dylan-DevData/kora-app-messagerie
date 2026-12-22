type KoraLogoProps = {
  showCaption?: boolean;
  className?: string;
};

export function KoraLogo({ showCaption = true, className = "" }: KoraLogoProps) {
  return <span className={`kora-logo ${className}`}>
    <svg className="kora-logo-mark" viewBox="0 0 48 48" aria-hidden="true">
      <path d="M3 3h13v18L32 3h13L27 24l18 21H30L16 29v16H3z" fill="#f47718"/>
      <path d="M3 3h13v18L3 35z" fill="#173d61"/>
      <path d="M3 35l13-6v16H3z" fill="#0b2743"/>
      <path d="M16 21l11 3-11 5z" fill="#f29a2c"/>
      <path d="M27 24l18 21H30L16 29z" fill="#16486b"/>
    </svg>
    <span className="kora-logo-copy"><strong>KORA</strong>{showCaption && <small>FAIT AU CAMEROUN</small>}</span>
  </span>;
}
