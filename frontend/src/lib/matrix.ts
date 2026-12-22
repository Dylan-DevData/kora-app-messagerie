"use client";

import {
  ClientEvent,
  createClient,
  DeviceVerification,
  EventType,
  MatrixClient,
  MatrixEvent,
  MsgType,
  Preset,
  Room,
  RoomEvent,
  SyncState,
} from "matrix-js-sdk";
import {
  CryptoEvent,
  VerificationPhase,
  VerificationRequestEvent,
  VerifierEvent,
} from "matrix-js-sdk/lib/crypto-api";
import { RoomMemberEvent } from "matrix-js-sdk/lib/models/room-member";
import type { ShowSasCallbacks, VerificationRequest } from "matrix-js-sdk/lib/crypto-api";
import { decodeRecoveryKey } from "matrix-js-sdk/lib/crypto-api/recovery-key";
import { decryptAttachment, encryptAttachment } from "matrix-encrypt-attachment";
import type { IEncryptedFile } from "matrix-encrypt-attachment";
import type { EncryptedFile } from "matrix-js-sdk/lib/@types/media";

export type MatrixSession = {
  homeserver_url: string;
  user_id: string;
  device_id: string;
  access_token: string;
};

export type ChatAttachment = {
  file: EncryptedFile;
  filename: string;
  mimeType: string;
  size: number;
  kind: "image" | "audio" | "video" | "file";
};
export type ChatMessage = { id: string; sender: string; body: string; timestamp: number; attachment?: ChatAttachment };
export type ChatRoom = { id: string; name: string; encrypted: boolean; members: number; membership: string; room: Room };
type CryptoApi = NonNullable<ReturnType<MatrixClient["getCrypto"]>>;
export type RecoveryKey = Awaited<ReturnType<CryptoApi["createRecoveryKeyFromPassphrase"]>>;
export type RecoveryStatus = { backupEnabled: boolean; secretStorageReady: boolean };
export type MatrixDeviceSummary = { userId: string; deviceId: string; displayName: string; verified: boolean; blocked: boolean; current: boolean };
export type SasChallenge = ShowSasCallbacks;

const DB_NAME = "koneya-matrix-session";
const STORE_NAME = "session";
let activeClient: MatrixClient | null = null;
let activeSessionKey = "";
const subscribers = new Set<() => void>();

function openSessionDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE_NAME);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function sessionRequest<T>(mode: IDBTransactionMode, action: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await openSessionDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, mode);
    const request = action(tx.objectStore(STORE_NAME));
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
    tx.oncomplete = () => db.close();
    tx.onerror = () => reject(tx.error);
  });
}

export async function storeMatrixSession(session: MatrixSession): Promise<void> {
  await sessionRequest("readwrite", (store) => store.put(session, "current"));
}

export async function loadMatrixSession(): Promise<MatrixSession | null> {
  return (await sessionRequest<MatrixSession | undefined>("readonly", (store) => store.get("current"))) ?? null;
}

export async function clearMatrixSession(): Promise<void> {
  const saved = activeClient ? null : await loadMatrixSession();
  const client = activeClient ?? (saved ? createClient({
    baseUrl: saved.homeserver_url,
    userId: saved.user_id,
    deviceId: saved.device_id,
    accessToken: saved.access_token,
  }) : null);
  activeClient = null;
  activeSessionKey = "";
  if (client) {
    try { await client.logout(true); }
    catch { client.stopClient(); }
  }
  await sessionRequest("readwrite", (store) => store.delete("current"));
  notify();
}

function sessionKey(session: MatrixSession): string {
  return `${session.user_id}:${session.device_id}`;
}

function notify() {
  for (const subscriber of subscribers) subscriber();
}

export function subscribeMatrix(listener: () => void): () => void {
  subscribers.add(listener);
  return () => subscribers.delete(listener);
}

