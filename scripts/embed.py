"""뜻으로 찾기: 대본 줄·장면 설명과 뜻이 가까운 카드 (의미 임베딩).

  embed.py get       모델 받기 (bge-m3 int8 ONNX 약 570MB + 재순위 bge-reranker-v2-m3 int8 약 570MB → huggingface 기본 캐시(~/.cache/huggingface), 한 번만)
  embed.py build     카드 벡터 만들기/고치기 (바뀐 카드만, 처음엔 약 5분) → cache/_embed/bge-m3.npz(이름 포함)·bge-m3_meaning.npz(뜻만)
  embed.py q <줄>... 시험: 줄마다 가까운 카드 5장
  embed.py dupes [20] 뜻이 거의 같은 카드 쌍 (가져온 뒤 중복 찾기; 12/14 0.78 이상에서 진짜 중복 1쌍)

모델이 없으면 meme.py pick·사이트는 낱말 맞추기로만 찾는다(받기 전엔 저절로 받지 않음 — 용량 큼).
12/14 시험: multilingual-e5-small(120MB)은 한국어 상황 문장에서 엉뚱한 카드가 자주 위로 와서 bge-m3로 정함.
"""
import hashlib, os, pathlib, sys
import numpy as np

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths                                  # 벡터 캐시는 paths.CACHE (MEME_CARDS_HOME 지원), 카드·synonyms 는 ROOT

ROOT = paths.ROOT
IDX = paths.CACHE / "_embed" / "bge-m3.npz"
REPO, FILE, TOK = "Xenova/bge-m3", "onnx/model_int8.onnx", "tokenizer.json"
_model = None


def available():
    """모델이 이미 받아져 있나 (없으면 받지 않고 False)."""
    try:
        from huggingface_hub import try_to_load_from_cache
    except ImportError:
        return False
    return all(isinstance(try_to_load_from_cache(REPO, f), str) for f in (FILE, TOK))


def _path(f):
    """받아 둔 파일이면 그 경로(인터넷 안 씀), 아니면 받기."""
    from huggingface_hub import hf_hub_download, try_to_load_from_cache
    p = try_to_load_from_cache(REPO, f)
    return p if isinstance(p, str) else hf_hub_download(REPO, f)


def _check_tokenizers():
    """tokenizers 1.0 은 API가 바뀌어(enable_truncation·encode_batch 없음) 이 코드와 안 맞는다 (12/21 새 설치 시험에서 걸림)."""
    import tokenizers
    if int(tokenizers.__version__.split(".")[0]) >= 1:
        raise RuntimeError(f"tokenizers {tokenizers.__version__} 은 아직 못 씀 — pip install \"tokenizers>=0.20,<1\"")


