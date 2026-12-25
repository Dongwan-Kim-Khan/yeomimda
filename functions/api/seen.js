// POST /api/seen  {q, found, lang}      → 찾은 말 한 번
//                 {q, pick, rank}       → 그 말로 찾아서 연 카드
import { json, looksPrivate, read, text, today } from "./_lib.js";

export async function onRequestPost({ request, env }) {
  const [b, stop] = await read(request, env);
  if (stop) return stop;
  const q = text(b.q, 60).toLowerCase();
  if (!q || looksPrivate(q)) return json({ ok: true });
  try {
    if (b.pick !== undefined) {
      const id = String(b.pick), rank = Math.max(0, Math.min(999, b.rank | 0));
      if (!/^[A-Za-z0-9-]{1,80}$/.test(id)) return json({ ok: false }, 400);
      await env.DB.prepare("INSERT INTO pick (day, q, id, rank) VALUES (?, ?, ?, ?) ON CONFLICT (day, q, id) DO UPDATE SET n = n + 1").bind(today(), q, id, rank).run();
    } else {
      const found = Math.max(0, Math.min(3, b.found | 0));
      await env.DB.prepare("INSERT INTO seen (day, q, found, lang) VALUES (?, ?, ?, ?) ON CONFLICT (day, q, found, lang) DO UPDATE SET n = n + 1").bind(today(), q, found, b.lang === "en" ? "en" : "ko").run();
    }
    return json({ ok: true });
  } catch {
    return json({ ok: false }, 503);
  }
}
