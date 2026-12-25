// 검색어 기록(seen.js)과 밈 부탁(ask.js)이 같이 쓰는 것.
// 저장하는 것은 날짜(한국 시간)와 검색어, 연 카드뿐이다(표는 ../schema.sql). 주소(IP)·쿠키·기기 정보는 저장하지 않는다.
const BUSY = new Map();        // 한 곳에서 너무 자주 보내는 것만 막으려고 메모리에 잠깐 둔다. 어디에도 적지 않는다
const PER_MIN = 40;

export const json = (o, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });

export const today = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);

/** 글 다듬기: 줄바꿈·겹친 빈칸을 없애고 길이를 자른다 */
export const text = (s, max) => [...String(s ?? "").normalize("NFC").replace(/[\u0000-\u001f\u007f\u200b-\u200f\u2028\u2029\ufffd]+/g, " ").replace(/\s+/g, " ").trim()].slice(0, max).join("");

/** 전화번호·메일 주소처럼 보이는 말은 남기지 않는다 */
export const looksPrivate = s => /\S@\S|\d[\d\s.-]{7,}\d/.test(s);

/** 보낸 것을 읽는다 → [내용, 못 읽었을 때 돌려줄 답] */
export async function read(request, env) {
  if (!env.DB) return [null, json({ ok: false }, 503)];                                                     // 저장하는 곳을 안 묶은 배포(내려받아 따로 올린 것 등)
  if (request.headers.get("origin") !== new URL(request.url).origin) return [null, json({ ok: false }, 403)];
  const who = request.headers.get("cf-connecting-ip") || "?", now = Date.now(), b = BUSY.get(who);
  if (b && now - b.t < 60000) {
    if (++b.n > PER_MIN) return [null, json({ ok: false }, 429)];
  } else {
    if (BUSY.size > 5000) BUSY.clear();
    BUSY.set(who, { t: now, n: 1 });
  }
  const raw = await request.text();
  if (raw.length > 2000) return [null, json({ ok: false }, 413)];
  try {
    const o = JSON.parse(raw);
    return o && typeof o === "object" ? [o, null] : [null, json({ ok: false }, 400)];
  } catch {
    return [null, json({ ok: false }, 400)];
  }
}