export async function connectMatrix(session?: MatrixSession): Promise<MatrixClient> {
  const credentials = session ?? await loadMatrixSession();
  if (!credentials) throw new Error("Aucune session de messagerie n'est enregistrée.");
  if (activeClient && activeSessionKey === sessionKey(credentials)) return activeClient;
  activeClient?.stopClient();
  const client = createClient({
    baseUrl: credentials.homeserver_url,
    userId: credentials.user_id,
    deviceId: credentials.device_id,
    accessToken: credentials.access_token,
    timelineSupport: true,
  });
  await client.initRustCrypto();
  client.on(RoomEvent.Timeline, (_event: MatrixEvent, _room?: Room, toStartOfTimeline?: boolean) => {
    if (!toStartOfTimeline) notify();
  });
  client.on(RoomEvent.Name, notify);
  client.on(RoomMemberEvent.Typing, notify);
  client.on(ClientEvent.Sync, (state: SyncState) => {
    if (state === SyncState.Prepared || state === SyncState.Syncing) notify();
  });
  await client.startClient({ initialSyncLimit: 30 });
  activeClient = client;
  activeSessionKey = sessionKey(credentials);
  return client;
}

export function getMatrixRooms(client: MatrixClient): ChatRoom[] {
  return client.getRooms()
    .filter((room) => room.getMyMembership() === "join" || room.getMyMembership() === "invite")
    .map((room) => {
      const otherMembers = room.getJoinedMembers().filter((member) => member.userId !== client.getUserId());
      const otherNames = otherMembers.map((member) => member.name || member.userId.split(":")[0].slice(1));
      return {
        id: room.roomId,
        name: room.name || otherNames.join(", ") || "Conversation privée",
        encrypted: room.hasEncryptionStateEvent(),
        members: room.getJoinedMembers().length,
        membership: room.getMyMembership(),
        room,
      };
    })
    .sort((a, b) => (b.room.getLastActiveTimestamp() ?? 0) - (a.room.getLastActiveTimestamp() ?? 0));
}

export async function acceptMatrixInvite(client: MatrixClient, roomId: string): Promise<void> {
  await client.joinRoom(roomId);
}

export function getRoomMessages(room: Room): ChatMessage[] {
  return room.timeline.flatMap((event) => {
    if (event.getType() !== "m.room.message") return [];
    const content = event.getContent();
    const encryptedFile = content.file as (IEncryptedFile & { url?: string }) | undefined;
    const attachment = encryptedFile?.url ? {
      file: encryptedFile as EncryptedFile,
      filename: typeof content.filename === "string" ? content.filename : String(content.body || "Pièce jointe"),
      mimeType: typeof content.info?.mimetype === "string" ? content.info.mimetype : "application/octet-stream",
      size: typeof content.info?.size === "number" ? content.info.size : 0,
      kind: content.msgtype === MsgType.Image ? "image" as const : content.msgtype === MsgType.Audio ? "audio" as const : content.msgtype === MsgType.Video ? "video" as const : "file" as const,
    } : undefined;
    if (typeof content.body !== "string" && !attachment) return [];
    return [{
      id: event.getId() ?? `${event.getSender()}-${event.getTs()}`,
      sender: event.getSender() ?? "",
      body: attachment ? "" : String(content.body || ""),
      timestamp: event.getTs(),
      ...(attachment ? { attachment } : {}),
    }];
  });
}

export async function createEncryptedRoom(client: MatrixClient, invitees: string[], name?: string): Promise<string> {
  if (!invitees.length) throw new Error("Choisissez au moins une personne.");
  const result = await client.createRoom({
    name: name?.trim() || undefined,
    invite: invitees,
    is_direct: invitees.length === 1,
    preset: Preset.PrivateChat,
    initial_state: [{
      type: "m.room.encryption",
      state_key: "",
      content: { algorithm: "m.megolm.v1.aes-sha2" },
    }],
  });
  return result.room_id;
}

export async function sendChatMessage(client: MatrixClient, roomId: string, body: string): Promise<void> {
  if (!client.getRoom(roomId)?.hasEncryptionStateEvent()) throw new Error("L’envoi est réservé aux salons chiffrés.");
  await client.sendMessage(roomId, { msgtype: MsgType.Text, body });
}

