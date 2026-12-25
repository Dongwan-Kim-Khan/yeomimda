/* 여밈다 검색 (12/22): 서버도 언어 모델도 없이 브라우저에서 낱말로 찾는다.
   사이트(index.html)와 시험(node)이 같은 파일을 쓴다.

   찾는 순서
   1. 이름·별명          통째로 같으면 맨 앞
   2. 꼬리표             labels.see(보이는 것) · topic(갈래) · from(나온 곳) · find(찾는 말) · 감정 · 상황
   3. 말 사전            search_words.json — '똥개·댕댕이·dog'은 모두 '강아지' 묶음. 친 말과 카드의 말이 같은 묶음이면 맞은 것으로 친다
   4. 뜻·쓸 때·사용 예    글 속 낱말 (점수 낮게)
   아무것도 안 맞는 낱말은 한/영 전환 실수 → 초성 → 붙여 쓴 말 가르기 → 오타 순으로 풀어 본다. */
(function (root, make) {
  if (typeof module === "object" && module.exports) module.exports = make();
  else root.MemeSearch = make();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // ─── 글자 다루기 ───
  const EASY = /^[가-힣a-z0-9]*$/;                               // 대부분은 이미 깨끗한 말이라 무거운 정규식을 건너뛴다
  // 흔히 섞어 쓰는 맞춤법은 한 가지로 본다: 거에요=거예요 · 됬다=됐다 · 되요=돼요
  const LAX = /예요|됬|되요/, lax = s => LAX.test(s) ? s.replace(/예요/g, "에요").replace(/됬/g, "됐").replace(/되요/g, "돼요") : s;
  const norm = s => { s = String(s ?? ""); return lax(EASY.test(s) ? s : s.normalize("NFC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "")); };
  const words = s => lax(String(s ?? "").normalize("NFC").toLowerCase()).split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  const CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
  const JUNG = ["ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅗㅏ", "ㅗㅐ", "ㅗㅣ", "ㅛ", "ㅜ", "ㅜㅓ", "ㅜㅔ", "ㅜㅣ", "ㅠ", "ㅡ", "ㅡㅣ", "ㅣ"];
  const JONG = ["", "ㄱ", "ㄲ", "ㄱㅅ", "ㄴ", "ㄴㅈ", "ㄴㅎ", "ㄷ", "ㄹ", "ㄹㄱ", "ㄹㅁ", "ㄹㅂ", "ㄹㅅ", "ㄹㅌ", "ㄹㅍ", "ㄹㅎ", "ㅁ", "ㅂ", "ㅂㅅ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"];
  const isSyl = ch => ch >= "가" && ch <= "힣";
  function jamo(s) {
    let out = "";
    for (const ch of s) {
      if (!isSyl(ch)) { out += ch; continue; }
      const k = ch.charCodeAt(0) - 0xac00;
      out += CHO[Math.floor(k / 588)] + JUNG[Math.floor((k % 588) / 28)] + JONG[k % 28];
    }
    return out;
  }
  /** 색인 통 이름: 첫 글자의 초성+중성 앞 낱자 (한글이 아니면 첫 글자) */
  const firstOf = f => { if (!isSyl(f[0])) return f[0]; const k = f.charCodeAt(0) - 0xac00; return CHO[Math.floor(k / 588)] + JUNG[Math.floor((k % 588) / 28)][0]; };
  const chosung = s => [...s].map(ch => isSyl(ch) ? CHO[Math.floor((ch.charCodeAt(0) - 0xac00) / 588)] : ch).join("");

  // 한/영 전환을 안 하고 친 글자 → 한글 ('ehdro' → '똥개'는 'Ehdro')
  const KEY = { q: "ㅂ", w: "ㅈ", e: "ㄷ", r: "ㄱ", t: "ㅅ", y: "ㅛ", u: "ㅕ", i: "ㅑ", o: "ㅐ", p: "ㅔ", a: "ㅁ", s: "ㄴ", d: "ㅇ", f: "ㄹ", g: "ㅎ", h: "ㅗ", j: "ㅓ", k: "ㅏ", l: "ㅣ", z: "ㅋ", x: "ㅌ", c: "ㅊ", v: "ㅍ", b: "ㅠ", n: "ㅜ", m: "ㅡ", Q: "ㅃ", W: "ㅉ", E: "ㄸ", R: "ㄲ", T: "ㅆ", O: "ㅒ", P: "ㅖ" };
  function fromKeys(raw) {
    const js = [...raw].map(ch => KEY[ch] || KEY[ch.toLowerCase()]);
    if (js.some(x => !x)) return "";
    const V = x => JUNG.includes(x);
    let out = "", k = 0;
    while (k < js.length) {
      const c = CHO.indexOf(js[k]);
      if (c < 0 || !V(js[k + 1])) return "";              // 글자로 안 되면 영어로 친 말이다
      let v = js[k + 1]; k += 2;
      if (js[k] && V(js[k]) && JUNG.includes(v + js[k])) v += js[k++];
      let j = "";
      if (js[k] && !V(js[k]) && JONG.includes(js[k]) && !(js[k + 1] && V(js[k + 1]))) {
        j = js[k++];
        if (js[k] && !V(js[k]) && JONG.includes(j + js[k]) && !(js[k + 1] && V(js[k + 1]))) j += js[k++];
      }
      out += String.fromCharCode(0xac00 + c * 588 + JUNG.indexOf(v) * 28 + JONG.indexOf(j));
    }
    return out;
  }

  /** 거꾸로, 한글 자판으로 친 영어: 'ㅗ디ㅣㅐ' → 'hello' */
  const BACK = Object.fromEntries(Object.entries(KEY).map(([k, v]) => [v, k.toLowerCase()]));
  const toKeys = w => { const js = [...jamo(w)].map(ch => BACK[ch]); return js.every(Boolean) ? js.join("") : ""; };

  // 오타 거리: 글자를 낱자로 풀어 센다. 소리·자리가 가까운 낱자(ㅈ-ㅉ, ㅐ-ㅔ, ㅗ-ㅓ)는 반만 센다
  const NEAR = new Set();
  for (const g of ["ㄱㄲㅋ", "ㄷㄸㅌ", "ㅂㅃㅍ", "ㅈㅉㅊ", "ㅅㅆ", "ㅐㅔㅒㅖ", "ㅏㅑ", "ㅓㅕ", "ㅗㅛ", "ㅜㅠ", "ㅗㅓ", "ㅏㅓ", "ㅜㅡ"]) for (const a of g) for (const b of g) if (a !== b) NEAR.add(a + b);
  function typoDist(a, b, max) {
    const n = a.length, m = b.length;
    if (Math.abs(n - m) > max) return max + 1;
    let prev = Array.from({ length: m + 1 }, (_, j) => j);
    for (let i = 1; i <= n; i++) {
      const cur = [i];
      let low = i;
      for (let j = 1; j <= m; j++) {
        const sub = a[i - 1] === b[j - 1] ? 0 : NEAR.has(a[i - 1] + b[j - 1]) ? 0.5 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + sub);
        if (cur[j] < low) low = cur[j];
      }
      if (low > max) return max + 1;
      prev = cur;
    }
    return prev[m];
  }

  // 토씨·꼬리 떼기: '강아지가' → '강아지', '합격했어요' → '합격'. 뗀 말은 후보일 뿐이라 원래 말도 늘 같이 찾는다
  const TAILS = ["이라고는", "했습니다", "했을때", "했는데", "합니다", "이라고", "이라도", "이라는", "이라서", "에서는", "에서도", "에게는", "한테는", "으로는", "으로도", "까지도", "하려고", "하려다", "하면서", "했어요", "했다가", "되면서", "됐어요", "했던", "했다", "했어", "했음", "했네", "했지", "하는", "하고", "해서", "하다", "하면", "하니", "하자", "하기", "해요", "해야", "할때", "한테", "된다", "됐다", "됐어", "됐음", "되는", "되면", "되고", "당함", "당한", "당해", "라고", "라는", "에서", "에게", "께서", "으로", "까지", "부터", "처럼", "보다", "마다", "조차", "마저", "밖에", "이랑", "이나", "이고", "이며", "이야", "이다", "이요", "인데", "이네", "이지", "하게", "스런", "은", "는", "이", "가", "을", "를", "에", "의", "도", "만", "로", "와", "과", "랑", "나", "요", "야", "고", "께", "함", "한", "할", "해", "됨", "된", "인", "들"];
  // 한 글자라도 그 뜻이 뚜렷한 말. ONE_TEXT는 글 속에서도 찾는다(나머지는 꼬리표에서만 — '새'가 '새로운'에 걸리지 않게)
  const ONE = new Set("돈술밥집잠춤빵비꿈똥총책폰약빚랩썸팬땀욕곰닭소뱀용별달왕불꽃개쥐말눈배차손코입피김국죽콩칼물새귀화운복벌죄헐짱굿롤봄산절강섬문밤떡회옷키살힘형딸꿀뻥꽝핵흥멍멋맛땅숲뼈목발방앱검종북컵병펜햄껌낮벽끝");
  const ONE_TEXT = new Set("돈술밥집잠춤빵비꿈똥총책폰약빚랩썸팬땀욕");
  const ONE_TAIL = new Set("은 는 이 가 을 를 에 의 도 만 로 와 과 랑 이랑 이나 에서 까지 처럼 보다".split(" "));       // 한 글자 말엔 토씨만 떼기('새해' → 새 X, '코인' → 코 X)
  const TAIL_BY = new Map();
  TAILS.forEach(t => { const k = t[t.length - 1]; if (!TAIL_BY.has(k)) TAIL_BY.set(k, []); TAIL_BY.get(k).push(t); });
  const formCache = new Map();
  function forms(w) {
    let out = formCache.get(w);
    if (out) return out;
    out = [w];
    let cur = w;
    for (let r = 0; r < 2 && cur.length > 1; r++) {
      const t = (TAIL_BY.get(cur[cur.length - 1]) || []).find(x => cur.endsWith(x) && (cur.length - x.length >= 2 || (cur.length - x.length === 1 && ONE.has(cur[0]) && ONE_TAIL.has(x))));
      if (!t) break;
      cur = cur.slice(0, -t.length);
      if (!out.includes(cur)) out.push(cur);
    }
    if (out.length < 2 && w.length > 3 && DOING.test(w)) { const n = noun(w); if (n) out.push(n); }
    formCache.set(w, out);
    return out;
  }

  // 활용형: '젖음' = '젖었는데' = '젖은', '졸려' = '졸린' = '졸리다'. 낱자로 풀어 말끝을 떼고 남은 줄기가 같으면 같은 말로 친다
  const isV = ch => JUNG.includes(ch);
  const list = s => s.split(" ").map(x => jamo(x === "_" ? "" : x));
  const E_SHORT = [...list("_ 서 서도 도 야 야지 야함 요 버린 버려 버렸다 버림 봐 줘 주는 준 줌 주세요 달라고 달라 지는 지고 진 짐 있는 있다 있음 가 간 감 가는 가고 갈 갔다 갔어 갔음 온 옴 와 오는 왔다 왔어"), ...list("다 다가 다고 다는 어 어요 어도 으면 음 는데 네 네요 지 지만 고 을 을때 던 던데 더니 습니다 는지 냐 니 나 구나").map(x => "ㅆ" + x)];
  const E_ANY = list("고 고서 고는 고도 고싶다 고싶은 고싶어 고싶을 고싶을때 고싶음 고있는 고있다 고있음 기 기가 기도 기만 기는 게 게도 겠다 겠네 겠어 겠지 겠는데 겠음 거나 거든 던 던데 다 다가 다고 다는 다니 다며 다면 더라 더니 도록 든 든지 듯 듯이 네 네요 냐 냐고 니 니까 나 나요 는 는데 는데도 는다 는다고 는지 는중 는거 는걸 는게 는날 는사람 자 자고 자마자 지 지도 지마 지만 지말고 지않고 지않는 지요 죠 잖아 잖아요");
  const E_SUM = new Set(["ㅇㅓ", "ㅇㅏ", "ㅇㅕ"].flatMap(v => E_SHORT.map(x => v + x)));
  const AFTER_C = new Set([...E_ANY, ...E_SUM, ...list("은 은데 은지 은거 은게 은사람 을 을때 을까 을게 을래 을수록 을뻔 음 음을 으면 으면서 으며 으니 으니까 으려고 으러 으려면 으라고 으세요 습니다")]);
  const AFTER_V = new Set([...E_ANY, ...E_SUM, ...list("ㄴ ㄴ데 ㄴ다 ㄴ다고 ㄴ거 ㄴ게 ㄴ사람 ㄹ ㄹ때 ㄹ까 ㄹ게 ㄹ래 ㄹ수록 ㄹ뻔 ㅁ ㅁ을 ㅂ니다 면 면서 며 려고 려면 러 라고 세요")]);
  const AFTER_OU = new Set(["ㅓ", "ㅏ"].flatMap(v => E_SHORT.map(x => v + x))), SHORT = new Set(E_SHORT);
  const okEnd = (stem, rest) => {
    const last = stem[stem.length - 1];
    if (!isV(last)) return AFTER_C.has(rest);
    if (last === "ㅗ" || last === "ㅜ") return AFTER_V.has(rest) || AFTER_OU.has(rest);
    return AFTER_V.has(rest) || ("ㅏㅓㅐㅔㅕ".includes(last) && rest !== "" && SHORT.has(rest));      // 혼나+았 = 혼났
  };
  // '취소됐을'·'합격했다던데'처럼 하다·되다·받다·당하다·시키다가 붙은 말 → 앞의 이름씨 (두 글자부터)
  const DOING = /^..+[하한할함합했해되된될됨됩됐돼당받시]/;
  const DO = [["ㅎㅏ", okEnd], ["ㄷㅗㅣ", okEnd], ["ㄷㅏㅇㅎㅏ", okEnd], ["ㅂㅏㄷ", okEnd], ["ㅅㅣㅋㅣ", okEnd], ["ㄷㅡㄹㅣ", okEnd], ["ㄷㅐ", okEnd], ["ㅎㅐ", 0], ["ㄷㅗㅐ", 0], ["ㄷㅡㄹㅕ", 0], ["ㄷㅏㅇㅎㅐ", 0], ["ㅂㅏㄷㅇㅏ", 0], ["ㅅㅣㅋㅕ", 0]];
  const doing = r => DO.some(([s, ok]) => r.startsWith(s) && (ok ? ok(s, r.slice(s.length)) : SHORT.has(r.slice(s.length))));
  function noun(w) {
    for (let k = 2; k < w.length; k++) if (doing(jamo(w.slice(k)))) return w.slice(0, k);
    return "";
  }
  /** 말 사전의 '아파~'가 낱말의 앞부분과 같을 때 정말 그 말의 활용형인가: 아파서·아팠다 O, 아파트 X / 하이~ → 하이톤 X. b·sj = 사전 말과 그 낱자 */
  const MORE = new Set([...TAILS, ..."히 님 예요 이에요 입니다 입니까 이라니 이라며 이라면 이었다 였다 였던 같은 같이 같다 스럽게 스러운 스럽다 스러워 적인 적으로 이란 란 콘 짤 밈 각 중 때 충 러 녀 남 용".split(" ")]);
  function inflects(b, sj, w, wj) {
    const r = wj.slice(sj.length);
    if (!r || okEnd(sj, r)) return true;
    if (!w.startsWith(b)) return false;                        // 받침으로 이어진 꼴(졸리+ㄴ)은 말끝이 맞아야 한다
    const x = w.slice(b.length);
    if (b.length === 1) return ONE_TAIL.has(x);
    return MORE.has(x) || (!isV(sj[sj.length - 1]) && x.length <= 2) || /^[우운움울웠워]/.test(x) || doing(r);
  }
  /** 말 → 줄기들(낱자). 첫 글자는 통째로 남아야 하고, '가다'처럼 받침 없는 한 글자 줄기는 너무 흔해서 뺀다 */
  function stems(w) {
    if (!/^[가-힣]{2,}$/.test(w)) return [];
    const j = jamo(w), out = new Set();
    for (let k = Math.max(3, jamo(w[0]).length); k < j.length; k++) {
      const s = j.slice(0, k), rest = j.slice(k);
      if (okEnd(s, rest)) out.add(s);
      if (s.endsWith("ㅕ") && SHORT.has(rest)) out.add(s.slice(0, -1) + "ㅣ");
      if (/ㄹㄹ[ㅏㅓ]$/.test(s) && SHORT.has(rest)) out.add(s.slice(0, -2) + "ㅡ");
    }
    if (j.endsWith("ㅕ") && w.length >= 2) out.add(j.slice(0, -1) + "ㅣ");
    if (/ㄹㄹ[ㅏㅓ]$/.test(j)) out.add(j.slice(0, -2) + "ㅡ");
    return [...out].filter(s => s.length >= 3);
  }

  // 검색어에서 찾는 데 도움이 안 되는 말
  const MEDIA = new Set("밈 짤 짤방 움짤 짤들 밈들 사진 이미지 동영상 영상 클립 모음 추천 뜻 의미 유래 뭐임 뭐야 뭐지 나오는 나온 들어간 관련 관련된 찾기 찾아줘 알려줘 보여줘 있나요 gif gifs meme memes pic pics image images video videos the a an of is to in on my me for and when you i im".split(" "));
  // 밈 이름 뒤에 붙여 치는 말('○○ 원본', '○○ 이란', '○○ 밈 디시'). 떼고 남은 말이 어떤 밈의 이름 그대로면 그 밈이 맨 앞.
  // 12/25 구글 자동완성 1,100개로 재 보니 이런 말이 붙은 검색어에서 이름을 못 알아보는 일이 많았다. ASK3은 그 자체로 찾는 말이기도 해서 이름이 세 글자부터
  const ASK = new Set("밈 짤 짤방 움짤 뜻 의미 유래 어원 원본 출처 정체 이란 란 무슨뜻 뭐임 뭐야 뭐지 누구 해석 예시 전문 모음 드립 시리즈 풀버전 레전드 실제 디시 더쿠 위키 나무위키 유튜브 틱톡 인스타 트위터 만들기 템플릿 이모티콘 디시콘 사진 이미지 영상 동영상 브금 bgm 음원 1시간 발음 반응 몇화 meaning meme memes origin original template video sound".split(" "));
  const ASK3 = new Set("노래 가사 대사 이유 춤 댄스 챌린지 커버 배우 만화 웹툰 드라마 광고 영화 게임 작가 가수 개콘 개그콘서트 후기 리뷰 song lyrics".split(" "));
  function asked(ws) {
    let k = ws.length, min = 2;
    while (k > 1 && (ASK.has(ws[k - 1]) || ASK3.has(ws[k - 1]))) if (ASK3.has(ws[--k])) min = 3;
    const s = ws.slice(0, k).join("");
    return k < ws.length && s.length >= min ? s : "";
  }
  // 뜻이 거의 없는 움직씨('당했을'·'됐을'·'있는데')는 활용형까지 약하게 친다
  const LIGHT = new Set();
  for (const [v, a, p] of [["하", "해", "했"], ["되", "돼", "됐"], ["당하", "당해", "당했"], ["받", "받아", "받았"], ["주", "줘", "줬"], ["가", "가", "갔"], ["오", "와", "왔"], ["보", "봐", "봤"], ["놓", "놓아", "놓았"], ["두", "둬", "뒀"], ["버리", "버려", "버렸"], ["나오", "나와", "나왔"], ["생기", "생겨", "생겼"], ["느끼", "느껴", "느꼈"], ["시키", "시켜", "시켰"], ["만들", "만들어", "만들었"], ["쓰", "써", "썼"], ["부리", "부려", "부렸"], ["있", "있어", "있었"], ["없", "없어", "없었"], ["않", "않아", "않았"], ["같", "같아", "같았"], ["싶", "싶어", "싶었"], ["나", "나", "났"], ["들", "들어", "들었"], ["알", "알아", "알았"]]) {
    for (const e of ["는", "는데", "고", "고서", "면", "면서", "게", "기", "지", "지만", "니까", "던", "려고", "는중", "은", "은데", "을", "을때", "음"]) LIGHT.add(v + e);
    for (const e of ["", "서", "도", "야", "요"]) if ((a + e).length > 1) LIGHT.add(a + e);
    for (const e of ["다", "을", "을때", "는데", "던", "어", "어요", "음", "네", "지", "고", "다가"]) LIGHT.add(p + e);
    if ((jamo(v).length === 2 || v.length > 1) && isV(jamo(v).slice(-1))) for (const e of ["ㄴ", "ㄹ", "ㅁ"]) for (const x of ["", "데", "때"]) { const u = v.slice(0, -1) + String.fromCharCode(v.charCodeAt(v.length - 1) + JONG.indexOf(e)) + x; if (u.length > 1) LIGHT.add(u); }
  }
  ["나이", "가지", "보기", "주기", "오면", "나면", "가면", "보면", "나은", "가을", "쓰면", "들고", "알고"].forEach(x => LIGHT.delete(x));
  const STOPQ = "없을 있을 싶다 싶어 싶은 싶을 싶음 했을 했을때 할때 할 때 같을 될 되면 하면 하니까 때문 때문에 날 때마다 중 안 못 잘 더 다 또 왜 뭐 뭔 어떤 어떻게 이런 저런 그런 하는 하고 해서 되는 된 한 것 거 수 좀 막 꼭 내 나 너 그 이 저 벌써 드디어 갑자기 하나도 계속 자꾸 이미 아직 방금 매일 항상 맨날 혹시 제발 결국 역시 분명 아마 괜히 은근 살짝 조금 많이 제일 가장 엄청 완전히 아예 원래 일단 바로 딱 오히려 생각보다".split(" ");
  // 밈 사이트에선 다 웃기다: 다른 말이 같이 있으면 '웃긴'은 거의 안 본다
  const FUN = new Set("웃긴 웃기는 웃긴거 개웃긴 재밌는 재미있는 재밋는 재미난 존잼 funny ㅋㅋ ㅎㅎ ㅠㅠ".split(" "));

  // ─── 카드 글을 검색이 읽는 모양으로 ───
  // 글은 소문자 낱말을 빈칸 하나로 이은 것. 꼬리표·별명은 원래 띄어 쓴 말이었는지도 남긴다: 안 띄어 썼으면 '-'로 잇고(ok-boomer), 띄어 썼는데 낱말이 하나뿐이면 뒤에 빈칸을 둔다. 낱말이 없으면(그림 글자) '-'.
  // 공개 사이트에는 scripts/find_pack.py 가 같은 규칙으로 미리 만들어 보낸다(브라우저가 다듬으면 준비 시간의 1/4이 여기서 든다) → 규칙을 바꾸면 둘 다 바꾼다
  const plainText = s => words(s).join(" ");
  function tagText(s) {
    const ws = words(s);
    return /\s/.test(String(s ?? "")) ? (ws.length > 1 ? ws.join(" ") : (ws[0] || "") + " ") : ws.join("-") || "-";
  }
  function textsOf(c) {
    const L = c.labels || {}, tags = x => (x || []).map(tagText), lines = x => x.map(plainText).filter(Boolean);
    return {
      al: (c.aliases || []).filter(Boolean).map(tagText), see: tags(L.see), from: tags(L.from), topic: (L.topic || []).flatMap(x => String(x).split("·").map(tagText)),
      emo: tags(c.emotion), sit: tags(L.situations), find: tags(L.find), who: lines([...(L.people || []), ...(L.works || []), c.who]),
      use: lines(c.use_when || []), vari: lines((c.variants || []).filter(v => v && v.use !== false).map(v => v.text)), look: plainText(c.look), etc: [plainText(c.line), plainText(c.source)].filter(Boolean).join(" "),
    };
  }
  /** 여러 장의 글을 칸마다 긴 글 하나로: 카드는 '|', 한 카드의 낱개들은 ','로 잇는다 (find.js 의 text 와 같은 모양) */
  const columns = ts => Object.fromEntries(Object.keys(ts[0] || {}).map(k => [k, ts.map(t => String(t[k])).join("|")]));
  /** 공개 사이트가 먼저 받는 묶음(find.js) → 목록에 보이는 칸만 있는 카드들(lite). 나머지 글은 카드를 열 때 card/<id>.json 으로 채운다 */
  function unpack(F) {
    const KIND = { s: "scene", i: "image", o: "sound", l: "line", f: "format" }, STATUS = { n: "now", s: "steady", c: "classic", x: "stale" }, REGION = { k: "kr", g: "global" }, LEVEL = { l: "low", m: "mid", h: "high" };
    const B64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_", thumbs = F.thumb.split(" ");
    return F.id.split(",").map((id, i) => {
      const f = B64.indexOf(F.flag[i]), t = thumbs[i], thumb_kind = !t ? null : !t.includes("/") ? "cover" : t.startsWith("https://media.giphy.com/") ? "giphy" : "template", wide = thumb_kind === "cover" || thumb_kind === "giphy";
      const c = {
        id, lite: 1, ko: F.ko[i], en: F.en[i] || null, meaning: F.mean[i], kind: KIND[F.kind[i]], status: STATUS[F.status[i]], region: REGION[F.region[i]],
        risk: { level: LEVEL[F.level[i]], tags: F.tags[i] || [], person_issue: !!(f & 8) }, timed: !!(f & 1), no_photo: !!(f & 4),
        thumb: thumb_kind === "cover" ? `https://i.ytimg.com/vi/${t}/hqdefault.jpg` : t || null, thumb_kind, tw: wide ? 16 : null, th: wide ? 9 : null,
        template: f & 16 ? { maker: 1 } : null, media: f & 32 ? [{ yt: 1 }] : F.ext[i] ? [{ url: F.ext[i] }] : [],
      };
      if (f & 2) c.page = 1;
      const [k, text, more] = F.cap[i] || [];                    // 글자 카드 겉면에 적을 말
      if (k === 0) c.variants = [{ text, src: "https://" + more }];
      else if (k === 1) c.edit = { example: { text, situation: more } };
      else if (k === 2) c.line = text;
      return c;
    });
  }
  const JOINT = /[ -]/, cutUp = z => (z.includes(" ") || z.includes("-") ? z.split(JOINT).filter(Boolean) : z ? [z] : []), solid = z => lax(z.replace(/[ -]/g, ""));

  // 카드 칸마다 [그 말이 그대로 있을 때, 말 사전으로 이어질 때] 무게
  const W = { name: [5, 3.4], alias: [4.6, 3.2], see: [5, 5], see2: [4.5, 4.4], from: [5, 4.6], part: [4, 1], who: [4.4, 1.8], topic: [4.2, 4.2], emo: [4.4, 4.4], sit: [3.5, 3.2], find: [3.3, 3], mean: [2.6, 2.2], use: [2.2, 2], vari: [1.5, 1.1], look: [1.6, 1.2] };
  // 제목의 한 토막(part)은 그대로 쳤을 때만: '놀라운 토요일'은 '놀람' 밈이 아니다. 이 말들은 제목이 아니라 갈래라 괜찮다
  const SRC = new Set("뉴스 드라마 광고 릴스 쇼츠 이모티콘 월드컵 올림픽 예능 만화 웹툰 애니 영화 시트콤 홈쇼핑 게임쇼 토크쇼 시상식 청문회".split(" "));
  const FIELD = Object.fromEntries(Object.keys(W).map((k, n) => [k, 1 << n]));
  const SEE = FIELD.see | FIELD.see2;
  const ERA = { now: 0.3, steady: 0.2, classic: 0.1, stale: -1 };
  const SAME = 0.94, KIND = 0.8, CLOSE = 0.42, CONJ = [3.4, 0.85], LONG = [4.8, 0.95], TITLE = [0.5, 0.35, 0.35];     // TITLE: 이름에 그 말 그대로 · 그 말로 시작 · 같은 뜻 말
  const bits = x => { let n = 0; while (x) { x &= x - 1; n++; } return n; };
  const now = () => (typeof performance !== "undefined" ? performance.now() : Date.now());

  /** 색인은 step(ms)로 조금씩 만들 수 있다(화면이 안 멎게). 다 되기 전에 찾으면 그 자리에서 마저 만든다 */
  function create(CARDS, DICT, opt) {
    const N = CARDS.length, D = DICT || [];
    const STOP = new Set([...((opt && opt.stop) || []), ...STOPQ].map(norm));

    // ─── 말 사전: [대표말, 같은 말, 종류, 가까운 말, 영어, 작품 묶음인가]  (한 칸 안은 쉼표로 이은 글, ~는 활용형 앞부분) ───
    const exact = new Map(), pre = new Map(), groups = [];
    let maxPre = 0;
    function addGroup(gid) {
      const g = D[gid], list = [];
      const put = (w, tier, en) => {
        const stem = w.endsWith("~"), b = norm(w);
        if (!b) return;
        const j = stem ? jamo(b) : "";
        const phrase = /\s/.test(w), m = stem ? pre : exact, k = stem ? j : b;
        list.push({ b, j, stem, tier, en, phrase });
        if (stem && k.length > maxPre) maxPre = k.length;
        const at = m.get(k);                                     // to: [묶음, 가까운 정도]들
        if (!at) m.set(k, { len: b.length, b, phrase, to: [[gid, tier]] });
        else { const x = at.to[at.to.length - 1]; if (x[0] !== gid) at.to.push([gid, tier]); else if (x[1] < tier) x[1] = tier; }
      };
      put(g[0].trim(), 1);
      [[1, SAME], [2, KIND], [3, CLOSE], [4, SAME]].forEach(([k, tier]) => String(g[k] || "").split(",").forEach(w => w.trim() && put(w.trim(), tier, k === 4)));
      groups.push({ head: g[0], hb: norm(g[0]), work: !!g[5], list });
    }
    /** 말 → 묶음들 Map(번호 → 가까운 정도). rest: 활용형 앞부분 뒤에 남아도 되는 글자 수 */
    function groupsOf(w, out = new Map(), mul = 1, rest = 9) {
      const add = m => { if (m) m.to.forEach(([g, t]) => { if ((out.get(g) || 0) < t * mul) out.set(g, t * mul); }); };
      add(exact.get(w));
      const j = jamo(w);
      for (let k = Math.min(maxPre, j.length); k >= 4; k--) { const p = pre.get(j.slice(0, k)); if (p && w.length - p.len <= rest && (p.phrase || inflects(p.b, j.slice(0, k), w, j))) add(p); }
      return out;
    }

    // ─── 카드 색인: 말 → 카드들 {i, d(그대로), c(사전으로), b(칸 비트)} ───
    // 카드 글을 한 번 훑어 낱말의 '자리'만 첫 글자별 통에 담아 둔다. 낱말을 잘라 내고, 꼬리를 떼고(forms), 카드마다 무게를 모으는 일은 그 글자로 시작하는 말을 처음 찾을 때 통 하나씩 한다.
    // 다 미리 하면 느린 폰에서 6초가 걸리는데, 한 번 찾는 데 쓰는 건 1,500통 가운데 수십 통이다 (12/25)
    let text = opt && opt.text, names = [], flat = new Array(N);  // text: 칸 → 긴 글 (columns). 안 받았으면 카드에서 만든다
    const post = new Map(), nameSet = new Map(), nameTok = new Map(), titleTok = new Map(), sents = new Array(N), rowsOf = {};
    /** 카드 한 장의 칸 하나를 낱개들로 */
    const items = (k, i) => { const x = (rowsOf[k] || (rowsOf[k] = text[k].split("|")))[i]; return x ? x.split(",") : []; };
    // 한 글자 말을 받는 규칙. TEXT 글(ONE_TEXT만) · LAST 꼬리표의 끝 낱말 · ONLY 꼬리표가 그 낱말뿐 · NEVER 꼬리표의 앞 낱말 · WHOLE 꼬리표 통째(꼬리도 안 뗀다) · NAME 이름
    const TEXT = 0, LAST = 1, ONLY = 2, NEVER = 3, WHOLE = 4, NAME = 5;
    const kinds = [], kind = (src, key, mul, rule) => kinds.push([text[src], W[key], FIELD[key], mul, rule]) - 1;      // 어느 글의 어떤 칸인가·곱·규칙 → 번호
    const bins = [], kin1 = new Map();                            // 글자 번호 → 통 · 초성+중성 → 그렇게 시작하는 글자들 ('ㄱㅏ' → 가·강·각…)
    function binOf(ch) {
      const f = String.fromCharCode(ch), k = firstOf(f);
      if (!kin1.has(k)) kin1.set(k, []);
      kin1.get(k).push(f);
      return (bins[ch] = { p: [], i: [], n: [], forms: null });
    }
    /** s 의 p 자리에서 시작하는 낱말을 통에 (ch: 통이 될 첫 글자) */
    function drop(s, p, i, n, ch = s.charCodeAt(p)) {
      const b = bins[ch] || binOf(ch);
      b.p.push(p); b.i.push(i); b.n.push(n);
    }
    const BAR = 124, COMMA = 44, SPACE = 32, DASH = 45;           // '|' ',' ' ' '-'
    const endAt = (s, p, whole) => { for (; p < s.length; p++) { const ch = s.charCodeAt(p); if (ch === BAR || ch === COMMA || (!whole && (ch === SPACE || ch === DASH))) break; } return p; };
    function open(f) {
      const b = bins[f.charCodeAt(0)];
      if (!b || b.forms) return b;
      b.forms = [];
      const cur = new Map();                                     // 지금 카드의 말 → [d, c, 칸 비트]
      const hit = (f, w, bit, mul) => {
        const x = cur.get(f), d = w[0] * mul, c = w[1] * mul;
        if (!x) cur.set(f, [d, c, bit]); else { if (x[0] < d) x[0] = d; if (x[1] < c) x[1] = c; x[2] |= bit; }
      };
      for (let q = 0; q < b.p.length;) {
        const i = b.i[q];
        for (; q < b.p.length && b.i[q] === i; q++) {
          const [s, w, bit, mul, rule] = kinds[b.n[q]], one = s.slice(b.p[q], endAt(s, b.p[q], rule === WHOLE));
          if (rule === WHOLE) { hit(solid(one), w, bit, mul); continue; }
          const fs = forms(one);
          for (let k = 0; k < fs.length; k++) {
            const f = fs[k];
            if (f.length === 1) {
              if (rule === NAME) { if (!k) hit(f, [2, 1], bit, 1); continue; }
              if (!(rule === TEXT ? !k && ONE_TEXT.has(f) : rule === ONLY || (rule === LAST && !k && f !== "봄"))) continue;
            }
            hit(f, w, bit, k ? mul * 0.97 : mul);
          }
        }
        cur.forEach((x, f) => {
          const more = 0.1 * Math.min(3, bits(x[2]) - 1);          // 여러 칸에 같이 나오면 조금 더
          let p = post.get(f);
          if (!p) { post.set(f, (p = { i: [], d: [], c: [], b: [] })); b.forms.push(f); }
          p.i.push(i); p.b.push(x[2]); p.d.push(x[0] + more); p.c.push(x[1] + more);
        });
        cur.clear();
      }
      b.p = b.i = b.n = null;
      return b;
    }
    const get = f => { if (f) open(f); return post.get(f); };

    /** 칸 하나를 읽는 차례. each(s, 낱개 시작, 끝, 카드, 몇째 낱개): 카드 한 장 몫만 읽고 다음 자리를 적어 둔다 */
    function reader(src, each) {
      const s = text[src];
      let p = 0;
      return i => {
        for (let a = p, k = 0; ; p++) {
          const ch = p < s.length ? s.charCodeAt(p) : BAR;
          if (ch !== BAR && ch !== COMMA) continue;
          if (p > a) each(s, a, p, i, k);
          a = p + 1; k++;
          if (ch === BAR) { p++; return; }
        }
      };
    }
    /** 낱말마다 f(시작 자리, 몇째). 낱말 수를 돌려준다 */
    function eachWord(s, a, z, f) {
      let n = 0;
      for (let p = a, inside = false; p < z; p++) {
        const ch = s.charCodeAt(p), gap = ch === SPACE || ch === DASH;
        if (!gap && !inside) f(p, n++);
        inside = !gap;
      }
      return n;
    }
    const none = () => {}, count = (s, a, z) => eachWord(s, a, z, none);
    const prose = (src, key) => { const n = kind(src, key, 1, TEXT); return reader(src, (s, a, z, i) => eachWord(s, a, z, p => drop(s, p, i, n))); };
    /** 꼬리표에 든 낱말들 */
    const wordKinds = (src, key, mul) => ({ never: kind(src, key, mul, NEVER), last: kind(src, key, mul, LAST), only: kind(src, key, mul, ONLY) });
    function tagWords(K, s, a, z, i) {
      const last = count(s, a, z) - 1;
      eachWord(s, a, z, (p, q) => drop(s, p, i, q < last ? K.never : last ? K.last : K.only));
    }
    /** 꼬리표: 통째로 한 번, 띄어 쓴 말이면 낱말마다 또 한 번 */
    const tagKinds = (src, key, mul) => ({ whole: kind(src, key, mul, WHOLE), ...wordKinds(src, key, mul * 0.9), src: kind(src, key, mul * 0.9, TEXT), part: kind(src, "part", mul * 0.9, TEXT) });
    const hasSpace = (s, a, z) => { for (let p = a; p < z; p++) if (s.charCodeAt(p) === SPACE) return true; return false; };
    const tagged = (src, pick) => reader(src, (s, a, z, i, k) => {
      const K = pick(k, i), ch = s.charCodeAt(a);
      if ((s[a] === "예" || s[a] === "되") && count(s, a, z) > 1) drop(s, a, i, K.whole, solid(s.slice(a, z)).charCodeAt(0));      // '예 요리'는 이어 쓰면 '에요리'(맞춤법 맞추기)라 첫 글자가 바뀐다
      else if (ch !== DASH && ch !== SPACE) drop(s, a, i, K.whole);
      if (!hasSpace(s, a, z)) return;
      if (src === "from") eachWord(s, a, z, p => drop(s, p, i, SRC.has(s.slice(p, endAt(s, p))) ? K.src : K.part));
      else tagWords(K, s, a, z, i);
    });
    const oneKind = (src, key) => { const K = tagKinds(src, key, 1); return tagged(src, () => K); };
    // 앞에 적힌 말일수록 그 카드의 중심
    const inOrder = src => { const K = [1, 0.96, 0.9].map(m => tagKinds(src, src, m)); return tagged(src, k => K[k < 2 ? k : 2]); };
    // '보이는 것'을 쳤으면 그게 정말 보이는 카드부터: 글자 카드·소리 카드(앨범 표지)는 조금 뒤로
    const shown = c => c.kind === "sound" ? 0 : !c.thumb || (c.kind === "line" && c.thumb_kind !== "scene" && c.thumb_kind !== "template") ? 1 : 2;
    const seen = () => { const K = [0.84, 0.92, 1].map(m => [tagKinds("see", "see", 1 * m), tagKinds("see", "see", 0.97 * m), tagKinds("see", "see2", 1 * m)]); return tagged("see", (k, i) => K[shown(CARDS[i])][k < 2 ? k : 2]); };
    const nameWords = (src, key, rates) => { const K = rates.map(m => kind(src, key, m, NAME)); return reader(src, (s, a, z, i) => { const n = K[Math.min(3, count(s, a, z)) - 1]; eachWord(s, a, z, p => drop(s, p, i, n)); }); };
    const people = () => { const K = wordKinds("who", "who", 1); return reader("who", (s, a, z, i) => tagWords(K, s, a, z, i)); };
    const readers = () => [
      nameWords("name", "name", [1, 0.94, 0.88]), nameWords("al", "alias", [1, 0.85, 0.75]), seen(), oneKind("from", "from"), oneKind("topic", "topic"), people(), inOrder("emo"), inOrder("sit"), oneKind("find", "find"),
      prose("mean", "mean"), prose("use", "use"), prose("vari", "vari"), prose("look", "look"), prose("etc", "look"),
    ];
    const mark = (m, k, i) => { const x = m.get(k); if (!x) m.set(k, [i]); else if (x[x.length - 1] !== i) x.push(i); };
    function addName(i) {
      const all = [];
      [["name", true], ["al", false]].forEach(([k, main]) => items(k, i).forEach(z => {
        const ws = cutUp(z), b = solid(z);
        if (b && !all.includes(b)) all.push(b);
        for (const w of ws) {
          if (w.length > 2) mark(nameTok, w, i);
          if (main) forms(w).forEach(f => mark(titleTok, f, i));
        }
        if (ws.length > 1) mark(nameTok, b, i);
      }));
      names.push(all);
      all.forEach(n => mark(nameSet, n, i));
    }
    /** 두 낱말짜리 사전 말('돈 없~')은 글에서 통째로 찾는다 */
    const flatOf = i => flat[i] || (flat[i] = { tag: "|" + [...items("find", i), ...items("sit", i)].map(solid).join("|"), use: "|" + items("use", i).map(x => x.replace(/ /g, "")).join("|"), name: "|" + names[i].join("|") });
    function* prepare() {
      for (let g = 0; g < D.length; g++) { addGroup(g); if (!(g & 7)) yield; }
      const own = [], given = text;
      for (let i = 0; i < N; i++) {
        const c = CARDS[i];
        own.push({ name: [c.ko, c.en].filter(Boolean).map(plainText), mean: plainText(c.meaning), ...(given ? {} : textsOf(c)) });
        if (!(i & 7)) yield;
      }
      text = { ...columns(own), ...given };
      for (let i = 0; i < N; i++) { addName(i); if (!(i & 7)) yield; }
      const rs = readers();
      for (let i = 0; i < N; i++) { for (const r of rs) r(i); if (!(i & 7)) yield; }
    }
    /** 찾을 준비는 끝났고, 첫 검색이 할 일(통 열기 등)을 틈날 때 미리 해 둔다 */
    function* ahead() {
      for (let i = 0; i < N; i++) { flatOf(i); if (!(i & 15)) yield; }
      yield* learn();
      for (const fs of [...kin1.values()]) for (const f of fs) { open(f); yield; }
    }
    /** 일감을 ms 동안만 한다(안 주면 끝까지). 다 됐으면 true */
    const worker = job => {
      let done = false;
      return ms => {
        const t0 = now();
        while (!done) {
          done = !!job.next().done;
          if (ms !== undefined && now() - t0 >= ms) break;
        }
        return done;
      };
    };
    const step = worker(prepare()), rest = worker(ahead());      // step: 다 되면 찾을 수 있다 · rest: 그다음 일. 안 해도 되지만 해 두면 첫 검색이 빠르다
    // 영어 글(영어 뜻·쓸 때)은 영어로 찾을 때만 색인한다
    let enPost = null, enLate = false;                             // enLate: 영어 글이 아직 안 와서 못 봤다
    function english() {
      if (enPost) return enPost;
      if (opt && opt.english && !opt.english()) { enLate = true; return new Map(); }
      enPost = new Map();
      CARDS.forEach((c, i) => [[c.meaning_en, 2.4], ...(c.use_when_en || []).map(x => [x, 1.8])].forEach(([s, v]) => words(s).forEach(w => { if (w.length < 3) return; let m = enPost.get(w); if (!m) enPost.set(w, (m = new Map())); if ((m.get(i) || 0) < v) m.set(i, v); })));
      return enPost;
    }
    /** 낱자가 j로 시작하는 색인 말들 ('졸리' → 졸린·졸릴·졸림). b(사전의 '~' 말)를 주면 그 활용형만 */
    function starting(j, b) {
      const out = [];
      for (const ch of kin1.get(CHO.includes(j[0]) && j[1] && isV(j[1]) ? j.slice(0, 2) : j[0]) || []) {
        const c = jamo(ch);
        if (!j.startsWith(c) && !c.startsWith(j)) continue;
        const p = open(ch).forms;
        if (typeof p[0] === "string") p.forEach((f, k) => { p[k] = [jamo(f), f]; });     // 통마다 처음 쓸 때 한 번만 푼다
        for (const x of p) if (x[0].startsWith(j) && (!b || inflects(b, j, x[1], x[0]))) out.push(x[1]);
      }
      return out;
    }
    /** 같은 줄기의 다른 활용형들 ('젖음' → 젖었는데·젖은) → Map(말 → 줄기 길이). 줄기가 길수록(지치-) 틀림없이 같은 말이다 */
    function conj(w) {
      const out = new Map();
      for (const s of stems(w)) {
        const alts = [[s, okEnd]], short = (_, r) => SHORT.has(r);
        if (s.endsWith("ㅣ")) alts.push([s.slice(0, -1) + "ㅕ", short]);
        if (s.endsWith("ㅂ")) alts.push([s.slice(0, -1) + "ㅇㅜ", okEnd]);                  // 무섭다 ↔ 무서운
        if (s.endsWith("ㅇㅜ")) alts.push([s.slice(0, -2) + "ㅂ", okEnd]);
        if (s.endsWith("ㄹㅡ")) alts.push([s.slice(0, -1) + "ㄹㅏ", short], [s.slice(0, -1) + "ㄹㅓ", short]);   // 모르다 ↔ 몰라
        for (const [p, ok] of alts) for (const f of starting(p)) if (f !== w && ok(p, jamo(f).slice(p.length)) && (out.get(f) || 0) < s.length) out.set(f, s.length);
      }
      return out;
    }
    function sentsOf(i) {
      if (!sents[i]) {
        sents[i] = [plainText(CARDS[i].ko), ...items("al", i).filter(z => z.includes(" ")), ...["mean", "use", "find", "sit", "look", "vari"].flatMap(k => items(k, i))]
          .filter(Boolean).map(z => ({ set: new Set(cutUp(z).flatMap(forms)), flat: solid(z) }));
      }
      return sents[i];
    }

    /** 묶음에 드는 말이 달린 카드들 {cards: Map(카드 → 점수), used: 맞은 말들, flats} */
    function cardsOf(gid) {
      const G = groups[gid];
      if (G.got) return G.got;
      const m = new Map(), n = new Map(), used = new Set(), long = [], seen = new Set(), titles = new Set();
      const up = (i, v) => { const o = m.get(i); if (o === undefined || o < v) m.set(i, v); n.set(i, (n.get(i) || 0) + 1); };
      const merge = (f, tier) => { const p = get(f); if (!p || used.has(f)) return; used.add(f); for (let k = 0; k < p.i.length; k++) { up(p.i[k], (G.work && p.b[k] & FIELD.part ? Math.max(p.c[k], 4.1) : p.c[k]) * tier); if (p.b[k] & SEE) seen.add(p.i[k]); } };
      for (const e of G.list) {
        // 가까운 말과 영어('what')는 카드 쪽에선 안 친다. 작품 묶음은 등장인물도 빼고
        if (e.tier < (G.work ? SAME : KIND) || (e.en && !G.work)) continue;
        if (e.phrase) long.push(e);
        else if (e.stem) starting(e.j, e.b).forEach(f => merge(f, e.tier));
        else merge(e.b, e.tier);
      }
      for (const e of long) for (let i = 0; i < N; i++) {
        const x = flatOf(i), v = x.name.includes(e.b) ? W.alias[1] : x.tag.includes(e.b) ? W.find[1] : x.use.includes(e.b) ? W.use[1] : 0;
        if (v) up(i, v * e.tier);
        if (v && e.tier >= SAME && names[i][0].includes(e.b)) titles.add(i);
      }
      for (const e of G.list) if (e.tier >= SAME && !e.phrase && !e.en) { if (e.stem) starting(e.j, e.b).forEach(f => (titleTok.get(f) || []).forEach(i => titles.add(i))); else (titleTok.get(e.b) || []).forEach(i => titles.add(i)); }
      m.forEach((v, i) => m.set(i, v + 0.06 * Math.min(4, n.get(i) - 1)));
      return (G.got = { cards: m, used, flats: long.map(e => e.b), seen: seen.size, titles });
    }

    // ─── 검색어 낱말 하나 ───
    /** 낱말 → {raw, cards: Map(카드 → 0~5점), used, flats, groups, general} 또는 null. only·min: 붙은 말일 때 볼 묶음과 마지막 낱말 앞까지의 글자 수 */
    function term(w, only, min = 0) {
      const fs = forms(w).filter(f => f === w || (f.length > min && (f.length > 1 || ONE.has(f)))), base = fs[fs.length - 1].length >= 2 ? fs[fs.length - 1] : w;
      const m = new Map(), used = new Set(), flats = [];
      const up = (i, v) => { const o = m.get(i); if (o === undefined || o < v) m.set(i, v); };
      let gs = new Map(), tagged = 0, sure = false;
      fs.forEach((f, k) => {
        const p = get(f);
        if (p) { used.add(f); for (let q = 0; q < p.i.length; q++) { up(p.i[q], p.d[q] * (k ? 0.97 : 1)); if (p.c[q] >= 4) tagged++; } }
        groupsOf(f, gs, k ? 0.97 : 1);
      });
      // '사과할 때'처럼 하다·되다가 붙은 말은 동작이다: 같은 뜻 묶음이 있으면 종류로만 걸린 묶음(과일)은 뺀다
      if (!only && fs.length > 1 && /^[하할한했해함되된될됐당]/.test(w.slice(base.length)) && [...gs.values()].some(t => t >= SAME * 0.96)) gs = new Map([...gs].filter(([, t]) => t >= SAME * 0.96));
      if (only) gs = new Map([...gs].filter(([g]) => only.has(g)));
      if (used.size || gs.size) sure = true;
      const common = tagged >= 3 || [...gs].some(([g, t]) => t >= SAME * 0.96 && !groups[g].work);   // 밈 이름이 아니라 흔한 말
      // 이름이 통째로 맞아도 그것만 보여 주면 안 되는 말: 꼬리표에 흔하거나, 묶음의 대표말이거나, 눈에 보이는 것('냥이')
      const general = tagged >= 5 || [...gs].some(([g, t]) => !groups[g].work && (groups[g].hb === base || (t >= SAME * 0.96 && cardsOf(g).seen >= Math.max(5, cardsOf(g).cards.size / 2))));
      let direct = 0;
      m.forEach(v => { if (v >= 4) direct++; });
      const kin = only || exact.has(w) ? new Map() : conj(w);
      kin.forEach((len, f) => { if (used.has(f)) return; const p = post.get(f), [top, mul] = len >= 4 ? LONG : CONJ; for (let q = 0; q < p.i.length; q++) up(p.i[q], Math.min(p.d[q], top) * mul); used.add(f); sure = true; });
      if (/^[a-z]+$/.test(base) && base.length >= 3) { const p = english().get(base); if (p) p.forEach((v, i) => up(i, v)); }
      if (base.length >= 2) {
        const ascii = /^[a-z0-9]+$/.test(base);
        if (!ascii || base.length >= 4) nameTok.forEach((set, t) => {      // 이름 속 한 토막 ('월급' → '월급루팡')
          const at = t.indexOf(base);
          if (at < 0 || t === base) return;
          const r = base.length / t.length, v = 5 * (at === 0 ? (common ? 0.3 : 0.55) + 0.35 * r : base.length >= 3 ? (common ? 0.2 : 0.45) + 0.3 * r : 0.2 + 0.3 * r);
          set.forEach(i => up(i, v));
        });
        for (const f of starting(jamo(base))) if (!used.has(f)) {
          if (!f.startsWith(base) && !inflects(base, jamo(base), f, jamo(f))) continue;      // '모기' → 모깅 X
          const p = post.get(f), close = f.length - base.length <= 1;
          for (let q = 0; q < p.i.length; q++) up(p.i[q], p.d[q] * (close ? 0.6 : 0.4));
          if (close) used.add(f);
        }
      }
      gs.forEach((t, g) => {
        const r = cardsOf(g);
        // 더 좁은 말('런닝맨')로 넓은 묶음('예능')에 닿았을 때: 그 말이 달린 카드가 이미 있거나 묶음이 너무 넓으면 뒤로 민다
        const wide = t < SAME * 0.96 ? (r.cards.size > 40 ? 0.6 : 1) * (direct >= 3 ? 0.5 : direct ? 0.7 : 1) : 1;
        r.cards.forEach((v, i) => up(i, v * t * wide));
        if (t >= KIND * 0.96) { r.used.forEach(x => used.add(x)); flats.push(...r.flats); }
      });
      return m.size || gs.size ? { raw: w, cards: m, used, flats, groups: gs, general, common, sure, direct, kin } : null;
    }

    // ─── 모르는 낱말 풀기: 한/영 전환 → 초성 → 붙여 쓴 말 → 오타 ───
    let vocab = null;
    function* learn() {
      if (vocab) return;
      const m = new Map();
      const add = (w, rank) => { const b = norm(w); if (b.length >= 2 && b.length <= 14 && !/^[ㄱ-ㅎ]+$/.test(b) && !(m.has(b) && m.get(b).rank >= rank)) m.set(b, { b, rank, j: jamo(b) }); };
      for (const g of groups) { add(g.hb, 2); g.list.forEach(e => { if (!e.stem && !e.phrase && e.tier >= KIND) add(e.b, 1); }); yield; }
      for (let i = 0; i < N; i++) { [...items("see", i), ...items("from", i)].forEach(z => add(solid(z), 2)); if (!(i & 15)) yield; }
      let k = 0;
      for (const n of nameSet.keys()) { add(n, 3); if (!(++k & 63)) yield; }
      if (!vocab) vocab = [...m.values()];                       // 틈틈이 만드는 사이에 찾기가 먼저 다 만들었을 수 있다
    }
    const vocabulary = () => { if (!vocab) for (const _ of learn()); return vocab; };
    function nearest(w, limit, minRank = 1) {
      if (w.length < 2) return "";
      const j = jamo(w), max = Math.min(limit ?? 9, w.length <= 3 ? 1 : w.length === 4 ? 1.5 : 2);
      let best = null;
      for (const v of vocabulary()) {
        if (v.rank < minRank || Math.abs(v.b.length - w.length) > 1) continue;
        const d = typoDist(j, v.j, max);
        if (d > max || (d > 1 && v.b[0] !== w[0])) continue;                  // 첫 글자부터 다르면 거의 다른 말이다
        const s = d - v.rank * 0.2 - (v.b[0] === w[0] ? 0.2 : 0) + Math.abs(v.b.length - w.length) * 0.2;
        if (!best || s < best.s) best = { s, b: v.b };
      }
      return best ? best.b : "";
    }
    const known = w => exact.has(w) || nameSet.has(w) || !!get(w);
    const familiar = w => forms(w).some(f => (f.length > 1 || ONE.has(f)) && (known(f) || groupsOf(f, new Map(), 1, 2).size)) || conj(w).size > 0;
    const plain = x => MEDIA.has(x) || (x.length >= 2 && (exact.has(x) || nameSet.has(x) || ((get(x) || { c: [] }).c.some(v => v >= 4)) || groupsOf(x, new Map(), 1, 1).size > 0));
    /** '웃긴강아지짤' → ['웃긴', '강아지']. 아는 말로 거의 다 덮일 때만 */
    function split(w) {
      if (w.length < 4 || !/^[가-힣a-z0-9]+$/.test(w)) return null;
      const best = [{ n: 0, cover: 0, parts: [] }];
      for (let a = 0; a < w.length; a++) if (best[a]) for (let b = a + 1; b <= w.length; b++) {
        const x = w.slice(a, b), good = plain(x);
        if (!good && b - a > 1) continue;                        // 모르는 글자는 한 자씩만 건너뛴다
        const c = { n: best[a].n + (good ? 1 : 1.5), cover: best[a].cover + (good ? b - a : 0), parts: good && !MEDIA.has(x) ? [...best[a].parts, x] : best[a].parts };
        if (!best[b] || c.cover > best[b].cover || (c.cover === best[b].cover && c.n < best[b].n)) best[b] = c;
      }
      const r = best[w.length];
      return r && r.parts.length && r.cover >= w.length - 1 && r.parts[0] !== w ? r.parts : null;
    }
    /** 통째로는 모르는 말 속에 든 아는 말 ('쌍따봉' → 따봉, '지하철놓침' → 지하철). 우리말은 뒤가 중심이라 길이가 같으면 뒤쪽. 세 글자까지는 밈 이름만('미용사'의 '용사' X) */
    function inside(w) {
      let best = null;
      for (let a = 0; a < w.length; a++) for (let b = w.length; b - a >= 2; b--) {
        const x = w.slice(a, b), name = nameSet.has(x);
        if (x === w || x.length * 2 < w.length || MEDIA.has(x) || !(name || (w.length > 3 && plain(x)))) continue;
        const v = x.length * 2 + (name ? 1 : 0) + (b === w.length ? 0.5 : 0);
        if ((!best || v > best.v) && term(x)?.cards.size) best = { v, x };
      }
      return best ? best.x : "";
    }
    const SOFT = { "ㄲ": "ㄱ", "ㄸ": "ㄷ", "ㅃ": "ㅂ", "ㅆ": "ㅅ", "ㅉ": "ㅈ" }, soft = x => x.replace(/[ㄲㄸㅃㅆㅉ]/g, ch => SOFT[ch]);
    /** 모르는 말을 아는 말로. real: 사전엔 있는데 달린 밈이 없는 말(오타로 보지 않는다) */
    function fix(w, raw, alone, real) {
      if (/^[a-z]{3,}$/.test(w) && !real) {
        const h = fromKeys(raw) || fromKeys(w);
        if (h.length >= 2) { const to = known(h) ? h : nearest(h); if (to) return { to: [to], how: "key" }; }
      }
      if (/^[ㄱ-ㅎ]{2,}$/.test(w)) {
        const c = [];
        nameSet.forEach((_, n) => { const x = chosung(n), k = x === w ? 0 : soft(x) === soft(w) ? 1 : w.length >= 3 && x.startsWith(w) ? 2 : -1; if (k >= 0) c.push([k, n]); });
        c.sort((a, b) => a[0] - b[0] || a[1].length - b[1].length);
        if (c.length) return { to: c.filter(x => x[0] === c[0][0]).slice(0, 5).map(x => x[1]), how: "cho" };
      }
      if (/[ㄱ-ㅎㅏ-ㅣ]/.test(w)) {
        const e = toKeys(w);
        return e.length >= 3 && known(e) ? { to: [e], how: "key" } : null;
      }
      const parts = split(w);
      if (parts) return { to: parts, how: "split" };
      const f = real ? "" : nearest(w, alone ? 9 : w.length <= 2 ? 0.5 : 1);
      if (f) return { to: [f], how: "typo" };
      const x = inside(w);
      return x ? { to: [x], how: "part" } : null;
    }

    /** 붙여 친 웃음·울음을 뗀다: '배고파ㅠㅠ' → 배고파 + ㅠㅠ, 'ㅋㅋㅋㅋㅋ' → ㅋㅋ. 치는 중인 글자('배고파ㅇ')는 버린다 */
    function pieces(t) {
      const w = t.toLowerCase();
      if (!/[ㄱ-ㅎㅏ-ㅣ]/.test(w) || nameSet.has(w)) return [t];
      if (/^[ㅋㅎ]{3,}$/.test(w)) return [/ㅋ/.test(w) ? "ㅋㅋ" : "ㅎㅎ"];
      if (/^[ㅠㅜ]{2,}$/.test(w)) return ["ㅠㅠ"];
      if (/^(.)\1{2,}$/.test(w) && exact.has(w.slice(0, 2))) return [w.slice(0, 2)];
      if (known(w) || known(toKeys(w))) return [t];
      const m = w.match(/^([ㄱ-ㅎㅏ-ㅣ]{2,})?([^ㄱ-ㅎㅏ-ㅣ]+)([ㄱ-ㅎㅏ-ㅣ]+)?$/);
      return m ? [m[1], m[2], m[3] && m[3].length > 1 ? m[3] : ""].filter(Boolean).flatMap(x => x === m[2] ? [x] : pieces(x)) : [t];
    }

    // ─── 찾기 ───
    /** 검색어 → {rows: [{i, s, pin, nb}] 점수순, notes: [{from, to, how}] 고쳐 읽은 말, via: 사전으로 이어진 대표말, loose: 딱 맞는 카드가 없어 비슷한 것만 있나} */
    function search(q) {
      step();
      enLate = false;
      const raw = String(q || "").normalize("NFC").trim(), nq = norm(raw), notes = [];
      if (!nq) return { rows: [], notes, terms: [], via: [], loose: false, unknown: [] };
      let rawT = raw.split(/[^\p{L}\p{N}]+/u).filter(Boolean).flatMap(pieces);
      const body = rawT.filter(t => !MEDIA.has(t.toLowerCase()));
      if (body.length) rawT = body;
      // 붙여 쓴 긴 말은 먼저 가른다. 통째로 이름이거나 사전에 있으면 그대로
      rawT = rawT.flatMap(t => { const w = t.toLowerCase(); if (w.length < 5 || known(w)) return [t]; const p = split(w); return p && p.length >= 2 ? p : [t]; });
      let toks = rawT.map(t => t.toLowerCase());
      const nb = toks.join(""), ask = asked(words(raw)), wholeName = nameSet.has(nq) || nameSet.has(nb) || nameSet.has(ask);
      // 띄어쓰기가 틀린 말('갓 생살기')은 붙여서 다시 가른다
      if (toks.length > 1 && !wholeName && toks.some(t => t.length > 1 && !MEDIA.has(t) && !familiar(t))) {
        const x = split(nb) || [inside(nb)].filter(Boolean);
        if (x.length && x.join("").length > toks.filter(familiar).join("").length) { notes.push({ from: raw, to: x, how: "split" }); toks = rawT = x; }
      }

      const terms = [], unknown = [], covered = toks.map(() => false);
      // 붙어야 뜻이 되는 말('돈 없을 때' → '돈 없~')을 먼저 본다. 거기 든 낱말은 따로는 약하게
      for (let n = Math.min(4, toks.length); n >= 2; n--) for (let a = 0; a + n <= toks.length; a++) {
        if (covered.slice(a, a + n).some(Boolean)) continue;
        const part = toks.slice(a, a + n), j = part.join(""), gs = nameSet.has(j) ? null : phrase(j, part, j.length - part[n - 1].length);
        if (gs && !gs.size) continue;
        const t = term(j, gs, j.length - part[n - 1].length);
        if (!t) continue;
        // 낱말 하나가 이미 더 좁은 묶음의 대표말이면 붙은 말로 보지 않는다('읽씹 당~'은 '무시'이기 전에 '읽씹')
        const least = Math.min(...[...t.groups.keys()].map(g => cardsOf(g).cards.size));
        if (!nameSet.has(j) && part.some(p => p.length > 1 && forms(p).some(f => { const e = exact.get(f); return e && e.to.some(([g, v]) => v === 1 && !groups[g].work && cardsOf(g).cards.size <= least); }))) continue;
        t.phrase = true; terms.push(t);
        for (let k = a; k < a + n; k++) covered[k] = true;
      }
      toks.forEach((w, k) => {
        const weak = STOP.has(w) || LIGHT.has(w) || (w.length === 1 && !ONE.has(w)) || (w === "봄" && k && k === toks.length - 1);   // '아무도 안 봄'의 봄은 계절이 아니다
        const t = term(w), solid = t && t.cards.size && (t.sure || [...t.cards.values()].some(v => v >= 2));
        if (!solid && !weak && !covered[k] && !wholeName) {
          const f = fix(w, rawT[k], toks.length === 1, t && t.sure);
          if (f) {
            notes.push({ from: rawT[k], to: f.to, how: f.how });
            f.to.forEach(x => { const u = term(x) || { raw: x, cards: new Map(), used: new Set([x]), flats: [], groups: new Map(), kin: new Map() }; terms.push(u); });
            return;
          }
          unknown.push(rawT[k]);
        }
        if (t) terms.push(Object.assign(t, { weak, covered: covered[k] }));
      });
      // 아는 말이어도 어떤 밈 이름과 낱자 하나 차이면 그 밈도 찾는다 ('킹받내' → '킹받네')
      if (!notes.length && !wholeName && nb.length >= 3) { const f = nearest(nb, 0.5, 3); if (f) notes.push({ from: raw, to: [f], how: "typo" }); }

      const solid = terms.filter(t => !t.weak && !t.covered);
      if (solid.some(t => !FUN.has(t.raw))) solid.forEach(t => { if (FUN.has(t.raw)) t.weak = true; });
      // 드물게 나오는 말일수록 무겁게
      const LN = Math.log(N + 1);
      for (const t of terms) {
        let df = 0;
        t.cards.forEach(v => { if (v >= 1.5) df++; });
        t.w = Math.max(0.22, Math.log((N + 1) / (df + 1)) / LN) * (t.weak ? (/^[ㄱ-ㅎㅏ-ㅣ]+$/.test(t.raw) ? 0.02 : 0.12) : 1) * (t.covered ? 0.3 : 1) * (t.phrase ? 1.25 : 1);
      }
      const main = terms.filter(t => !t.weak && !t.covered), sumW = terms.reduce((a, t) => a + t.w, 0) || 1;
      const S = new Map(), row = i => { let r = S.get(i); if (!r) S.set(i, (r = { i, s: 0, nb: 0, pin: false })); return r; };
      for (const t of terms) t.cards.forEach((v, i) => { row(i).s += t.w * v / sumW; });

      // 이름: 통째로 같으면 맨 앞. 검색어가 이름 속에 들었거나 이름이 검색어 속에 들었으면 가산
      const fixed = new Set(notes.filter(n => n.how !== "split").flatMap(n => n.to));
      const usual = main.length === 1 && main[0].common;         // '빡친다'처럼 흔한 말은 이름 속에 우연히 들어 있어도 가산하지 않는다
      if (usual || (main.length === 1 && main[0].kin.size)) {
        const T = main[0], up = (m, v) => m.forEach(i => { const r = row(i); if ((r.title || 0) < v) { r.s += v - (r.title || 0); r.title = v; } });
        const fs = forms(T.raw).filter(f => f.length > 1);
        titleTok.forEach((m, k) => { for (const f of fs) if (k.startsWith(f)) up(m, k === f ? TITLE[0] : TITLE[1]); });
        T.kin.forEach((_, f) => { const m = titleTok.get(f); if (m) up(m, TITLE[0]); });
        T.groups.forEach((v, g) => { if (v >= SAME * 0.96 && !groups[g].work) cardsOf(g).titles.forEach(i => up([i], TITLE[2])); });
      }
      const inName = usual ? [] : [nq, nb, ...fixed].filter(x => x.length >= 3 && !(/^[a-z0-9]+$/.test(x) && x.length < 4));
      names.forEach((ns, i) => {
        let b = 0;
        for (const n of ns) {
          if (n === nq || n === nb || n === ask || fixed.has(n)) { b = 3; break; }
          if (b < 1.6 && inName.some(x => n.includes(x))) b = 1.6;
          if (n.length >= 3 && nq.length > n.length && nq.includes(n)) b = Math.max(b, 2);
          else if (n.length === 2 && b < 1.6 && !exact.has(n) && toks.some(t => t.length > 2 && t.length < 6 && (t.startsWith(n) || t.endsWith(n)))) b = 1.6;   // '쌍따봉'·'갓생살기'
        }
        if (b) { const r = row(i); r.nb = b; r.pin = b === 3; }
      });
      const pinned = names.some((_, i) => S.get(i) && S.get(i).pin), general = main.length === 1 && main[0].general;

      // 여러 낱말이 한 문장에서 같이 맞으면 가산 ('비 오는 날 신발 다 젖음' ↔ '비 오는 날 우산이 없어 젖었는데')
      const rows = [...S.values()];
      if (main.length >= 2) {
        rows.sort((a, b) => b.s - a.s || a.i - b.i);
        for (const r of rows.slice(0, 200)) {
          let best = 0;
          for (const st of sentsOf(r.i)) {
            let v = 0, n = 0;
            for (const t of main) {
              let ok = t.flats.some(f => st.flat.includes(f));
              if (!ok) for (const x of st.set) if (t.used.has(x)) { ok = true; break; }
              if (ok) { v += t.w; n++; }
            }
            if (n >= 2 && v > best) best = v;
          }
          r.s += 1.6 * best / sumW;
        }
      }
      for (const r of rows) { r.base = r.s; r.s += r.nb + (ERA[CARDS[r.i].status] || 0) + (CARDS[r.i].thumb ? 0.08 : 0); }
      rows.sort((a, b) => (b.pin ? 1 : 0) - (a.pin ? 1 : 0) || b.s - a.s || a.i - b.i);
      const via = [...new Set(main.flatMap(t => [...t.groups].filter(([g, v]) => (v >= SAME * 0.96 || (v >= KIND * 0.96 && !t.direct && !groups[g].work)) && groups[g].hb !== t.raw && cardsOf(g).cards.size).sort((a, b) => b[1] - a[1]).map(([g]) => groups[g].head)))].slice(0, 3);
      // 앞 세 장이 다 어중간하면(채점에서 이런 때 첫 장은 거의 빗나갔다) 화면에서 '비슷한 것'이라고 알린다
      const loose = main.length <= 2 && rows.length > 0 && rows.slice(0, 3).every(r => r.base + r.nb < 4 && !r.title);
      return { rows, notes, terms, via, pinned, general, loose, unknown, enLate };
    }
    /** 붙인 낱말들이 사전의 두 낱말짜리 말인가. 대표말이 그 안에 이미 든 넓은 묶음은 뺀다('돈 없~'은 '돈'이 아니라 '가난') */
    function phrase(j, part, min) {
      const m = groupsOfPhrase(j, min), size = g => cardsOf(g).cards.size, own = g => part.some(p => forms(p).includes(groups[g].hb));
      const narrow = [...m].filter(([g, v]) => v >= KIND && !own(g));     // 가까운 말로만 걸린 묶음('거절당함' → 고백)은 밀어내지 못한다
      if (!narrow.length) return m;
      const least = Math.min(...narrow.map(([g]) => size(g)));
      return new Map([...m].filter(([g]) => !own(g) || size(g) <= least));
    }
    /** min: 마지막 낱말 앞까지의 글자 수. 사전 말이 마지막 낱말까지 닿아야 한다('밥 먹~'으로 '밥 먹고 졸릴때'를 덮지 않게) */
    function groupsOfPhrase(j, min) {
      const out = new Map(), add = p => { if (p && p.len > min) p.to.forEach(([g, t]) => { if ((out.get(g) || 0) < t) out.set(g, t); }); };
      add(exact.get(j));
      const x = jamo(j);
      for (let k = Math.min(maxPre, x.length); k >= 4; k--) add(pre.get(x.slice(0, k)));
      return out;
    }
    return { search, step, rest, groups, groupsOf, term, cardsOf, vocabulary, split, nearest, conj };
  }
  return { create, textsOf, columns, unpack, norm, words, jamo, chosung, fromKeys, typoDist, stems };
});
