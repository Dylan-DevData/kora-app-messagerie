"use client";

import { ChangeEvent, FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Check, Copy, LockKeyhole, Mic, Paperclip, Plus, Search, Send, ShieldCheck, Square, Users, X } from "lucide-react";
import Image from "next/image";
import { VerificationPhase } from "matrix-js-sdk/lib/crypto-api";
import type { VerificationRequest } from "matrix-js-sdk/lib/crypto-api";
import { api, User } from "@/lib/api";
import { Alert, Avatar, Empty, Loading } from "@/components/ui";
import {
  ChatMessage,
  ChatRoom,
  acceptMatrixInvite,
  connectMatrix,
  createRecoveryKey,
  createEncryptedRoom,
  decryptChatAttachment,
  enableKeyBackup,
  getRecoveryStatus,
  restoreRoomKeyBackup,
  getMatrixRooms,
  getRoomMessages,
  loadMatrixSession,
  MatrixSession,
  RecoveryKey,
  RecoveryStatus,
  MatrixDeviceSummary,
  SasChallenge,
  acceptVerificationRequest,
  beginSasVerification,
  clearMatrixSession,
  getOwnDevices,
  getUserDevices,
  listenForVerificationChanges,
  listenForVerificationRequests,
  markRoomRead,
  requestDeviceVerification,
  sendChatMessage,
  sendEncryptedAttachment,
  storeMatrixSession,
  subscribeMatrix,
} from "@/lib/matrix";

