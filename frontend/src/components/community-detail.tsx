"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Check, Copy, Hash, LockKeyhole, Megaphone, MessageCircle, Pencil, Send, Trash2, Users, X } from "lucide-react";
import { api } from "@/lib/api";
import { Alert, Empty, Loading } from "@/components/ui";
import { Frame } from "@/components/module-pages";

type Community = { slug: string; name: string; city: string; description: string; role: string | null; members_count: number; is_public: boolean };
type Channel = { id: number; name: string; description: string; kind: "discussion" | "broadcast"; is_private: boolean; members_count: number; posts_count: number; can_access: boolean };
type PollOption = { id: number; label: string; votes: number };
type Poll = { id: number; question: string; closes_at: string | null; closed: boolean; total_votes: number; my_option_id: number | null; options: PollOption[] };
type ChannelPost = { id: number; author: string; content: string; created_at: string; comments_count: number; poll: Poll | null };
type CommunityMember = { username: string; display_name: string; avatar_url: string | null; role: string; joined_at: string };
type ChannelAccessMember = Pick<CommunityMember, "username" | "display_name" | "avatar_url">;
type ChannelComment = { id: number; author: string; content: string; created_at: string; is_mine: boolean };

const roleLabels: Record<string, string> = { owner: "Propriétaire", admin: "Admin", moderator: "Modérateur", member: "Membre" };