export async function sendEncryptedAttachment(client: MatrixClient, roomId: string, file: File, durationMs?: number): Promise<void> {
  if (!client.getRoom(roomId)?.hasEncryptionStateEvent()) throw new Error("Les pièces jointes ne sont autorisées que dans les salons chiffrés.");
  const image = ["image/jpeg", "image/png", "image/gif", "image/webp"].includes(file.type);
  const audio = file.type.startsWith("audio/");
  const video = file.type.startsWith("video/");
  const acceptedType = image || audio || video || ["application/pdf", "text/plain"].includes(file.type);
  if (!acceptedType) throw new Error("Formats acceptés : JPEG, PNG, GIF, WebP, audio, vidéo, PDF et texte.");
  if (file.size === 0) throw new Error("Le fichier est vide.");
  if (file.size > 10 * 1024 * 1024) throw new Error("La taille maximale est de 10 Mo.");

  const encrypted = await encryptAttachment(await file.arrayBuffer());
  const uploaded = await client.uploadContent(new Blob([encrypted.data], { type: "application/octet-stream" }));
  const encryptedFile: EncryptedFile = {
    ...encrypted.info,
    url: uploaded.content_uri,
    hashes: encrypted.info.hashes ?? {},
    v: encrypted.info.v ?? "v2",
  };
  const attachmentContent = {
    body: file.name,
    filename: file.name,
    info: { mimetype: file.type || "application/octet-stream", size: file.size, ...(durationMs ? { duration: durationMs } : {}) },
    file: encryptedFile,
  };
  if (image) {
    await client.sendEvent(roomId, EventType.RoomMessage, { ...attachmentContent, msgtype: MsgType.Image });
  } else if (audio) {
    await client.sendEvent(roomId, EventType.RoomMessage, { ...attachmentContent, msgtype: MsgType.Audio });
  } else if (video) {
    await client.sendEvent(roomId, EventType.RoomMessage, { ...attachmentContent, msgtype: MsgType.Video });
  } else {
    await client.sendEvent(roomId, EventType.RoomMessage, { ...attachmentContent, msgtype: MsgType.File });
  }
}

export async function decryptChatAttachment(client: MatrixClient, attachment: ChatAttachment): Promise<Blob> {
  const mediaUrl = client.mxcUrlToHttp(attachment.file.url, undefined, undefined, undefined, false, true, true);
  if (!mediaUrl) throw new Error("Adresse de média Matrix invalide.");
  const response = await fetch(mediaUrl, {
    headers: { Authorization: `Bearer ${client.getAccessToken()}` },
    cache: "no-store",
  });
  if (!response.ok) throw new Error("Le média chiffré n’a pas pu être téléchargé.");
  const declaredLength = Number(response.headers.get("content-length") || 0);
  if (declaredLength > 10 * 1024 * 1024) throw new Error("La pièce jointe dépasse la limite de 10 Mo.");
  const ciphertext = await response.arrayBuffer();
  if (ciphertext.byteLength > 10 * 1024 * 1024) throw new Error("La pièce jointe dépasse la limite de 10 Mo.");
  const plaintext = await decryptAttachment(ciphertext, attachment.file);
  return new Blob([plaintext], { type: attachment.mimeType });
}

export async function getRecoveryStatus(client: MatrixClient): Promise<RecoveryStatus> {
  const crypto = client.getCrypto();
  if (!crypto) throw new Error("Le moteur de chiffrement Matrix n'est pas initialisé.");
  const backup = await crypto.checkKeyBackupAndEnable();
  return { backupEnabled: backup !== null, secretStorageReady: await crypto.isSecretStorageReady() };
}

export async function createRecoveryKey(client: MatrixClient): Promise<RecoveryKey> {
  const crypto = client.getCrypto();
  if (!crypto) throw new Error("Le moteur de chiffrement Matrix n'est pas initialisé.");
  return crypto.createRecoveryKeyFromPassphrase();
}

export async function enableKeyBackup(client: MatrixClient, key: RecoveryKey): Promise<void> {
  const crypto = client.getCrypto();
  if (!crypto) throw new Error("Le moteur de chiffrement Matrix n'est pas initialisé.");
  await crypto.bootstrapSecretStorage({
    setupNewKeyBackup: true,
    createSecretStorageKey: async () => key,
  });
}

