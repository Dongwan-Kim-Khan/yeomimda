// 공개 사이트가 먼저 받는 묶음(find.js, scripts/find_pack.py 가 만듦)이 카드 원본(cards.js)과 어긋나지 않았는지 카드마다 견준다.
//   node scripts/check_find.cjs [site 폴더]        (site.py build --public 뒤에. export_public.py 가 내보낼 때마다 돌린다)
// 보는 것: 검색이 읽는 글(search.js textsOf) · 목록에 보이는 칸 · 글자 카드 겉면의 말 · 바깥 원본 주소 · 영어 글 · card/<id>.json
const fs = require("fs"), path = require("path"), assert = require("assert");
const S = path.resolve(process.argv[2] || path.join(__dirname, "..", "site"));
const read = f => fs.readFileSync(path.join(S, f), "utf8"), w = {};
for (const f of ["cards.js", "find.js", "find_en.js"]) new Function("window", read(f))(w);
const M = require(path.join(S, "search.js")), full = w.MEME_CARDS, F = w.MEME_FIND, cards = M.unpack(F), EN = w.MEME_FIND_EN, enUse = EN.use.split("|");
const mine = M.columns(full.map(M.textsOf)), rows = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v.split("|")])), A = rows(mine), B = rows(F.text), row = (o, i) => Object.fromEntries(Object.keys(o).sort().map(k => [k, o[k][i]]));

// 사이트의 겉면 규칙은 index.html 에서 그대로 떼어 와 쓴다
const html = read("index.html"), part = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); if (i < 0 || j < 0) throw new Error(`index.html 에서 못 찾음: ${i < 0 ? a : b}`); return html.slice(i, j); };
const site = new Function("document", part("const isText =", "function usesHTML(") + part("const playable =", "// 벽에는 작은 그림을 쓴다") + "return { isText, textMeta, hasPlayable, extLink, linkOf, hostOf };")({ addEventListener() {} });
const face = c => { const m = site.textMeta(c), x = site.extLink(c); return { 말: site.isText(c) && [m.t, m.size, m.ar, m.real ? site.hostOf(m.real.src) : (m.ex || {}).situation || ""], 재생: site.hasPlayable(c), 바깥: x ? site.linkOf(x) : null }; };
const seen = c => ({ id: c.id, ko: c.ko, en: c.en || null, meaning: c.meaning, kind: c.kind, status: c.status, region: c.region, level: (c.risk || {}).level, tags: (c.risk || {}).tags || [], issue: !!(c.risk || {}).person_issue,
  timed: !!c.timed, page: !!c.page, no_photo: !!c.no_photo, maker: !!(c.template && c.template.maker), thumb: c.thumb || null, thumb_kind: c.thumb_kind || null, tw: c.tw || null, th: c.th || null });

let bad = 0;
const same = (id, what, a, b) => { try { assert.deepStrictEqual(a, b); } catch { if (++bad <= 8) console.log(`✗ ${id} ${what}\n    카드  ${JSON.stringify(a).slice(0, 300)}\n    묶음  ${JSON.stringify(b).slice(0, 300)}`); } };
same("모두", "장수", full.length, cards.length);
same("모두", "카드 차례 지문(v)", F.v || "없음", EN.v);
full.forEach((c, i) => {
  same(c.id, "검색이 읽는 글", row(A, i), row(B, i));
  same(c.id, "목록 칸", seen(c), seen(cards[i]));
  same(c.id, "겉면", face(c), face(cards[i]));
  same(c.id, "영어", [c.meaning_en || "", (c.use_when_en || []).map(x => M.words(x).join(" ")).join(",")], [EN.mean[i], enUse[i]]);
  same(c.id, "card json", c, JSON.parse(read(`card/${c.id}.json`)));
});
console.log(bad ? `✗ 어긋난 곳 ${bad}군데 — find_pack.py 와 search.js·index.html 의 규칙을 맞추세요` : `카드 ${full.length}장 모두 같음`);
process.exit(bad ? 1 : 0);