export function CommunityDetail() {
  const { slug } = useParams<{ slug: string }>();
  const router = useRouter();
  const [community, setCommunity] = useState<Community | null>(null);
  const [channels, setChannels] = useState<Channel[]>([]);
  const [selected, setSelected] = useState<Channel | null>(null);
  const [posts, setPosts] = useState<ChannelPost[]>([]);
  const [members, setMembers] = useState<CommunityMember[]>([]);
  const [viewerUsername, setViewerUsername] = useState("");
  const [channelName, setChannelName] = useState("");
  const [channelDescription, setChannelDescription] = useState("");
  const [channelKind, setChannelKind] = useState<Channel["kind"]>("discussion");
  const [channelPrivate, setChannelPrivate] = useState(false);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editKind, setEditKind] = useState<Channel["kind"]>("discussion");
  const [editPrivate, setEditPrivate] = useState(false);
  const [editingChannel, setEditingChannel] = useState(false);
  const [text, setText] = useState("");
  const [pollQuestion, setPollQuestion] = useState("");
  const [pollOptions, setPollOptions] = useState(["", ""]);
  const [pollDuration, setPollDuration] = useState("24");
  const [showPoll, setShowPoll] = useState(false);
  const [commentsOpen, setCommentsOpen] = useState<number | null>(null);
  const [comments, setComments] = useState<Record<number, ChannelComment[]>>({});
  const [commentDraft, setCommentDraft] = useState("");
  const [channelMembers, setChannelMembers] = useState<ChannelAccessMember[]>([]);
  const [inviteUsername, setInviteUsername] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      let list = await api<Community[]>("/communities");
      let current = list.find((item) => item.slug === slug);
      const invite = typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("invite") : null;
      if (!current && invite) {
        await api(`/communities/${slug}/membership`, { method: "PUT", body: JSON.stringify({ invite_token: invite }) });
        window.history.replaceState(null, "", `/communities/${slug}`);
        list = await api<Community[]>("/communities");
        current = list.find((item) => item.slug === slug);
      }
      if (!current) {
        setError("Cette communauté n'est pas disponible ou requiert une invitation.");
        return;
      }
      setCommunity(current);
      const [viewer, roster, channelList] = await Promise.all([
        api<{ username: string }>("/auth/me"),
        api<CommunityMember[]>(`/communities/${slug}/members`),
        api<Channel[]>(`/communities/${slug}/channels`),
      ]);
      setViewerUsername(viewer.username);
      setMembers(roster);
      setChannels(channelList);
      const nextSelected = selected ? channelList.find((item) => item.id === selected.id) : null;
      if (nextSelected) {
        setSelected(nextSelected);
        setPosts(await api<ChannelPost[]>(`/communities/${slug}/channels/${nextSelected.id}/posts`));
        if (nextSelected.is_private && ["owner", "admin"].includes(current.role || "")) setChannelMembers(await api<ChannelAccessMember[]>(`/communities/${slug}/channels/${nextSelected.id}/members`));
      } else if (selected) { setSelected(null); setPosts([]); setChannelMembers([]); }
      setError("");
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  }, [selected, slug]);

  useEffect(() => { void load(); }, [load]);

  async function openChannel(channel: Channel) {
    setSelected(channel);
    setCommentsOpen(null);
    setComments({});
    setError("");
    try {
      setPosts(await api<ChannelPost[]>(`/communities/${slug}/channels/${channel.id}/posts`));
      if (channel.is_private && ["owner", "admin"].includes(community?.role || "")) setChannelMembers(await api<ChannelAccessMember[]>(`/communities/${slug}/channels/${channel.id}/members`));
      else setChannelMembers([]);
    }
    catch (reason) { setError((reason as Error).message); }
  }

  async function updateChannel(event: FormEvent) {
    event.preventDefault();
    if (!selected) return;
    setSaving(true);
    try {
      const updated = await api<Channel>(`/communities/${slug}/channels/${selected.id}`, { method: "PATCH", body: JSON.stringify({ name: editName, description: editDescription, kind: editKind, is_private: editPrivate }) });
      setSelected(updated); setChannels((current) => current.map((item) => item.id === updated.id ? updated : item)); setEditingChannel(false); setError("");
    } catch (reason) { setError((reason as Error).message); }
    finally { setSaving(false); }
  }

  async function deleteChannel() {
    if (!selected || !window.confirm(`Supprimer le canal « ${selected.name} » et ses publications ?`)) return;
    try {
      await api(`/communities/${slug}/channels/${selected.id}`, { method: "DELETE" });
      setSelected(null); setPosts([]); setChannelMembers([]); setEditingChannel(false); await load();
    } catch (reason) { setError((reason as Error).message); }
  }

  async function createChannel(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    try {
      const created = await api<Channel>(`/communities/${slug}/channels`, { method: "POST", body: JSON.stringify({ name: channelName, description: channelDescription, kind: channelKind, is_private: channelPrivate }) });
      setChannelName(""); setChannelDescription(""); setChannelKind("discussion"); setChannelPrivate(false);
      await load(); await openChannel(created);
    } catch (reason) { setError((reason as Error).message); }
    finally { setSaving(false); }
  }

  async function publish(event: FormEvent) {
    event.preventDefault();
    if (!selected) return;
    setSaving(true);
    try {
      const post = await api<ChannelPost>(`/communities/${slug}/channels/${selected.id}/posts`, { method: "POST", body: JSON.stringify({ content: text }) });
      setPosts((current) => [post, ...current]); setText("");
    } catch (reason) { setError((reason as Error).message); }
    finally { setSaving(false); }
  }

  async function createPoll(event: FormEvent) {
    event.preventDefault();
    if (!selected) return;
    setSaving(true);
    try {
      const poll = await api<ChannelPost>(`/communities/${slug}/channels/${selected.id}/posts/polls`, { method: "POST", body: JSON.stringify({ question: pollQuestion, options: pollOptions, duration_hours: pollDuration ? Number(pollDuration) : null }) });
      setPosts((current) => [poll, ...current]); setPollQuestion(""); setPollOptions(["", ""]); setShowPoll(false);
    } catch (reason) { setError((reason as Error).message); }
    finally { setSaving(false); }
  }

  async function vote(poll: Poll, optionId: number) {
    if (!selected) return;
    try {
      const updated = await api<Poll>(`/communities/${slug}/channels/${selected.id}/posts/polls/${poll.id}/votes`, { method: "PUT", body: JSON.stringify({ option_id: optionId }) });
      setPosts((current) => current.map((post) => post.poll?.id === poll.id ? { ...post, poll: updated } : post));
      setError("");
    } catch (reason) { setError((reason as Error).message); }
  }

  async function removePost(post: ChannelPost) {
    if (!selected || !window.confirm("Supprimer cette publication du canal ?")) return;
    try {
      await api(`/communities/${slug}/channels/${selected.id}/posts/${post.id}`, { method: "DELETE" });
      setPosts((current) => current.filter((item) => item.id !== post.id));
    } catch (reason) { setError((reason as Error).message); }
  }

  async function toggleComments(post: ChannelPost) {
    if (commentsOpen === post.id) { setCommentsOpen(null); return; }
    if (!selected) return;
    try {
      const rows = await api<ChannelComment[]>(`/communities/${slug}/channels/${selected.id}/posts/${post.id}/comments`);
      setComments((current) => ({ ...current, [post.id]: rows }));
      setCommentsOpen(post.id);
    } catch (reason) { setError((reason as Error).message); }
  }

  async function addComment(event: FormEvent, post: ChannelPost) {
    event.preventDefault();
    if (!selected || !commentDraft.trim()) return;
    try {
      const created = await api<ChannelComment>(`/communities/${slug}/channels/${selected.id}/posts/${post.id}/comments`, { method: "POST", body: JSON.stringify({ content: commentDraft }) });
      setComments((current) => ({ ...current, [post.id]: [...(current[post.id] || []), created] }));
      setPosts((current) => current.map((item) => item.id === post.id ? { ...item, comments_count: item.comments_count + 1 } : item));
      setCommentDraft("");
    } catch (reason) { setError((reason as Error).message); }
  }

  async function removeComment(post: ChannelPost, comment: ChannelComment) {
    if (!selected) return;
    try {
      await api(`/communities/${slug}/channels/${selected.id}/posts/${post.id}/comments/${comment.id}`, { method: "DELETE" });
      setComments((current) => ({ ...current, [post.id]: (current[post.id] || []).filter((item) => item.id !== comment.id) }));
      setPosts((current) => current.map((item) => item.id === post.id ? { ...item, comments_count: Math.max(0, item.comments_count - 1) } : item));
    } catch (reason) { setError((reason as Error).message); }
  }

  async function inviteToChannel(event: FormEvent) {
    event.preventDefault();
    if (!selected || !inviteUsername.trim()) return;
    try {
      await api(`/communities/${slug}/channels/${selected.id}/members/${encodeURIComponent(inviteUsername)}`, { method: "PUT" });
      setChannelMembers(await api<ChannelAccessMember[]>(`/communities/${slug}/channels/${selected.id}/members`));
      setInviteUsername(""); setError("");
    } catch (reason) { setError((reason as Error).message); }
  }

  async function removeChannelMember(username: string) {
    if (!selected || !window.confirm(`Retirer @${username} de ce canal privé ?`)) return;
    try {
      await api(`/communities/${slug}/channels/${selected.id}/members/${encodeURIComponent(username)}`, { method: "DELETE" });
      setChannelMembers((current) => current.filter((member) => member.username !== username));
    } catch (reason) { setError((reason as Error).message); }
  }

  async function changeRole(username: string, role: string) {
    try { await api(`/communities/${slug}/members/${username}`, { method: "PATCH", body: JSON.stringify({ role }) }); await load(); }
    catch (reason) { setError((reason as Error).message); }
  }

  async function removeMember(username: string) {
    if (!window.confirm(`Retirer @${username} de la communauté ?`)) return;
    try { await api(`/communities/${slug}/members/${username}`, { method: "DELETE" }); await load(); }
    catch (reason) { setError((reason as Error).message); }
  }

  async function makeInvite() {
    try {
      const result = await api<{ token: string }>(`/communities/${slug}/invites`, { method: "POST", body: JSON.stringify({ max_uses: 10, expires_in_days: 7 }) });
      setInviteUrl(`${window.location.origin}/communities/${slug}?invite=${encodeURIComponent(result.token)}`);
    } catch (reason) { setError((reason as Error).message); }
  }

  async function join() {
    try { await api(`/communities/${slug}/membership`, { method: "PUT" }); await load(); }
    catch (reason) { setError((reason as Error).message); }
  }

  async function leave() {
    if (!window.confirm("Quitter cette communauté ?")) return;
    try { await api(`/communities/${slug}/membership`, { method: "DELETE" }); router.push("/communities"); }
    catch (reason) { setError((reason as Error).message); }
  }

  if (busy) return <Loading />;
  if (!community) return <Alert>{error || "Communauté introuvable."}</Alert>;
  const canManage = ["owner", "admin", "moderator"].includes(community.role || "");
  const canManageChannelAccess = ["owner", "admin"].includes(community.role || "");
  const canPublish = Boolean(community.role) && (selected?.kind !== "broadcast" || canManage);

  return <Frame eyebrow={`COMMUNAUTÉ · ${community.city || "CAMEROUN"}`} title={community.name} copy={community.description || "Canaux, annonces et échanges de la communauté."} tag={`${community.members_count} membres`}>
    <button className="text-back" onClick={() => router.push("/communities")}><ArrowLeft size={16} /> Toutes les communautés</button>
    {!community.role && community.is_public && <div className="panel community-join-bar"><span>Rejoignez cette communauté pour participer aux discussions et sondages.</span><button className="btn btn-primary" onClick={() => void join()}>Rejoindre</button></div>}
    {community.role && community.role !== "owner" && <div className="community-leave-row"><button className="btn btn-muted" onClick={() => void leave()}>Quitter cette communauté</button></div>}
    {error && <div className="community-global-error"><Alert>{error}</Alert></div>}
    <div className="community-detail-grid">
      <aside className="panel channel-rail">
        <div className="channel-rail-title"><Users size={17} />Canaux</div>
        {channels.length === 0 ? <p className="muted">Aucun canal créé.</p> : channels.map((channel) => <button key={channel.id} className={`channel-row ${selected?.id === channel.id ? "active" : ""}`} onClick={() => void openChannel(channel)}>{channel.is_private ? <LockKeyhole size={15}/> : <Hash size={16}/>}<span>{channel.name}</span><small>{channel.is_private ? "privé" : channel.kind === "broadcast" ? "annonces" : "discussion"}</small></button>)}
        {canManage && <form className="channel-create" onSubmit={createChannel}>
          <label className="form-label">Nouveau canal<input className="field" value={channelName} minLength={2} maxLength={100} onChange={(event) => setChannelName(event.target.value)} placeholder="Ex. annonces" /></label>
          <label className="form-label">Description<input className="field" value={channelDescription} maxLength={500} onChange={(event) => setChannelDescription(event.target.value)} placeholder="À quoi sert ce canal ?" /></label>
          <label className="form-label">Type<select className="field" value={channelKind} onChange={(event) => setChannelKind(event.target.value as Channel["kind"])}><option value="discussion">Discussion · tous les membres</option><option value="broadcast">Annonces · responsables</option></select></label>
          <label className="channel-private-toggle"><input type="checkbox" checked={channelPrivate} onChange={(event) => setChannelPrivate(event.target.checked)}/><span><strong>Canal privé</strong><small>Visible uniquement aux responsables et aux membres invités.</small></span></label>
          <button className="btn btn-muted" disabled={channelName.trim().length < 2 || saving}>Créer le canal</button>
        </form>}
      </aside>
      <section className="channel-main">
        {!selected ? <Empty title="Choisissez un canal">Sélectionnez un canal pour lire les messages, annonces et sondages.</Empty> : <>
          <div className="panel channel-title"><div className="module-card-mark">{selected.kind === "broadcast" ? <Megaphone size={20} /> : selected.is_private ? <LockKeyhole size={20}/> : <Hash size={20} />}</div><div><div className="panel-kicker">{selected.is_private ? "CANAL PRIVÉ" : selected.kind === "broadcast" ? "CANAL D'ANNONCES" : "CANAL DE DISCUSSION"}</div><h2>{selected.name}</h2><p className="muted">{selected.description || "Publications de la communauté."}</p><small className="muted">{selected.posts_count} publication(s) · {selected.members_count} membre(s) autorisé(s)</small></div>{selected.kind === "broadcast" && <span className="channel-access-tag"><LockKeyhole size={13}/>Responsables</span>}{canManageChannelAccess && <div className="channel-title-actions"><button className="channel-delete" aria-label="Modifier le canal" title="Modifier le canal" onClick={() => { setEditName(selected.name); setEditDescription(selected.description); setEditKind(selected.kind); setEditPrivate(selected.is_private); setEditingChannel((value) => !value); }}><Pencil size={15}/></button><button className="channel-delete" aria-label="Supprimer le canal" title="Supprimer le canal" onClick={() => void deleteChannel()}><Trash2 size={15}/></button></div>}</div>
          {editingChannel && <form className="panel channel-edit-form" onSubmit={updateChannel}><div className="channel-edit-heading"><strong>Paramètres du canal</strong><button type="button" className="channel-delete" aria-label="Fermer" onClick={() => setEditingChannel(false)}><X size={15}/></button></div><label className="form-label">Nom<input className="field" required minLength={2} maxLength={100} value={editName} onChange={(event) => setEditName(event.target.value)}/></label><label className="form-label">Description<input className="field" maxLength={500} value={editDescription} onChange={(event) => setEditDescription(event.target.value)}/></label><label className="form-label">Type<select className="field" value={editKind} onChange={(event) => setEditKind(event.target.value as Channel["kind"])}><option value="discussion">Discussion · tous les membres</option><option value="broadcast">Annonces · responsables</option></select></label><label className="channel-private-toggle"><input type="checkbox" checked={editPrivate} onChange={(event) => setEditPrivate(event.target.checked)}/><span><strong>Canal privé</strong><small>Accès réservé aux responsables et aux membres ajoutés.</small></span></label><button className="btn btn-primary" disabled={saving}>Enregistrer</button></form>}
          {selected.is_private && canManageChannelAccess && <section className="panel channel-private-members"><div><div className="panel-kicker">ACCÈS AU CANAL</div><h3>Membres invités · {channelMembers.length}</h3><p className="muted">Les responsables de la communauté gardent automatiquement l’accès.</p></div><form className="channel-member-invite" onSubmit={inviteToChannel}><label className="form-label">Ajouter un membre<select className="field" value={inviteUsername} onChange={(event) => setInviteUsername(event.target.value)}><option value="">Choisir un membre</option>{members.filter((member) => member.role === "member" && !channelMembers.some((channelMember) => channelMember.username === member.username)).map((member) => <option key={member.username} value={member.username}>{member.display_name} · @{member.username}</option>)}</select></label><button className="btn btn-muted" disabled={!inviteUsername}>Ajouter</button></form>{channelMembers.map((member) => <div className="channel-member-row" key={member.username}><span>{member.display_name} · @{member.username}</span><button className="text-action" onClick={() => void removeChannelMember(member.username)}>Retirer</button></div>)}</section>}
          {canPublish && <div className="panel channel-composer-wrap">
            {showPoll ? <form className="channel-composer poll-create-form" onSubmit={createPoll}><label className="form-label">Question<input className="field" required maxLength={300} value={pollQuestion} onChange={(event) => setPollQuestion(event.target.value)} placeholder="Quel sujet souhaitez-vous aborder ?" /></label>{pollOptions.map((option, index) => <label className="form-label" key={index}>Choix {index + 1}<input className="field" required maxLength={80} value={option} onChange={(event) => setPollOptions((current) => current.map((value, i) => i === index ? event.target.value : value))} /></label>)}{pollOptions.length < 6 && <button type="button" className="text-action" onClick={() => setPollOptions((current) => [...current, ""])}>+ Ajouter un choix</button>}<label className="form-label">Durée<select className="field" value={pollDuration} onChange={(event) => setPollDuration(event.target.value)}><option value="24">24 heures</option><option value="72">3 jours</option><option value="168">7 jours</option><option value="">Sans date de fin</option></select></label><div className="poll-form-actions"><button type="button" className="btn btn-muted" onClick={() => setShowPoll(false)}>Annuler</button><button className="btn btn-primary" disabled={saving || !pollQuestion.trim()}>Publier le sondage</button></div></form> : <form className="channel-composer" onSubmit={publish}><textarea className="field" rows={3} maxLength={5000} value={text} onChange={(event) => setText(event.target.value)} placeholder={`Écrire dans #${selected.name}…`} /><div><button type="button" className="text-action" onClick={() => setShowPoll(true)}>Créer un sondage</button><span className="muted">{text.length}/5000</span><button className="btn btn-primary" disabled={!text.trim() || saving}><Send size={16} />{saving ? "Publication…" : "Publier"}</button></div></form>}
          </div>}
          {posts.length === 0 ? <Empty title="Le canal est encore calme">Les publications apparaîtront ici.</Empty> : <div className="module-list">{posts.map((post) => <article className="panel channel-post" key={post.id}>
            <div className="channel-post-header"><div className="panel-kicker">@{post.author} · {new Date(post.created_at).toLocaleString("fr-FR")}</div>{(post.author === viewerUsername || canManage) && <button className="channel-delete" aria-label="Supprimer la publication" title="Supprimer la publication" onClick={() => void removePost(post)}><Trash2 size={15}/></button>}</div>
            {post.poll ? <PollCard poll={post.poll} onVote={(optionId) => void vote(post.poll!, optionId)} /> : <p>{post.content}</p>}
            <button type="button" className="channel-comment-toggle" onClick={() => void toggleComments(post)}><MessageCircle size={16}/> {commentsOpen === post.id ? "Masquer les commentaires" : `Commentaires · ${post.comments_count}`}</button>
            {commentsOpen === post.id && <div className="channel-comments">
              {(comments[post.id] || []).length === 0 ? <p className="muted">Aucun commentaire pour le moment.</p> : comments[post.id].map((comment) => <div className="channel-comment" key={comment.id}><div><strong>@{comment.author}</strong><p>{comment.content}</p><small>{new Date(comment.created_at).toLocaleString("fr-FR")}</small></div>{(comment.is_mine || canManage) && <button className="text-action" onClick={() => void removeComment(post, comment)}>Supprimer</button>}</div>)}
              {community.role && <form className="channel-comment-form" onSubmit={(event) => void addComment(event, post)}><input className="field" maxLength={2000} value={commentDraft} onChange={(event) => setCommentDraft(event.target.value)} placeholder="Ajouter un commentaire"/><button className="btn btn-muted" disabled={!commentDraft.trim()}>Commenter</button></form>}
            </div>}
          </article>)}</div>}
        </>}
      </section>
    </div>
    {community.role && <section className="panel community-roster"><div className="community-roster-heading"><div><div className="panel-kicker">MEMBRES · {members.length}</div><h2>Rôles et modération</h2></div>{["owner", "admin"].includes(community.role) && <button className="btn btn-muted" onClick={() => void makeInvite()}>Créer un lien d&apos;invitation</button>}</div>{inviteUrl && <div className="invite-share"><input className="field" readOnly value={inviteUrl} aria-label="Lien d'invitation"/><button className="btn btn-muted" onClick={() => { void navigator.clipboard.writeText(inviteUrl); setCopied(true); window.setTimeout(() => setCopied(false), 1800); }}>{copied ? <Check size={16} /> : <Copy size={16} />}{copied ? "Copié" : "Copier"}</button></div>}<div className="roster-list">{members.map((member) => <div className="roster-row" key={member.username}><div className="roster-person"><strong>{member.display_name}</strong><small className="muted">@{member.username}</small></div><span className={`role-pill role-${member.role}`}>{roleLabels[member.role] || member.role}</span>{community.role === "owner" && member.role !== "owner" && <select className="field role-select" aria-label={`Rôle de ${member.username}`} value={member.role} onChange={(event) => void changeRole(member.username, event.target.value)}><option value="member">Membre</option><option value="moderator">Modérateur</option><option value="admin">Admin</option></select>}{["owner", "admin", "moderator"].includes(community.role || "") && member.role !== "owner" && <button className="btn btn-muted" onClick={() => void removeMember(member.username)}>Retirer</button>}</div>)}</div></section>}
  </Frame>;
}

function PollCard({ poll, onVote }: { poll: Poll; onVote: (optionId: number) => void }) {
  const resultsVisible = poll.my_option_id !== null || poll.closed;
  return <div className="channel-poll"><h3>{poll.question}</h3><div className="poll-options">{poll.options.map((option) => {
    const percent = poll.total_votes ? Math.round(option.votes / poll.total_votes * 100) : 0;
    return <button type="button" key={option.id} className={`poll-option ${poll.my_option_id === option.id ? "chosen" : ""}`} disabled={poll.closed} onClick={() => onVote(option.id)}><span className="poll-option-fill" style={{ width: resultsVisible ? `${percent}%` : "0%" }} /><span className="poll-option-label">{option.label}</span>{resultsVisible && <strong>{percent}%</strong>}</button>;
  })}</div><div className="poll-meta"><span>{poll.total_votes} vote{poll.total_votes === 1 ? "" : "s"}{poll.my_option_id && " · votre choix est enregistré"}</span><span>{poll.closed ? "Terminé" : poll.closes_at ? `Fin ${new Date(poll.closes_at).toLocaleString("fr-FR")}` : "Sans date de fin"}</span></div></div>;
}
