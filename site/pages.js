// 밈 한 장 페이지의 작은 동작: 원본을 그 자리에서 재생, 링크 보내기. 이게 없어도 글과 링크는 다 된다.
(() => {
  const player = a => {
    if (a.dataset.gif) return Object.assign(document.createElement("video"), { src: a.dataset.gif, autoplay: true, loop: true, muted: true, playsInline: true });
    const p = new URLSearchParams({ autoplay: "1", rel: "0", playsinline: "1" });
    if (a.dataset.s) p.set("start", a.dataset.s);
    if (a.dataset.e) p.set("end", a.dataset.e);
    return Object.assign(document.createElement("iframe"), { src: `https://www.youtube-nocookie.com/embed/${a.dataset.yt}?${p}`, allow: "autoplay; encrypted-media; picture-in-picture", allowFullscreen: true, title: "원본 영상" });
  };
  const toast = (msg, pick) => {
    document.querySelector(".toast")?.remove();
    const el = Object.assign(document.createElement("div"), { className: "toast", textContent: msg });
    if (pick) el.append(Object.assign(document.createElement("span"), { className: "pick", textContent: pick }));
    el.setAttribute("role", "status");
    document.body.append(el);
    setTimeout(() => el.remove(), pick ? 15000 : 1800);
  };
  // 앱 안 브라우저가 클립보드를 막으면 옛 방식으로 한 번 더 (index.html copyText 와 같은 순서)
  const copy = async txt => {
    try { await navigator.clipboard.writeText(txt); return true; } catch {}
    const ta = Object.assign(document.createElement("textarea"), { value: txt, readOnly: true });
    ta.style.cssText = "position:fixed;top:0;left:0;opacity:0;font-size:16px";
    document.body.append(ta);
    ta.select();
    ta.setSelectionRange(0, txt.length);
    let ok = false;
    try { ok = document.execCommand("copy"); } catch {}
    ta.remove();
    return ok;
  };
  // 작은 그림이 안 열리면 큰 그림으로, 그것도 안 되면 빈 칸으로 둔다
  const mend = im => {
    if (im.dataset.full) { im.src = im.dataset.full; delete im.dataset.full; }
    else im.style.visibility = "hidden";
  };
  document.addEventListener("error", e => { if (e.target instanceof HTMLImageElement) mend(e.target); }, true);
  document.querySelectorAll("img").forEach(im => { if (im.complete && !im.naturalWidth && im.currentSrc) mend(im); });

  document.addEventListener("click", async e => {
    const a = e.target.closest("[data-yt], [data-gif]");
    if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
      e.preventDefault();
      const box = Object.assign(document.createElement("div"), { className: "shot" });
      box.append(player(a));
      if (a.dataset.into) { a.closest(".act").before(box); a.remove(); }      // 그림 아래 단추 → 그림과 단추 사이에 영상
      else a.replaceWith(box);
      return;
    }
    const s = e.target.closest("[data-share]");
    if (!s) return;
    const url = s.dataset.share;
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      try { await navigator.share({ title: s.dataset.title, url }); } catch {}
      return;
    }
    if (await copy(url)) toast("링크를 복사했어요");
    else toast("복사가 막힌 브라우저예요. 아래 링크를 골라 복사하세요", url);
  });
})();
