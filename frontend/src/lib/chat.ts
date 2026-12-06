// Pure helpers for the chat UI (no React), so lib/chat.test.ts can check them with plain node.

export interface Source {
  name: string; // the stored file name, also the key for GET /rag/pdf/{name}
  pages: number[];
}

// Must match SOURCES_HEADING in backend/app/chat/analysis.py.
const SOURCES_HEADING = "\n\n**Sources:**\n";

/** Splits a reply into its text and the backend's Sources footer, and turns inline
 * "[Source: file, Chunk: N]" citations into "[n]" pointing at the matching chip. */
export function splitSources(content: string): { body: string; sources: Source[] } {
  const [text, footer = ""] = content.split(SOURCES_HEADING);
  const sources = footer
    .split("\n")
    .map((line) => line.match(/^\d+\. (.+?)(?:, p\. ([\d, ]+))?$/))
    .filter((m) => m !== null)
    .map((m) => ({ name: m[1], pages: m[2] ? m[2].split(",").map(Number) : [] }));
  const body = text.replace(/\s*\[Source: ([^,\]]+)[^\]]*\]/g, (_, name: string) => {
    const n = sources.findIndex((s) => s.name === name.trim()) + 1;
    return n ? ` [${n}]` : "";
  });
  return { body, sources };
}

/** Which sidebar group a chat's last activity falls in, by calendar day. */
export function dateGroup(updatedAt: string, now = new Date()): "Today" | "Yesterday" | "Last 7 days" | "Older" {
  const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const days = Math.round((startOfDay(now) - startOfDay(new Date(updatedAt))) / 86_400_000);
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7) return "Last 7 days";
  return "Older";
}
