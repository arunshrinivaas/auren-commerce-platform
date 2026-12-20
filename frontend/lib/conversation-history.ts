export interface SharedConversationEntry {
  id: string;
  role: "user" | "assistant";
  content: string;
  source: "assistant" | "concierge";
  createdAt: string;
}

const STORAGE_KEY = "auren_shared_conversation_v1";
const MAX_ENTRIES = 20;

export function readSharedConversation(): SharedConversationEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? (parsed as SharedConversationEntry[]) : [];
  } catch {
    return [];
  }
}

export function appendSharedConversation(
  entries: SharedConversationEntry[]
): SharedConversationEntry[] {
  if (typeof window === "undefined") return entries;
  const next = [...readSharedConversation(), ...entries].slice(-MAX_ENTRIES);
  try {
    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    window.dispatchEvent(new CustomEvent("auren:conversation-updated"));
  } catch {
    // ignore storage quota errors
  }
  return next;
}

export function clearSharedConversation(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(STORAGE_KEY);
    window.dispatchEvent(new CustomEvent("auren:conversation-updated"));
  } catch {
    // ignore
  }
}