export async function restoreRoomKeyBackup(client: MatrixClient, encodedRecoveryKey: string): Promise<{ imported: number; total: number }> {
  const crypto = client.getCrypto();
  if (!crypto) throw new Error("Le moteur de chiffrement Matrix n'est pas initialisé.");
  const recoveryKey = decodeRecoveryKey(encodedRecoveryKey.trim());
  try {
    const backup = await crypto.getKeyBackupInfo();
    if (!backup) throw new Error("Aucune sauvegarde de clés de messages n'est disponible sur ce serveur.");
    await crypto.storeSessionBackupPrivateKey(recoveryKey, backup.version);
    const trust = await crypto.isKeyBackupTrusted(backup);
    if (!trust.matchesDecryptionKey) throw new Error("Cette clé ne correspond pas à la sauvegarde de messages.");
    const restored = await crypto.restoreKeyBackup();
    await crypto.checkKeyBackupAndEnable();
    return { imported: restored.imported, total: restored.total };
  } finally {
    recoveryKey.fill(0);
  }
}

export async function getOwnDevices(client: MatrixClient): Promise<MatrixDeviceSummary[]> {
  const crypto = client.getCrypto();
  const userId = client.getUserId();
  if (!crypto || !userId) return [];
  const { devices } = await client.getDevices();
  return Promise.all(devices.map(async (device) => {
    const status = await crypto.getDeviceVerificationStatus(userId, device.device_id);
    return {
      userId,
      deviceId: device.device_id,
      displayName: device.display_name || "Appareil sans nom",
      verified: status?.isVerified() ?? false,
      blocked: status?.blocked ?? false,
      current: device.device_id === client.getDeviceId(),
    };
  }));
}

export async function getUserDevices(client: MatrixClient, userId: string): Promise<MatrixDeviceSummary[]> {
  const crypto = client.getCrypto();
  if (!crypto) throw new Error("Le moteur de chiffrement Matrix n’est pas initialisé.");
  const deviceMap = await crypto.getUserDeviceInfo([userId], true);
  const devices = deviceMap.get(userId);
  if (!devices) return [];
  return Promise.all([...devices.values()].map(async (device) => {
    const status = await crypto.getDeviceVerificationStatus(userId, device.deviceId);
    return {
      userId,
      deviceId: device.deviceId,
      displayName: device.displayName || "Appareil sans nom",
      verified: status?.isVerified() ?? device.verified === DeviceVerification.Verified,
      blocked: status?.blocked ?? device.verified === DeviceVerification.Blocked,
      current: false,
    };
  }));
}

export async function requestDeviceVerification(client: MatrixClient, userId: string, deviceId: string): Promise<VerificationRequest> {
  const crypto = client.getCrypto();
  if (!crypto) throw new Error("Le moteur de chiffrement Matrix n’est pas initialisé.");
  return crypto.requestDeviceVerification(userId, deviceId);
}

export function listenForVerificationRequests(client: MatrixClient, listener: (request: VerificationRequest) => void): () => void {
  client.on(CryptoEvent.VerificationRequestReceived, listener);
  return () => client.off(CryptoEvent.VerificationRequestReceived, listener);
}

export async function acceptVerificationRequest(request: VerificationRequest): Promise<void> {
  await request.accept();
}

export async function beginSasVerification(request: VerificationRequest): Promise<SasChallenge> {
  if (request.phase !== VerificationPhase.Ready) throw new Error("Acceptez d’abord la demande sur les deux appareils.");
  const verifier = await request.startVerification("m.sas.v1");
  const current = verifier.getShowSasCallbacks();
  if (current) return current;
  return new Promise<SasChallenge>((resolve, reject) => {
    const onSas = (sas: SasChallenge) => {
      verifier.off(VerifierEvent.Cancel, onCancel);
      resolve(sas);
    };
    const onCancel = () => {
      verifier.off(VerifierEvent.ShowSas, onSas);
      reject(new Error("La vérification a été annulée par l’un des appareils."));
    };
    verifier.once(VerifierEvent.ShowSas, onSas);
    verifier.once(VerifierEvent.Cancel, onCancel);
  });
}

export function listenForVerificationChanges(request: VerificationRequest, listener: () => void): () => void {
  request.on(VerificationRequestEvent.Change, listener);
  return () => request.off(VerificationRequestEvent.Change, listener);
}

export async function markRoomRead(client: MatrixClient, room: Room): Promise<void> {
  const lastMessage = [...room.timeline].reverse().find((event) => event.getType() === "m.room.message" && event.getId());
  if (lastMessage?.getId()) await client.setRoomReadMarkers(room.roomId, lastMessage.getId()!, lastMessage, lastMessage);
}