def _load():
    global _model
    if _model is None:
        import onnxruntime as ort
        _check_tokenizers()
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(_path(TOK))
        tok.enable_truncation(256)
        tok.enable_padding()
        so = ort.SessionOptions()
        so.intra_op_num_threads = max(1, (os.cpu_count() or 4) // 2)
        sess = ort.InferenceSession(_path(FILE), so, providers=["CPUExecutionProvider"])
        _model = (tok, sess, {i.name for i in sess.get_inputs()})
    return _model


def embed(texts, bs=16):
    """문장 → 정규화한 벡터 (bge-m3는 첫 토큰[CLS] 벡터)."""
    tok, sess, names = _load()
    out = []
    for i in range(0, len(texts), bs):
        enc = tok.encode_batch(list(texts[i:i + bs]))
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        am = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": am}
        if "token_type_ids" in names:
            feed["token_type_ids"] = np.zeros_like(ids)
        v = sess.run(None, feed)[0][:, 0]
        out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
    return np.vstack(out).astype(np.float32) if out else np.zeros((0, 1024), np.float32)


def card_doc(c, kind="full"):
    """카드에서 뜻을 담은 칸. full = 이름·별명·누가 / 뜻 / 감정 / 쓸 때, meaning = 이름 뺀 것(이름 소리에 끌려가는 것 줄이기)."""
    lab = c.get("labels") or {}
    parts = [c.get("meaning") or "", "감정: " + ", ".join(map(str, c.get("emotion") or [])),
             "쓸 때: " + "; ".join(map(str, c.get("use_when") or []))]
    if lab.get("situations"):
        parts.append("상황: " + ", ".join(map(str, lab["situations"])))
    if c.get("variants"):
        parts.append("변형: " + " / ".join(str(v.get("text") or "") for v in c["variants"][:5]))
    names = [c["name"].get("ko") or "", ", ".join(map(str, c.get("aliases") or [])), str(c["origin"].get("who") or ""),
             ", ".join(map(str, (lab.get("people") or []) + (lab.get("works") or [])))]
    return " / ".join(([x for x in names if x] if kind == "full" else []) + parts)


def index(cards, kind="full", quiet=False):
    """카드 벡터 (id 순서는 cards와 같음). 글이 바뀐 카드만 다시 계산해 저장."""
    path = IDX if kind == "full" else IDX.with_name(f"bge-m3_{kind}.npz")
    old = {}
    if path.exists():
        z = np.load(path, allow_pickle=False)
        old = {i: (h, v) for i, h, v in zip(z["ids"], z["hashes"], z["vecs"])}
    docs = [card_doc(c, kind) for c in cards]
    hashes = [hashlib.sha1(d.encode("utf-8")).hexdigest()[:16] for d in docs]
    need = [k for k, c in enumerate(cards) if old.get(c["id"], (None,))[0] != hashes[k]]
    if need:
        if not quiet:
            print(f"카드 벡터({kind}) {len(need)}장 계산 중…" + (" (처음엔 2~3분)" if len(need) > 100 else ""), file=sys.stderr)
        new = embed([docs[k] for k in need])
        for k, v in zip(need, new):
            old[cards[k]["id"]] = (hashes[k], v)
    vecs = np.vstack([old[c["id"]][1] for c in cards])
    if need or len(old) != len(cards):
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, ids=np.array([c["id"] for c in cards]), hashes=np.array(hashes), vecs=vecs)
    return vecs



# ───────── 여러 벡터(12/20) — 카드마다 짧은 문장(뜻·쓸 때·상황·사용 예·감정·변형)을 따로 벡터화, 가장 가까운 문장 + 0.3×둘째 ─────────
# 12/20 블라인드 채점(대본 줄 30개): 긴 글 한 벡터(옛 방식) 1등 적중 5/30·상위3 평균 0.58
#   → 여러 벡터 8/30·0.82(같은 속도) → + 재순위(bge-reranker-v2-m3 int8, 상위 40, 줄당 약 9초) 14/30·0.88.
SENT_IDX = paths.CACHE / "_embed" / "sent_bge-m3.npz"
RR_REPO, RR_FILE = "arnauld-a/bge-reranker-v2-m3-onnx-quant-v2", "model_quant.onnx"
import time
def sentences(c):
    """카드 하나 → 짧은 문장 목록 (중복 제거)."""
    lab = c.get("labels") or {}
    out = [c.get("meaning") or ""]
    out += [str(x) for x in c.get("use_when") or []]
    out += [str(x) for x in lab.get("situations") or []]
    ex = (c.get("edit") or {}).get("example")
    if isinstance(ex, dict) and ex.get("situation"):
        out.append(str(ex["situation"]) + (" — " + str(ex["text"]) if ex.get("text") else ""))
    if c.get("emotion"):
        out.append("감정: " + ", ".join(map(str, c["emotion"])))
    out += [str(v.get("text")) for v in (c.get("variants") or [])[:3] if v.get("text")]
    seen, res = set(), []
    for s in out:
        s = " ".join(s.split())
        if s and s not in seen:
            seen.add(s)
            res.append(s)
    return res


def _h(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]


_vecs = {}          # 문장 해시 → 벡터 (sentence_index가 채운다)
_qvec = {}          # 장면 줄 → 질문 벡터 (zscores가 채운다)


