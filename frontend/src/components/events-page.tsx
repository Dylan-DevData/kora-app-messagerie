"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { MapPin, Users } from "lucide-react";
import { api } from "@/lib/api";
import { Alert, Empty, Loading } from "@/components/ui";
import { Frame } from "@/components/module-pages";

type EventItem = {
  id: number; title: string; description: string; city: string; venue: string;
  starts_at: string; visibility: "public" | "private"; organizer_username: string;
  is_mine: boolean; attending_count: number; invited_count: number; my_status: string | null;
};
type Participant = { username: string; display_name: string; status: "interested" | "going" };

export function EventsPage() {
  const [rows, setRows] = useState<EventItem[]>([]);
  const [title, setTitle] = useState("");
  const [city, setCity] = useState("Douala");
  const [venue, setVenue] = useState("");
  const [when, setWhen] = useState("");
  const [description, setDescription] = useState("");
  const [visibility, setVisibility] = useState<"public" | "private">("public");
  const [inviteNames, setInviteNames] = useState<Record<number, string>>({});
  const [participants, setParticipants] = useState<Record<number, Participant[]>>({});
  const [expanded, setExpanded] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      setRows(await api<EventItem[]>("/events"));
      setError("");
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function create(event: FormEvent) {
    event.preventDefault();
    setSaving(true); setNotice("");
    try {
      await api("/events", { method: "POST", body: JSON.stringify({ title, description, city, venue, starts_at: new Date(when).toISOString(), visibility }) });
      setTitle(""); setDescription(""); setVenue(""); setWhen("");
      setNotice(visibility === "private" ? "Événement privé créé. Invitez des personnes depuis sa fiche." : "Événement publié.");
      await load();
    } catch (reason) { setError((reason as Error).message); }
    finally { setSaving(false); }
  }

  async function rsvp(item: EventItem) {
    setSaving(true);
    try {
      await api(`/events/${item.id}/attendance`, { method: "PUT", body: JSON.stringify({ status: item.my_status === "going" ? "not_going" : "going" }) });
      await load();
    } catch (reason) { setError((reason as Error).message); }
    finally { setSaving(false); }
  }

  async function invite(event: FormEvent, item: EventItem) {
    event.preventDefault();
    const username = inviteNames[item.id]?.trim();
    if (!username) return;
    try {
      await api(`/events/${item.id}/invitations`, { method: "POST", body: JSON.stringify({ username }) });
      setInviteNames((current) => ({ ...current, [item.id]: "" }));
      setNotice(`@${username} a été invité à « ${item.title} ».`);
      await load();
    } catch (reason) { setError((reason as Error).message); }
  }

  async function toggleParticipants(item: EventItem) {
    if (expanded === item.id) { setExpanded(null); return; }
    try {
      const rows = await api<Participant[]>(`/events/${item.id}/participants`);
      setParticipants((current) => ({ ...current, [item.id]: rows }));
      setExpanded(item.id);
      setError("");
    } catch (reason) { setError((reason as Error).message); }
  }

  async function remove(item: EventItem) {
    if (!window.confirm(`Supprimer l’événement « ${item.title} » ?`)) return;
    try { await api(`/events/${item.id}`, { method: "DELETE" }); await load(); }
    catch (reason) { setError((reason as Error).message); }
  }

  return <Frame eyebrow="MODULE F · CULTURE & ACTIVITÉS" title="Ce qui se passe près de vous" copy="Publiez un rendez-vous public ou privé, invitez des personnes et suivez les participations." tag="Agenda local">
    <div className="module-grid">
      <form className="panel module-form" onSubmit={create}>
        <div className="panel-kicker">PROPOSER UN RENDEZ-VOUS</div><h2>Créer un événement</h2>
        <label className="form-label">Titre<input className="field" required minLength={3} maxLength={140} value={title} onChange={(event) => setTitle(event.target.value)}/></label>
        <label className="form-label">Ville<input className="field" maxLength={100} value={city} onChange={(event) => setCity(event.target.value)}/></label>
        <label className="form-label">Lieu<input className="field" maxLength={200} value={venue} onChange={(event) => setVenue(event.target.value)}/></label>
        <label className="form-label">Date et heure<input className="field" required type="datetime-local" value={when} onChange={(event) => setWhen(event.target.value)}/></label>
        <label className="form-label">Description<textarea className="field" rows={3} maxLength={5000} value={description} onChange={(event) => setDescription(event.target.value)}/></label>
        <label className="form-label">Visibilité<select className="field" value={visibility} onChange={(event) => setVisibility(event.target.value as "public" | "private")}><option value="public">Public · visible dans l’agenda</option><option value="private">Privé · organisateur et invités</option></select></label>
        <button className="btn btn-primary" disabled={saving || !title.trim() || !when}>{saving ? "Enregistrement…" : "Publier l’événement"}</button>
        {error && <Alert>{error}</Alert>}{notice && <Alert tone="success">{notice}</Alert>}
      </form>

      <section className="module-list">
        <div className="event-banner"><span>RENDEZ-VOUS AU CAMEROUN</span><strong>Culture, idées et rencontres</strong><small>Les invitations privées ne sont visibles que par leurs destinataires.</small></div>
        {error && <Alert>{error}</Alert>}
        {busy ? <Loading/> : rows.length === 0 ? <Empty title="L’agenda est encore vide">Publiez un premier rendez-vous ouvert à la communauté.</Empty> : rows.map((item) => <article className="panel event-card event-card-expanded" key={item.id}>
          <div className="event-date"><strong>{new Date(item.starts_at).toLocaleDateString("fr-FR", { day: "2-digit" })}</strong><span>{new Date(item.starts_at).toLocaleDateString("fr-FR", { month: "short" })}</span></div>
          <div className="module-card-body"><div className="panel-kicker">{item.city || "CAMEROUN"} · {item.visibility === "private" ? "PRIVÉ" : "PUBLIC"}</div><h2>{item.title}</h2><p className="muted">{item.description || "Retrouvez la communauté lors de ce rendez-vous."}</p><div className="event-meta"><span><MapPin size={13}/>{item.venue || "Lieu à préciser"}</span><span><Users size={13}/>{item.attending_count} participants</span><span>Organisé par @{item.organizer_username}</span></div>
            <div className="event-actions"><button className={item.my_status === "going" ? "btn btn-muted" : "btn btn-primary"} disabled={saving || item.is_mine} onClick={() => void rsvp(item)}>{item.is_mine ? "Vous organisez" : item.my_status === "going" ? "Ne plus participer" : "Je participe"}</button><button className="btn btn-muted" onClick={() => void toggleParticipants(item)}><Users size={15}/>{expanded === item.id ? "Masquer les participants" : "Participants"}</button>{item.is_mine && <button className="text-action" onClick={() => void remove(item)}>Supprimer</button>}</div>
            {item.is_mine && <form className="event-invite-form" onSubmit={(event) => void invite(event, item)}><label className="form-label">Inviter un profil par son nom d’utilisateur<input className="field" minLength={2} maxLength={32} value={inviteNames[item.id] || ""} onChange={(event) => setInviteNames((current) => ({ ...current, [item.id]: event.target.value }))} placeholder="ex. aya_mboa"/></label><button className="btn btn-muted" disabled={!inviteNames[item.id]?.trim()}>Inviter · {item.invited_count}</button></form>}
            {expanded === item.id && <div className="event-participants">{(participants[item.id] || []).length === 0 ? <p className="muted">Aucune participation confirmée pour le moment.</p> : participants[item.id].map((person) => <div key={person.username}><strong>{person.display_name}</strong><span>@{person.username} · {person.status === "going" ? "participe" : "intéressé(e)"}</span></div>)}</div>}
          </div>
        </article>)}
      </section>
    </div>
  </Frame>;
}