export function MessagesPage() {
  const [session, setSession] = useState<MatrixSession | null>(null);
  const [client, setClient] = useState<Awaited<ReturnType<typeof connectMatrix>> | null>(null);
  const [rooms, setRooms] = useState<ChatRoom[]>([]);
  const [activeId, setActiveId] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [messagesRoomId, setMessagesRoomId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [password, setPassword] = useState("");
  const [connecting, setConnecting] = useState(false);
  const [query, setQuery] = useState("");
  const [people, setPeople] = useState<User[]>([]);
  const [selectedPeople, setSelectedPeople] = useState<User[]>([]);
  const [groupName, setGroupName] = useState("");
  const [creating, setCreating] = useState(false);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [recording, setRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [attachmentUrls, setAttachmentUrls] = useState<Record<string, string>>({});
  const [attachmentErrors, setAttachmentErrors] = useState<Record<string, boolean>>({});
  const [showNew, setShowNew] = useState(false);
  const [recovery, setRecovery] = useState<RecoveryStatus | null>(null);
  const [recoveryKey, setRecoveryKey] = useState<RecoveryKey | null>(null);
  const [keyCopied, setKeyCopied] = useState(false);
  const [savingRecovery, setSavingRecovery] = useState(false);
  const [recoveryConfirmed, setRecoveryConfirmed] = useState(false);
  const [showRecoveryRestore, setShowRecoveryRestore] = useState(false);
  const [recoveryInput, setRecoveryInput] = useState("");
  const [restoringBackup, setRestoringBackup] = useState(false);
  const [recoveryNotice, setRecoveryNotice] = useState("");
  const [myDevices, setMyDevices] = useState<MatrixDeviceSummary[]>([]);
  const [verificationTarget, setVerificationTarget] = useState("");
  const [verificationDevices, setVerificationDevices] = useState<MatrixDeviceSummary[]>([]);
  const [verificationRequest, setVerificationRequest] = useState<VerificationRequest | null>(null);
  const [verificationRevision, setVerificationRevision] = useState(0);
  const [sasChallenge, setSasChallenge] = useState<SasChallenge | null>(null);
  const [verificationBusy, setVerificationBusy] = useState(false);
  const attachmentInput = useRef<HTMLInputElement>(null);
  const voiceRecorderRef = useRef<MediaRecorder | null>(null);
  const voiceStreamRef = useRef<MediaStream | null>(null);
  const voiceChunksRef = useRef<Blob[]>([]);
  const voiceStartedAtRef = useRef(0);
  const discardVoiceRef = useRef(false);
  const voiceTimerRef = useRef<number | null>(null);
  const attachmentUrlsRef = useRef<Record<string, string>>({});
  const attachmentPendingRef = useRef(new Set<string>());
  const activeIdRef = useRef(activeId);
  const mountedRef = useRef(true);
  activeIdRef.current = activeId;

  const activeRoom = useMemo(() => rooms.find((room) => room.id === activeId) ?? null, [rooms, activeId]);
  const remoteMembers = useMemo(() => activeRoom?.room.getJoinedMembers().filter((member) => member.userId !== client?.getUserId()) ?? [], [activeRoom, client]);
  const typingMember = activeRoom?.room.getMembers().find((member) => member.typing && member.userId !== client?.getUserId());

  const refreshRooms = useCallback((matrixClient: NonNullable<typeof client>) => {
    const nextRooms = getMatrixRooms(matrixClient);
    setRooms(nextRooms);
    if (activeId) {
      const room = nextRooms.find((item) => item.id === activeId);
      setMessages(room ? getRoomMessages(room.room) : []);
      setMessagesRoomId(room ? activeId : "");
    }
    else { setMessages([]); setMessagesRoomId(""); }
  }, [activeId]);

  useEffect(() => {
    let mounted = true;
    loadMatrixSession()
      .then(async (saved) => {
        if (!saved) return;
        if (mounted) setSession(saved);
        const matrixClient = await connectMatrix(saved);
        if (!mounted) return;
        setClient(matrixClient);
        setRooms(getMatrixRooms(matrixClient));
        setMyDevices(await getOwnDevices(matrixClient));
        try { setRecovery(await getRecoveryStatus(matrixClient)); }
        catch (reason) { setError((reason as Error).message); }
      })
      .catch((reason: unknown) => {
        if (mounted) setError((reason as Error).message || "Connexion Matrix impossible.");
      })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    if (!client) return;
    const unsubscribe = subscribeMatrix(() => refreshRooms(client));
    return unsubscribe;
  }, [client, refreshRooms]);

  useEffect(() => {
    if (!client) return;
    return listenForVerificationRequests(client, (request) => {
      setVerificationRequest(request);
      setSasChallenge(null);
      setError("");
    });
  }, [client]);

  useEffect(() => {
    if (!verificationRequest) return;
    return listenForVerificationChanges(verificationRequest, () => setVerificationRevision((value) => value + 1));
  }, [verificationRequest]);

  useEffect(() => {
    if (activeRoom) {
      setMessages(getRoomMessages(activeRoom.room));
      setMessagesRoomId(activeRoom.id);
      if (client) void markRoomRead(client, activeRoom.room).catch((reason) => setError((reason as Error).message));
      const other = activeRoom.room.getJoinedMembers().find((member) => member.userId !== client?.getUserId());
      setVerificationTarget(other?.userId || "");
      setVerificationDevices([]);
    }
    else { setMessages([]); setMessagesRoomId(""); }
  }, [activeRoom, client]);

  useEffect(() => {
    Object.values(attachmentUrlsRef.current).forEach((url) => URL.revokeObjectURL(url));
    attachmentUrlsRef.current = {};
    setAttachmentUrls({});
    setAttachmentErrors({});
  }, [activeId]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      Object.values(attachmentUrlsRef.current).forEach((url) => URL.revokeObjectURL(url));
    };
  }, []);

  useEffect(() => {
    if (!client || !activeId || messagesRoomId !== activeId) return;
    const roomId = activeId;
    for (const message of messages) {
      if (!message.attachment || attachmentUrlsRef.current[message.id] || attachmentPendingRef.current.has(message.id) || attachmentErrors[message.id]) continue;
      attachmentPendingRef.current.add(message.id);
      void decryptChatAttachment(client, message.attachment).then((blob) => {
        const objectUrl = URL.createObjectURL(blob);
        if (!mountedRef.current || activeIdRef.current !== roomId) URL.revokeObjectURL(objectUrl);
        else {
          attachmentUrlsRef.current[message.id] = objectUrl;
          setAttachmentUrls((current) => ({ ...current, [message.id]: objectUrl }));
        }
      }).catch(() => {
        if (mountedRef.current && activeIdRef.current === roomId) setAttachmentErrors((current) => ({ ...current, [message.id]: true }));
      }).finally(() => attachmentPendingRef.current.delete(message.id));
    }
  }, [activeId, client, messages, messagesRoomId, attachmentErrors]);

  useEffect(() => {
    if (!client || !activeRoom || !draft.trim()) return;
    const timer = window.setTimeout(() => {
      void client.sendTyping(activeRoom.id, true, 10000).catch(() => undefined);
    }, 450);
    return () => window.clearTimeout(timer);
  }, [client, activeRoom, draft]);

  useEffect(() => () => {
    discardVoiceRef.current = true;
    setRecording(false);
    setUploading(false);
    const recorder = voiceRecorderRef.current;
    if (recorder?.state === "recording") recorder.stop();
    voiceStreamRef.current?.getTracks().forEach((track) => track.stop());
    if (voiceTimerRef.current !== null) window.clearInterval(voiceTimerRef.current);
  }, [activeId]);

  async function activateMessaging(event: FormEvent) {
    event.preventDefault();
    setConnecting(true);
    setError("");
    try {
      const fresh = await api<MatrixSession>("/auth/matrix/session", {
        method: "POST",
        body: JSON.stringify({ password }),
      });
      await storeMatrixSession(fresh);
      setSession(fresh);
      const matrixClient = await connectMatrix(fresh);
      setClient(matrixClient);
      setRooms(getMatrixRooms(matrixClient));
      setMyDevices(await getOwnDevices(matrixClient));
      try { setRecovery(await getRecoveryStatus(matrixClient)); }
      catch (reason) { setError((reason as Error).message); }
      setPassword("");
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setConnecting(false);
      setLoading(false);
    }
  }

  async function searchPeople() {
    try {
      setPeople(await api<User[]>(`/users/search?q=${encodeURIComponent(query)}`));
      setError("");
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  function togglePerson(person: User) {
    setSelectedPeople((current) => current.some((item) => item.id === person.id)
      ? current.filter((item) => item.id !== person.id)
      : [...current, person]);
  }

  async function startConversation(event: FormEvent) {
    event.preventDefault();
    if (!client || !session || !selectedPeople.length) return;
    setCreating(true);
    setError("");
    try {
      const serverName = session.user_id.slice(session.user_id.indexOf(":") + 1);
      const invitees = selectedPeople.map((person) => `@koneya_${person.username.toLowerCase()}:${serverName}`);
      const roomId = await createEncryptedRoom(client, invitees, selectedPeople.length > 1 ? groupName : undefined);
      refreshRooms(client);
      setActiveId(roomId);
      setSelectedPeople([]);
      setPeople([]);
      setQuery("");
      setGroupName("");
      setShowNew(false);
    } catch (reason) {
      setError((reason as Error).message || "La conversation n'a pas pu être créée.");
    } finally {
      setCreating(false);
    }
  }

  async function send(event: FormEvent) {
    event.preventDefault();
    if (!client || !activeRoom || !draft.trim()) return;
    setSending(true);
    try {
      await sendChatMessage(client, activeRoom.id, draft.trim());
      setDraft("");
      void client.sendTyping(activeRoom.id, false, 0).catch(() => undefined);
      refreshRooms(client);
    } catch (reason) {
      setError((reason as Error).message || "Le message n'a pas été envoyé.");
    } finally {
      setSending(false);
    }
  }

  async function attach(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !client || !activeRoom?.encrypted) return;
    setUploading(true);
    setError("");
    try {
      await sendEncryptedAttachment(client, activeRoom.id, file);
      refreshRooms(client);
    } catch (reason) {
      setError((reason as Error).message || "Le fichier n’a pas été envoyé.");
    } finally {
      setUploading(false);
    }
  }

  async function startVoiceNote() {
    if (!client || !activeRoom?.encrypted) return;
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("L’enregistrement audio n’est pas pris en charge dans ce navigateur.");
      return;
    }
    let stream: MediaStream | null = null;
    const roomId = activeRoom.id;
    try {
      setError("");
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (activeIdRef.current !== roomId) { stream.getTracks().forEach((track) => track.stop()); return; }
      const supported = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find((type) => MediaRecorder.isTypeSupported(type));
      const recorder = new MediaRecorder(stream, supported ? { mimeType: supported } : undefined);
      voiceStreamRef.current = stream;
      voiceRecorderRef.current = recorder;
      voiceChunksRef.current = [];
      voiceStartedAtRef.current = Date.now();
      discardVoiceRef.current = false;
      recorder.ondataavailable = (event) => { if (event.data.size > 0) voiceChunksRef.current.push(event.data); };
      recorder.onstop = async () => {
        const duration = Date.now() - voiceStartedAtRef.current;
        const chunks = voiceChunksRef.current;
        voiceStreamRef.current?.getTracks().forEach((track) => track.stop());
        voiceStreamRef.current = null;
        voiceRecorderRef.current = null;
        if (voiceTimerRef.current !== null) window.clearInterval(voiceTimerRef.current);
        voiceTimerRef.current = null;
        if (discardVoiceRef.current || !chunks.length) { setUploading(false); return; }
        const blob = new Blob(chunks, { type: recorder.mimeType || chunks[0]?.type || "audio/webm" });
        const extension = blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm";
        const audioFile = new File([blob], `note-vocale.${extension}`, { type: blob.type });
        try {
          await sendEncryptedAttachment(client, roomId, audioFile, duration);
          refreshRooms(client);
          setError("");
        } catch (reason) { setError((reason as Error).message || "La note vocale n’a pas été envoyée."); }
        finally { setUploading(false); }
      };
      recorder.onerror = () => setError("L’enregistrement audio a rencontré une erreur.");
      recorder.start(250);
      setRecording(true);
      setRecordingSeconds(0);
      voiceTimerRef.current = window.setInterval(() => setRecordingSeconds(Math.floor((Date.now() - voiceStartedAtRef.current) / 1000)), 500);
    } catch (reason) {
      stream?.getTracks().forEach((track) => track.stop());
      setError((reason as Error).message || "Autorisez le microphone pour enregistrer une note vocale.");
    }
  }

  function stopVoiceNote(discard = false) {
    const recorder = voiceRecorderRef.current;
    if (!recorder || recorder.state !== "recording") return;
    discardVoiceRef.current = discard;
    setRecording(false);
    setUploading(!discard);
    if (voiceTimerRef.current !== null) window.clearInterval(voiceTimerRef.current);
    voiceTimerRef.current = null;
    recorder.stop();
  }

  async function openRoom(room: ChatRoom) {
    if (room.membership === "invite" && client) {
      try {
        await acceptMatrixInvite(client, room.id);
        refreshRooms(client);
      } catch (reason) { setError((reason as Error).message); return; }
    }
    setActiveId(room.id);
  }

  async function prepareRecoveryKey() {
    if (!client) return;
    try {
      const key = await createRecoveryKey(client);
      if (!key.encodedPrivateKey) throw new Error("La clé de récupération n'a pas pu être affichée.");
      setRecoveryKey(key);
      setError("");
    } catch (reason) { setError((reason as Error).message); }
  }

  async function saveRecovery() {
    if (!client || !recoveryKey) return;
    setSavingRecovery(true);
    try {
      await enableKeyBackup(client, recoveryKey);
      recoveryKey.privateKey.fill(0);
      setRecoveryKey(null);
      setRecoveryConfirmed(false);
      setRecovery(await getRecoveryStatus(client));
      setError("");
    } catch (reason) { setError((reason as Error).message); }
    finally { setSavingRecovery(false); }
  }

  async function restoreBackup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!client || !recoveryInput.trim()) return;
    setRestoringBackup(true);
    setRecoveryNotice("");
    try {
      const result = await restoreRoomKeyBackup(client, recoveryInput);
      setRecoveryInput("");
      setRecovery(await getRecoveryStatus(client));
      setRecoveryNotice(`${result.imported} clé(s) de conversation restaurée(s) sur ${result.total}.`);
      setShowRecoveryRestore(false);
      setError("");
    } catch (reason) {
      setError((reason as Error).message || "La sauvegarde n'a pas pu être restaurée.");
    } finally {
      setRestoringBackup(false);
    }
  }

  async function loadVerificationDevices(userId = verificationTarget) {
    if (!client || !userId) return;
    setVerificationBusy(true);
    try {
      const devices = await getUserDevices(client, userId);
      setVerificationDevices(devices);
      setError(devices.length ? "" : "Aucun appareil chiffré n’est publié pour ce profil.");
    } catch (reason) { setError((reason as Error).message); }
    finally { setVerificationBusy(false); }
  }

  async function requestVerification(device: MatrixDeviceSummary) {
    if (!client) return;
    setVerificationBusy(true);
    try {
      const request = await requestDeviceVerification(client, device.userId, device.deviceId);
      setVerificationRequest(request);
      setSasChallenge(null);
      setError("");
    } catch (reason) { setError((reason as Error).message); }
    finally { setVerificationBusy(false); }
  }

  async function acceptIncomingVerification() {
    if (!verificationRequest) return;
    setVerificationBusy(true);
    try { await acceptVerificationRequest(verificationRequest); setVerificationRevision((value) => value + 1); }
    catch (reason) { setError((reason as Error).message); }
    finally { setVerificationBusy(false); }
  }

  async function compareVerificationCode() {
    if (!verificationRequest) return;
    setVerificationBusy(true);
    try { setSasChallenge(await beginSasVerification(verificationRequest)); setError(""); }
    catch (reason) { setError((reason as Error).message); }
    finally { setVerificationBusy(false); }
  }

  async function confirmVerificationCode() {
    if (!sasChallenge) return;
    setVerificationBusy(true);
    try {
      await sasChallenge.confirm();
      setSasChallenge(null);
      setVerificationRequest(null);
      if (client) setMyDevices(await getOwnDevices(client));
      setError("");
    } catch (reason) { setError((reason as Error).message); }
    finally { setVerificationBusy(false); }
  }

  async function cancelVerification() {
    if (!verificationRequest) return;
    setVerificationBusy(true);
    try {
      await verificationRequest.cancel();
      setVerificationRequest(null);
      setSasChallenge(null);
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setVerificationBusy(false);
    }
  }

  async function endMessagingSession() {
    await clearMatrixSession();
    setSession(null); setClient(null); setRooms([]); setActiveId(""); setMyDevices([]); setVerificationRequest(null); setSasChallenge(null);
  }

  if (loading) return <Loading />;

  if (!session || !client) {
    return <section className="message-setup panel">
      <div className="message-setup-icon"><LockKeyhole size={25}/></div>
      <div className="panel-kicker">MESSAGERIE PRIVÉE</div>
      <h1>Activez votre espace chiffré</h1>
      <p className="muted">KORA utilise Matrix et son moteur de chiffrement Rust dans le navigateur. Confirmez votre mot de passe pour créer ou reprendre votre compte de messagerie sur le serveur configuré.</p>
      <div className="message-security-note"><ShieldCheck size={18}/><span>Les messages de salons chiffrés sont chiffrés sur votre appareil avant leur envoi. KORA ne déchiffre pas leur contenu.</span></div>
      {error && <Alert>{error}</Alert>}
      <form className="message-setup-form" onSubmit={activateMessaging}>
        <label className="form-label">Mot de passe KORA<input className="field" required minLength={8} type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        <button className="btn btn-primary" disabled={connecting}>{connecting ? "Connexion sécurisée…" : "Activer la messagerie"}<LockKeyhole size={16}/></button>
      </form>
      <p className="message-setup-foot">Le serveur Matrix local doit être configuré dans le backend pour activer ce module.</p>
    </section>;
  }

  return <section className="message-workspace panel">
    <aside className={`message-list-pane ${activeRoom ? "mobile-hidden" : ""}`}>
      <div className="message-pane-heading"><div><div className="panel-kicker">ESPACE PRIVÉ</div><h1>Messages</h1></div><button type="button" className="icon-button" title="Nouvelle conversation" aria-label="Nouvelle conversation" onClick={() => { setShowNew((visible) => !visible); setError(""); }}><Plus size={20}/></button></div>
      <div className="message-e2ee-banner"><LockKeyhole size={15}/><span>Chiffrement de bout en bout actif</span></div>
      {myDevices.length > 0 && <section className="message-own-devices"><div className="message-own-devices-heading"><div><strong>Appareils du compte</strong><small>{myDevices.length} appareil(s) enregistré(s)</small></div><button type="button" className="text-action" onClick={() => void endMessagingSession()}>Déconnecter</button></div>{myDevices.map((device) => <div className="message-device-row" key={device.deviceId}><span className="device-trust-dot">{device.verified ? "Vérifié" : device.blocked ? "Bloqué" : "Non vérifié"}</span><span><strong>{device.displayName}</strong><small>{device.current ? "Cet appareil" : device.deviceId}</small></span>{!device.current && !device.verified && <button type="button" className="text-action" disabled={verificationBusy} onClick={() => void requestVerification(device)}>Vérifier</button>}</div>)}</section>}
      {showNew && <form className="new-chat-panel" onSubmit={startConversation}>
        <div className="new-chat-top"><strong>Nouvelle conversation</strong><button type="button" className="icon-button small" aria-label="Fermer" onClick={() => setShowNew(false)}><X size={16}/></button></div>
        <p className="muted">Choisissez une personne ou plusieurs pour créer un groupe privé chiffré.</p>
        <div className="selected-people">{selectedPeople.map((person) => <button key={person.id} type="button" className="selected-chip" onClick={() => togglePerson(person)}>@{person.username}<X size={13}/></button>)}</div>
        <div className="message-search-row"><input className="field" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Nom ou nom d'utilisateur"/><button className="btn btn-muted" type="button" onClick={() => void searchPeople()} aria-label="Rechercher"><Search size={16}/></button></div>
        {people.slice(0, 6).map((person) => <button type="button" className="person-result" key={person.id} onClick={() => togglePerson(person)}><Avatar name={person.display_name} url={person.avatar_url} size={34}/><span><strong>{person.display_name}</strong><small>@{person.username}</small></span><span className={selectedPeople.some((item) => item.id === person.id) ? "selected-check checked" : "selected-check"}>{selectedPeople.some((item) => item.id === person.id) ? "✓" : "+"}</span></button>)}
        {selectedPeople.length > 1 && <input className="field" value={groupName} onChange={(event) => setGroupName(event.target.value)} maxLength={100} placeholder="Nom du groupe (facultatif)"/>}
        <button className="btn btn-primary" disabled={creating || selectedPeople.length === 0}>{creating ? "Création…" : selectedPeople.length > 1 ? "Créer le groupe chiffré" : "Ouvrir la conversation"}</button>
      </form>}
      {error && <Alert>{error}</Alert>}
      <div className="message-rooms">{rooms.length === 0 ? <Empty title="Aucune conversation">Créez une conversation privée chiffrée avec une personne ou un groupe.</Empty> : rooms.map((room) => <button type="button" className={`message-room-row ${activeId === room.id ? "active" : ""}`} key={room.id} onClick={() => void openRoom(room)}><div className="message-room-avatar">{room.members > 2 ? <Users size={18}/> : room.name.slice(0, 1).toUpperCase()}</div><span className="message-room-copy"><strong>{room.name}</strong><small>{room.membership === "invite" ? "Invitation à rejoindre" : room.encrypted ? "Conversation chiffrée" : "Chiffrement non activé"}</small></span>{room.membership === "invite" ? <span className="invite-badge">Rejoindre</span> : room.encrypted && <LockKeyhole size={14} className="room-lock"/>}</button>)}</div>
    </aside>
    <main className={`message-chat-pane ${!activeRoom ? "mobile-hidden" : ""}`}>
      {recovery && (!recovery.backupEnabled || !recovery.secretStorageReady) && <section className="recovery-banner"><div className="recovery-banner-copy"><LockKeyhole size={17}/><div><strong>{recovery.backupEnabled ? "Clé de récupération nécessaire" : "Ajoutez une clé de récupération"}</strong><span>{recovery.backupEnabled ? "Saisissez votre clé pour restaurer l’historique chiffré sur cet appareil." : "Sans elle, la perte de cet appareil peut empêcher de relire les anciens messages."}</span></div></div>{!recovery.backupEnabled && !recoveryKey && <button className="btn btn-muted" onClick={() => void prepareRecoveryKey()}>Créer la clé</button>}{recovery.backupEnabled && !recovery.secretStorageReady && <button className="btn btn-muted recovery-restore-trigger" onClick={() => { setRecoveryNotice(""); setShowRecoveryRestore(true); }}>Restaurer avec une clé</button>}</section>}{recoveryNotice && <p className="recovery-notice" role="status">{recoveryNotice}</p>}
      {recoveryKey && <div className="recovery-dialog"><div className="recovery-dialog-card panel"><div className="panel-kicker">À GARDER EN LIEU SÛR</div><h2>Votre clé de récupération</h2><p className="muted">Copiez cette clé et conservez-la hors de cet appareil. Elle sert à restaurer les clés de messages. KORA ne la stocke pas.</p><code>{recoveryKey.encodedPrivateKey}</code><button className="btn btn-muted" onClick={() => { void navigator.clipboard.writeText(recoveryKey.encodedPrivateKey || ""); setKeyCopied(true); }}>{keyCopied ? <Check size={16}/> : <Copy size={16}/>} {keyCopied ? "Clé copiée" : "Copier la clé"}</button><label className="recovery-confirm"><input type="checkbox" checked={recoveryConfirmed} onChange={(event) => setRecoveryConfirmed(event.target.checked)}/>J’ai enregistré la clé dans un endroit sûr.</label><div className="recovery-dialog-actions"><button className="btn btn-muted" onClick={() => { recoveryKey.privateKey.fill(0); setRecoveryKey(null); setRecoveryConfirmed(false); }}>Annuler</button><button className="btn btn-primary" disabled={!recoveryConfirmed || savingRecovery} onClick={() => void saveRecovery()}>{savingRecovery ? "Activation…" : "Activer la sauvegarde"}</button></div></div></div>}
      {verificationRequest && <section className="message-verification-panel" key={verificationRevision} aria-live="polite"><div className="panel-kicker">VÉRIFICATION D’APPAREIL</div><strong>{verificationRequest.initiatedByMe ? "Demande envoyée" : "Demande reçue"}</strong><p className="muted">{verificationRequest.otherUserId} · appareil {verificationRequest.otherDeviceId || "associé"}</p>{sasChallenge ? <><p>Comparez ce code avec l’autre personne par un canal de confiance distinct. Ne confirmez que si les codes correspondent.</p><div className="verification-sas">{sasChallenge.sas.emoji ? sasChallenge.sas.emoji.map(([emoji, name]) => <span key={name} title={name}>{emoji}</span>) : sasChallenge.sas.decimal?.join(" · ")}</div><div className="verification-actions"><button className="btn btn-muted" disabled={verificationBusy} onClick={() => { sasChallenge.mismatch(); setSasChallenge(null); setVerificationRequest(null); }}>Les codes diffèrent</button><button className="btn btn-primary" disabled={verificationBusy} onClick={() => void confirmVerificationCode()}>Les codes correspondent</button></div></> : verificationRequest.phase === VerificationPhase.Requested && !verificationRequest.initiatedByMe ? <div className="verification-actions"><button className="btn btn-muted" disabled={verificationBusy} onClick={() => void cancelVerification()}>Refuser</button><button className="btn btn-primary" disabled={verificationBusy} onClick={() => void acceptIncomingVerification()}>Accepter la demande</button></div> : verificationRequest.phase === VerificationPhase.Ready ? <div className="verification-actions"><button className="btn btn-muted" disabled={verificationBusy} onClick={() => void cancelVerification()}>Annuler</button><button className="btn btn-primary" disabled={verificationBusy} onClick={() => void compareVerificationCode()}>{verificationBusy ? "Préparation…" : "Comparer les codes de sécurité"}</button></div> : <div className="verification-actions"><p className="muted">En attente de l’autre appareil.</p><button className="btn btn-muted" disabled={verificationBusy} onClick={() => void cancelVerification()}>Annuler</button></div>}</section>}
      {!activeRoom ? <div className="message-empty-state"><div className="message-setup-icon"><LockKeyhole size={27}/></div><h2>Vos conversations restent privées</h2><p className="muted">Sélectionnez une conversation ou créez un espace chiffré.</p><button className="btn btn-muted" onClick={() => setShowNew(true)}><Plus size={17}/>Nouvelle conversation</button></div> : <>
        <header className="message-chat-header"><button className="message-back" onClick={() => setActiveId("")}>‹</button><div className="message-room-avatar header-avatar">{activeRoom.members > 2 ? <Users size={18}/> : activeRoom.name.slice(0, 1).toUpperCase()}</div><div className="message-header-copy"><strong>{activeRoom.name}</strong><small>{activeRoom.members} participant{activeRoom.members > 1 ? "s" : ""}{typingMember ? ` · ${typingMember.name || typingMember.userId} écrit…` : ""}</small></div><div className={activeRoom.encrypted ? "message-security-state" : "message-security-state insecure"} title={activeRoom.encrypted ? "Chiffrement de bout en bout Matrix" : "Ce salon ne chiffre pas les messages"}><LockKeyhole size={15}/><span>{activeRoom.encrypted ? "E2EE" : "Non chiffré"}</span></div></header>
        {activeRoom.encrypted && <div className="message-verification-note">Contenu des messages chiffré sur les appareils. La vérification des appareils est disponible ci-dessous.</div>}
        {activeRoom.encrypted && <section className="message-verify-tools"><label className="form-label">Personne à vérifier<select className="field" value={verificationTarget} onChange={(event) => { setVerificationTarget(event.target.value); setVerificationDevices([]); }}><option value="">Choisir une personne</option>{remoteMembers.map((member) => <option key={member.userId} value={member.userId}>{member.name || member.userId}</option>)}</select></label><button className="btn btn-muted" disabled={!verificationTarget || verificationBusy} onClick={() => void loadVerificationDevices()}>{verificationBusy ? "Recherche…" : "Voir ses appareils"}</button>{verificationDevices.map((device) => <div className="message-device-row" key={`${device.userId}:${device.deviceId}`}><span className="device-trust-dot">{device.verified ? "Vérifié" : device.blocked ? "Bloqué" : "Non vérifié"}</span><span><strong>{device.displayName}</strong><small>{device.deviceId}</small></span>{!device.verified && !device.blocked && <button className="text-action" disabled={verificationBusy} onClick={() => void requestVerification(device)}>Vérifier cet appareil</button>}</div>)}</section>}
        {!activeRoom.encrypted && <div className="message-warning"><strong>Chiffrement inactif.</strong> Ce salon est en lecture seule. Créez une conversation chiffrée pour envoyer un message privé.</div>}
        <div className="message-timeline">{messages.length === 0 ? <Empty title={activeRoom.encrypted ? "Commencez la conversation" : "Aucun message"}>{activeRoom.encrypted ? "Votre premier message sera envoyé de façon chiffrée." : "Ce salon n'est pas chiffré."}</Empty> : messages.map((message) => { const mine = message.sender === session.user_id; const mediaUrl = attachmentUrls[message.id]; return <article className={`chat-bubble ${mine ? "mine" : ""}`} key={message.id}>{message.body && <p>{message.body}</p>}{message.attachment && (attachmentErrors[message.id] ? <div className="encrypted-file-status">Impossible de télécharger ou déchiffrer cette pièce jointe.</div> : !mediaUrl ? <div className="encrypted-file-status">Déchiffrement de {message.attachment.filename}…</div> : message.attachment.kind === "image" ? <a className="encrypted-image-link" href={mediaUrl} download={message.attachment.filename}><Image className="encrypted-image" src={mediaUrl} alt={message.attachment.filename} width={640} height={480} unoptimized/></a> : message.attachment.kind === "audio" ? <div className="encrypted-media"><strong>{message.attachment.filename}</strong><audio controls preload="metadata" src={mediaUrl}>Lecture audio non prise en charge.</audio></div> : message.attachment.kind === "video" ? <div className="encrypted-media"><video controls preload="metadata" src={mediaUrl}>Lecture vidéo non prise en charge.</video><a href={mediaUrl} download={message.attachment.filename}>{message.attachment.filename}</a></div> : <a className="encrypted-file-link" href={mediaUrl} download={message.attachment.filename}><Paperclip size={15}/><span>{message.attachment.filename}</span><small>{Math.max(1, Math.round(message.attachment.size / 1024))} Ko</small></a>)}<time>{new Date(message.timestamp).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}</time></article>; })}</div>
        {activeRoom.encrypted ? <form className="message-composer" onSubmit={send}><input ref={attachmentInput} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/gif,image/webp,audio/*,video/*,application/pdf,text/plain" onChange={attach}/><button type="button" className="btn btn-muted attachment-button" aria-label="Joindre une image, un audio, une vidéo, un PDF ou un fichier texte" title="Image, audio, vidéo, PDF ou texte · 10 Mo maximum" disabled={uploading || sending} onClick={() => attachmentInput.current?.click()}><Paperclip size={18}/></button><input className="field" value={draft} maxLength={4000} onChange={(event) => setDraft(event.target.value)} placeholder="Écrire un message privé…"/><button type="button" className={`btn voice-record-button ${recording ? "recording" : "btn-muted"}`} aria-label={recording ? "Arrêter et envoyer la note vocale" : "Enregistrer une note vocale"} title={recording ? "Arrêter et envoyer" : "Enregistrer une note vocale"} disabled={uploading || sending} onClick={() => recording ? stopVoiceNote() : void startVoiceNote()}>{recording ? <><Square size={15} fill="currentColor"/><span>{String(Math.floor(recordingSeconds / 60)).padStart(2, "0")}:{String(recordingSeconds % 60).padStart(2, "0")}</span></> : <Mic size={18}/>}</button>{recording && <button type="button" className="btn btn-muted voice-cancel-button" aria-label="Annuler la note vocale" title="Annuler l’enregistrement" onClick={() => stopVoiceNote(true)}><X size={17}/></button>}<button className="btn btn-primary" aria-label="Envoyer" disabled={!draft.trim() || sending || uploading || recording}>{uploading ? "…" : <Send size={17}/>}</button></form> : <div className="message-read-only">Envoi désactivé · salon non chiffré</div>}
      </>}
    </main>
    {showRecoveryRestore && <div className="recovery-dialog" onMouseDown={(event) => { if (event.target === event.currentTarget) { setShowRecoveryRestore(false); setRecoveryInput(""); } }}><form className="recovery-dialog-card panel" onSubmit={restoreBackup} role="dialog" aria-modal="true" aria-labelledby="restore-recovery-title"><div className="panel-kicker">SAUVEGARDE E2EE</div><h2 id="restore-recovery-title">Restaurer vos clés</h2><p className="muted">Saisissez la clé de récupération créée sur un autre appareil. Elle est vérifiée dans le navigateur et n’est pas envoyée au serveur KORA.</p><label className="form-label" htmlFor="recovery-key-input">Clé de récupération</label><textarea id="recovery-key-input" className="field recovery-key-input" rows={3} autoComplete="off" autoCapitalize="off" spellCheck={false} value={recoveryInput} onChange={(event) => setRecoveryInput(event.target.value)} placeholder="XXXX XXXX XXXX …" required />{error && <Alert>{error}</Alert>}<div className="recovery-dialog-actions"><button type="button" className="btn btn-muted" disabled={restoringBackup} onClick={() => { setShowRecoveryRestore(false); setRecoveryInput(""); setError(""); }}>Annuler</button><button type="submit" className="btn btn-primary" disabled={!recoveryInput.trim() || restoringBackup}>{restoringBackup ? "Restauration…" : "Vérifier et restaurer"}</button></div></form></div>}
  </section>;
}
