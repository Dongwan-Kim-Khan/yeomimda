// POST /api/ask  {q, lang}      → '이 밈 넣어 주세요' 한 번. 같은 말은 횟수만 는다. 돌려주는 n = 지금까지 부탁받은 횟수
//                {q, note}      → 부탁하면서 덧붙인 말(어디서 봤는지)
import { json, read, text, today } from "./_lib.js";

export async function onRequestPost({ request, env }) {
  const [b, stop] = await read(request, env);
  if (stop) return stop;
  const q = text(b.q, 60), note = text(b.note, 200), day = today();
  const k = q.toLowerCase().replace(/\s+/g, "");
  if (!k) return json({ ok: false }, 400);
  try {
    if (note) {
      await env.DB.prepare("INSERT INTO ask_note (k, note, day) VALUES (?, ?, ?)").bind(k, note, day).run();
      return json({ ok: true });
    }
    const r = await env.DB.prepare("INSERT INTO ask (k, q, lang, first, last) VALUES (?1, ?2, ?3, ?4, ?4) ON CONFLICT (k) DO UPDATE SET n = n + 1, last = ?4 RETURNING n")
      .bind(k, q, b.lang === "en" ? "en" : "ko", day).first();
    return json({ ok: true, n: r.n });
  } catch {
    return json({ ok: false }, 503);
  }
}