def sentence_index(cards):
    """(vecs, 카드 번호 배열, 카드별 시작 위치). 문장 벡터는 해시로 cache/_embed/sent_bge-m3.npz에 쌓는다."""
    sents = [sentences(c) for c in cards]
    flat = [(k, s) for k, ss in enumerate(sents) for s in ss]
    hs = [_h(s) for _, s in flat]
    old = {}
    if SENT_IDX.exists():
        z = np.load(SENT_IDX, allow_pickle=False)
        old = dict(zip(z["hashes"], z["vecs"]))
    need = sorted({h: s for h, (_, s) in zip(hs, flat) if h not in old}.items(), key=lambda x: len(x[1]))
    if need:
        t0 = time.time()
        print(f"문장 {len(need)}개 벡터 계산 중… (전체 {len(flat)}개)", file=sys.stderr)
        B = 64
        for i in range(0, len(need), B):
            part = need[i:i + B]
            for (h, _), v in zip(part, embed([s for _, s in part], bs=B)):
                old[h] = v
            if (i // B) % 20 == 0:
                print(f"  {i + len(part)}/{len(need)}  {time.time() - t0:.0f}s", file=sys.stderr)
        keep = set(hs)      # 쓰는 문장만 남긴다
        ks = [h for h in old if h in keep]
        SENT_IDX.parent.mkdir(parents=True, exist_ok=True)
        np.savez(SENT_IDX, hashes=np.array(ks), vecs=np.vstack([old[h] for h in ks]))
        print(f"  완료 {time.time() - t0:.0f}s", file=sys.stderr)
    _vecs.clear()
    _vecs.update(old)
    V = np.vstack([old[h] for h in hs]).astype(np.float32)
    owner = np.array([k for k, _ in flat])
    starts = np.searchsorted(owner, np.arange(len(cards)))
    return V, owner, starts


def mv_scores(q, V, owner, starts, n):
    """질문 벡터 q → 카드마다 top1 + 0.3×top2 (문장이 하나뿐이면 둘째는 이 줄의 중앙값)."""
    S = V @ q
    med = float(np.median(S))
    res = np.empty(n, np.float32)
    ends = list(starts[1:]) + [len(S)]
    for k in range(n):
        seg = S[starts[k]:ends[k]]
        if len(seg) >= 2:
            a, b = np.partition(seg, -2)[-2:][::-1] if len(seg) > 2 else (seg.max(), seg.min())
            res[k] = a + 0.3 * b
        else:
            res[k] = seg[0] + 0.3 * med
    return res


def zrow(x):
    return (x - x.mean()) / (x.std() + 1e-6)


# ───────── 재순위 ─────────
_rr = None


def rr_load():
    global _rr
    if _rr is None:
        import onnxruntime as ort
        from huggingface_hub import try_to_load_from_cache
        _check_tokenizers()
        from tokenizers import Tokenizer
        tokp = try_to_load_from_cache(RR_REPO, "tokenizer.json")
        modp = try_to_load_from_cache(RR_REPO, RR_FILE)
        if not (isinstance(tokp, str) and isinstance(modp, str)):
            return None
        tok = Tokenizer.from_file(tokp)
        tok.enable_truncation(384)
        tok.enable_padding()
        so = ort.SessionOptions()
        so.intra_op_num_threads = max(1, (os.cpu_count() or 4) // 2)
        _rr = (tok, ort.InferenceSession(modp, so, providers=["CPUExecutionProvider"]))
    return _rr


def near_use(c, text, n=2):
    """use_when 중 이 장면과 뜻이 가장 가까운 n개. 벡터가 없으면(뜻 검색을 안 거쳤으면) None."""
    q = _qvec.get(text)
    uw = [" ".join(str(x).split()) for x in c.get("use_when") or []]
    if q is None or any(_h(s) not in _vecs for s in uw):
        return None
    return sorted(uw, key=lambda s: -float(_vecs[_h(s)] @ q))[:n]


def rr_doc(c, text=None):
    """재순위 모델이 읽을 카드 글. '쓸 때'는 이 장면과 가까운 2개만 준다(12/22: 앞 3개만 주던 때는 뒤에 있는 딱 맞는 장면을 못 읽었다)."""
    near = near_use(c, text) if text is not None else None
    lab = c.get("labels") or {}
    p = [c["name"].get("ko") or "", c.get("meaning") or "",
         "쓸 때: " + "; ".join(near if near is not None else [str(x) for x in c.get("use_when") or []])]
    if lab.get("situations"):
        p.append("상황: " + ", ".join(map(str, lab["situations"][:5])))
    return " / ".join(x for x in p if x)


def rr_available():
    try:
        from huggingface_hub import try_to_load_from_cache
    except ImportError:
        return False
    return all(isinstance(try_to_load_from_cache(RR_REPO, f), str) for f in (RR_FILE, "tokenizer.json"))


def rerank(text, cs):
    """(대본 줄, 카드들) → 재순위 점수(로짓). 모델이 없으면 None.
    한 장씩 넣는다: int8 모델은 같이 묶인 카드에 따라 점수가 흔들려서(표준편차 0.3~0.4) 순서만 바꿔도 1등이 바뀌었다(12/22).
    한 장씩이면 늘 같은 점수고, 길이를 맞춰 채우지 않아서 더 빠르다(40장 9초 → 7초)."""
    m = rr_load()
    if m is None:
        return None
    tok, sess = m
    docs = [rr_doc(c, text) for c in cs]
    text = expand_slang(text)
    out = []
    for d in docs:
        enc = tok.encode_batch([(text, d)])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        am = np.array([e.attention_mask for e in enc], dtype=np.int64)
        out.append(sess.run(None, {"input_ids": ids, "attention_mask": am})[0].reshape(-1))
    return np.concatenate(out)


BI_WEIGHT = 0.3       # 최종 순위에 섞는 앞 단계(뜻+낱말) 점수 비중


def final_scores(text, cs, first):
    """(장면 줄, 후보 카드들, 앞 단계 점수들) → (최종 점수, 재순위 로짓). 모델이 없으면 (None, None)."""
    lg = rerank(text, cs)
    if lg is None:
        return None, None
    return zrow(lg) + BI_WEIGHT * zrow(np.asarray(first, dtype=np.float32)), lg


_SLANG = None


def slang_plain(t):
    """줄에 든 은어(synonyms.json 'slang')의 쉬운 뜻들 (없으면 빈 목록). 모델이 은어를 몰라서(12/20 '죽빵' → 빵꾸똥꾸) 덧붙인다."""
    global _SLANG
    if _SLANG is None:
        import json
        f = ROOT / "synonyms.json"
        _SLANG = json.loads(f.read_text(encoding="utf-8")).get("slang", {}) if f.exists() else {}
    s = t.replace(" ", "").lower()
    return [v for k, v in _SLANG.items() if k.lower() in s]


def expand_slang(t):
    """'죽빵치고싶다' → '죽빵치고싶다 (주먹으로 얼굴을 한 대 때리고 싶을 만큼 화남, …)'"""
    extra = slang_plain(t)
    return f"{t.strip()} ({'; '.join(extra)})" if extra else t.strip()


def query_text(t):
    """낱말 하나(감정·상황)면 '감정: '을 붙여 카드의 감정 칸과 맞춘다 — 그냥 넣으면 소리 비슷한 이름이 걸린다(12/14 시험).
    은어가 있으면 쉬운 뜻을 덧붙인다."""
    t = t.strip()
    return ("감정: " if len(t.split()) == 1 else "") + expand_slang(t)


_bg = {"thread": None, "error": None, "ready": False}
BG_MIN = 300          # 이보다 많이 새로 계산해야 하면 MCP에선 기다리지 않고 뒤에서 만든다


def missing_sentences(cards):
    """아직 벡터가 없는 문장 수 (모델 계산 없이 해시만 비교)."""
    hs = {_h(s) for c in cards for s in sentences(c)}
    if not SENT_IDX.exists():
        return len(hs)
    try:
        have = set(np.load(SENT_IDX, allow_pickle=False)["hashes"].tolist())
    except Exception:           # noqa: BLE001 — 쓰다 만 파일 등
        return len(hs)
    return len(hs - have)


def index_building():
    t = _bg["thread"]
    return bool(t and t.is_alive())


def _start_bg_index(cards):
    if index_building():
        return
    import threading
    def run():
        try:
            sentence_index(cards)
        except Exception as e:   # noqa: BLE001
            _bg["error"] = str(e)
    _bg["thread"] = threading.Thread(target=run, name="meme-index", daemon=True)
    _bg["thread"].start()


def zscores(cards, texts):
    """줄마다 카드 점수(z: 평균 0, 표준편차 1) — 여러 벡터 방식. 모델 없으면 None.
    MEME_INDEX_BACKGROUND=1(MCP 서버)이면: 카드 벡터를 처음 만드는 중(수 분)엔 기다리지 않고 뒤에서 만들며 None(낱말 검색)을 돌려준다.
    에이전트의 MCP 호출 시간 제한(안티그래비티 3분 등)에 걸리지 않게 (12/21 시험에서 걸림)."""
    if not available():
        return None
    if os.environ.get("MEME_INDEX_BACKGROUND") == "1" and not _bg.get("ready"):
        if index_building() or missing_sentences(cards) > BG_MIN:
            _start_bg_index(cards)
            return None
        _bg["ready"] = True
    Q = embed([query_text(t) for t in texts])
    V, owner, starts = sentence_index(cards)
    _qvec.clear()
    _qvec.update(zip(texts, Q))
    return np.vstack([zrow(mv_scores(q, V, owner, starts, len(cards))) for q in Q])


def zscores_doc(cards, texts):
    """옛 방식(카드 하나 = 긴 글 하나, full·meaning z 평균). 비교·dupes용."""
    if not available():
        return None
    Q = embed([query_text(t) for t in texts])
    out = 0
    for kind in ("full", "meaning"):
        S = Q @ index(cards, kind, quiet=True).T
        out = out + (S - S.mean(1, keepdims=True)) / (S.std(1, keepdims=True) + 1e-6)
    return out / 2


def main():
    import yaml
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "get":
        from huggingface_hub import hf_hub_download
        for f in (TOK, FILE):
            print(hf_hub_download(REPO, f))
        for f in ("tokenizer.json", RR_FILE):
            print(hf_hub_download(RR_REPO, f))   # 받기만 (있으면 확인)
        # 카드 문장 벡터도 지금 만들어 둔다(처음 한 번 수 분) — 그래야 MCP 첫 호출이 바로 뜻 검색을 쓴다
        cards = [yaml.load(p.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) for p in sorted((ROOT / "cards").glob("*.yaml"))]
        _check_tokenizers()
        sentence_index(cards)
        print(f"OK — 뜻 검색 준비 끝 ({len(cards)}장)")
        return
    cards = [yaml.load(p.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) for p in sorted((ROOT / "cards").glob("*.yaml"))]
    if not available():
        sys.exit("모델이 없어요: embed.py get (약 570MB)")
    if cmd == "build":
        for kind in ("full", "meaning"):
            index(cards, kind)
        sentence_index(cards)
        print(f"OK — {IDX.parent} ({len(cards)}장)")
    elif cmd == "q":
        Z = zscores(cards, sys.argv[2:])
        for line, z in zip(sys.argv[2:], Z):
            print(f"■ {line}\n   " + " | ".join(f"{cards[i]['name']['ko']}({z[i]:.1f})" for i in np.argsort(-z)[:5]))
    elif cmd == "dupes":       # 뜻이 거의 같은 카드 쌍 (새로 가져온 뒤 중복 찾기)
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        V = index(cards)
        S = V @ V.T
        iu = np.triu_indices(len(cards), 1)
        for k in np.argsort(-S[iu])[:n]:
            i, j = iu[0][k], iu[1][k]
            print(f"{S[i, j]:.3f}  {cards[i]['id']} ({cards[i]['name']['ko'][:24]}) ~ {cards[j]['id']} ({cards[j]['name']['ko'][:24]})")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
