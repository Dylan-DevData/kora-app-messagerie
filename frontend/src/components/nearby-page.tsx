"use client";

import { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { LockKeyhole, MapPin, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { Alert, Empty, Loading } from "@/components/ui";
import { Frame } from "@/components/module-pages";
import type { LocationMapPerson } from "@/components/location-map";

const LocationMap = dynamic(() => import("@/components/location-map"), {
  ssr: false,
  loading: () => <div className="location-map-loading" role="status">Chargement de la carte…</div>,
});

type Person = { username: string; display_name: string; avatar_url: string | null };
type NearbyPerson = LocationMapPerson;
type ShareStatus = { sharing: boolean; visibility: "followers" | "selected" | null; precision_m: number | null; expires_at: string | null; visible_to: string[]; latitude: number | null; longitude: number | null };

export function NearbyPage() {
  const [status, setStatus] = useState<ShareStatus>({ sharing: false, visibility: null, precision_m: null, expires_at: null, visible_to: [], latitude: null, longitude: null });
  const [followers, setFollowers] = useState<Person[]>([]);
  const [allowed, setAllowed] = useState<string[]>([]);
  const [people, setPeople] = useState<NearbyPerson[]>([]);
  const [duration, setDuration] = useState(60);
  const [precision, setPrecision] = useState<100 | 500 | 1000>(500);
  const [radius, setRadius] = useState(10);
  const [visibility, setVisibility] = useState<"followers" | "selected">("followers");
  const [busy, setBusy] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [share, availableFollowers] = await Promise.all([
        api<ShareStatus>("/location/me"),
        api<Person[]>("/location/followers"),
      ]);
      setStatus(share);
      setFollowers(availableFollowers);
      setVisibility(share.visibility ?? "followers");
      setPrecision((share.precision_m as 100 | 500 | 1000 | null) ?? 500);
      setAllowed(share.visible_to);
      if (share.sharing) setPeople(await api<NearbyPerson[]>(`/location/nearby?radius_km=${radius}`));
      else setPeople([]);
      setError("");
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  }, [radius]);

  useEffect(() => { void load(); }, [load]);

  function toggleFollower(username: string) {
    setAllowed((current) => current.includes(username) ? current.filter((name) => name !== username) : [...current, username]);
  }

  function saveShare() {
    if (visibility === "selected" && allowed.length === 0) {
      setError("Choisissez au moins une personne autorisée.");
      return;
    }
    if (!navigator.geolocation) {
      setError("La géolocalisation n’est pas disponible dans ce navigateur.");
      return;
    }
    setSaving(true);
    setError("");
    navigator.geolocation.getCurrentPosition(async (position) => {
      try {
        const updated = await api<ShareStatus>("/location/me", {
          method: "PUT",
          body: JSON.stringify({
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
            duration_minutes: duration,
            precision_m: precision,
            visibility,
            visible_to: visibility === "selected" ? allowed : [],
          }),
        });
        setStatus(updated);
        await load();
      } catch (reason) {
        setError((reason as Error).message);
      } finally {
        setSaving(false);
      }
    }, () => {
      setError("Autorisez la position dans votre navigateur pour enregistrer le partage.");
      setSaving(false);
    }, { enableHighAccuracy: false, timeout: 10000, maximumAge: 0 });
  }

  async function stopShare() {
    setSaving(true);
    try {
      await api("/location/me", { method: "DELETE" });
      setStatus({ sharing: false, visibility: null, precision_m: null, expires_at: null, visible_to: [], latitude: null, longitude: null });
      setPeople([]);
      setError("");
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return <Frame eyebrow="MODULE E · PROXIMITÉ" title="À proximité, à votre rythme" copy="Le partage reste désactivé jusqu’à votre action. Choisissez les personnes, la durée et la précision avant de publier une position." tag="Contrôle à tout moment">
    <div className="nearby-layout">
      <section className="panel nearby-map" aria-label="Carte des positions partagées">
        <div className="nearby-map-heading"><div><div className="map-label">{status.sharing ? "PARTAGE ACTIF" : "POSITION NON PARTAGÉE"}</div><h2>{status.sharing ? "À proximité" : "Vous gardez la maîtrise"}</h2></div><div className="nearby-map-icon"><MapPin size={22}/></div></div>
        {status.sharing && status.latitude !== null && status.longitude !== null
          ? <LocationMap center={[status.latitude, status.longitude]} people={people}/>
          : <div className="nearby-map-placeholder"><MapPin size={28}/><span>Activez le partage pour afficher la carte.</span></div>}
        <p className="location-map-disclosure">Les marqueurs utilisent des coordonnées arrondies. Le fournisseur cartographique reçoit les tuiles consultées et votre adresse IP.</p>
        {status.sharing && status.expires_at && <div className="nearby-expiry"><ShieldCheck size={16}/> Fin prévue le {new Date(status.expires_at).toLocaleString("fr-FR")}</div>}
      </section>

      <section className="panel module-form nearby-controls">
        <div className="panel-kicker"><LockKeyhole size={14}/> CONFIDENTIALITÉ</div>
        <h2>{status.sharing ? "Réglages du partage" : "Activer la proximité"}</h2>
        <p className="muted">Votre position exacte n’est jamais renvoyée dans les résultats. Vous pouvez modifier les réglages ou arrêter le partage immédiatement.</p>
        <label className="form-label">Qui peut voir votre position?
          <select className="field" value={visibility} onChange={(event) => setVisibility(event.target.value as "followers" | "selected")}>
            <option value="followers">Mes abonnés</option>
            <option value="selected">Personnes choisies</option>
          </select>
        </label>
        {visibility === "selected" && <fieldset className="location-followers">
          <legend>Choisir parmi vos abonnés</legend>
          {followers.length === 0 ? <p className="muted">Aucun abonné disponible pour le moment.</p> : followers.map((person) => <label key={person.username} className="location-follower-row">
            <input type="checkbox" checked={allowed.includes(person.username)} onChange={() => toggleFollower(person.username)}/>
            <span><strong>{person.display_name}</strong><small>@{person.username}</small></span>
          </label>)}
        </fieldset>}
        <label className="form-label">Durée
          <select className="field" value={duration} onChange={(event) => setDuration(Number(event.target.value))}>
            <option value={15}>15 minutes</option><option value={60}>1 heure</option><option value={240}>4 heures</option><option value={1440}>24 heures</option>
          </select>
        </label>
        <label className="form-label">Précision approximative
          <select className="field" value={precision} onChange={(event) => setPrecision(Number(event.target.value) as 100 | 500 | 1000)}>
            <option value={100}>Environ 100 m</option><option value={500}>Environ 500 m</option><option value={1000}>Environ 1 km</option>
          </select>
        </label>
        <label className="form-label">Rayon de recherche
          <select className="field" value={radius} onChange={(event) => setRadius(Number(event.target.value))}>
            <option value={1}>1 km</option><option value={5}>5 km</option><option value={10}>10 km</option><option value={25}>25 km</option>
          </select>
        </label>
        <button className="btn btn-primary" onClick={saveShare} disabled={saving || (visibility === "selected" && allowed.length === 0)}>{saving ? "Enregistrement…" : status.sharing ? "Mettre à jour ma position" : "Activer le partage"}</button>
        {status.sharing && <button className="btn btn-muted" onClick={stopShare} disabled={saving}>Arrêter le partage</button>}
        {error && <Alert>{error}</Alert>}
      </section>
    </div>
    <section className="nearby-results">
      <div className="nearby-results-heading"><div><div className="panel-kicker">PERSONNES À PROXIMITÉ</div><p className="muted">Profils que vous suivez et qui ont choisi de partager leur position dans un rayon de {radius} km.</p></div></div>
      {busy ? <Loading/> : !status.sharing ? <Empty title="Activez le partage pour découvrir">La position des autres profils ne vous est pas montrée tant que vous n’avez pas choisi de partager la vôtre.</Empty> : people.length === 0 ? <Empty title="Personne à proximité">Aucun profil que vous suivez ne partage actuellement sa position dans ce rayon.</Empty> : people.map((person) => <div className="panel module-card" key={person.username}><div className="module-card-mark">{person.display_name.slice(0, 1).toUpperCase()}</div><div className="module-card-body"><h2>{person.display_name}</h2><span className="muted">@{person.username} · à environ {person.distance_km} km</span></div></div>)}
    </section>
  </Frame>;
}
