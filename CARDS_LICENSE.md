# 카드 라이선스

이 레포에는 라이선스가 두 가지 있습니다.

| 무엇 | 라이선스 |
|---|---|
| 코드 — `scripts/`, `site/`, 플러그인 설정(`.claude-plugin/`, `.mcp.json`), `skills/` | MIT ([LICENSE](LICENSE)) |
| 카드 데이터 — `cards/*.yaml`, `synonyms.json`, `search_words.json`, `site_topics.json`, 카드에서 만들어지는 사이트용 자료(`site/cards.js`·`site/find.js`·`site/card/` 등)와 밈 페이지 | **CC BY-NC-SA 4.0** (이 문서) |
| 글꼴 `fonts/Pretendard-Black.otf` | SIL OFL 1.1 ([NOTICE.md](NOTICE.md)) |
| 원본 영상·짤·음원 | **레포에 없습니다.** 각 저작권자의 것이고, 카드에는 링크와 시각만 있습니다 |

## 카드 데이터: CC BY-NC-SA 4.0

`cards/*.yaml`과 `synonyms.json`, `search_words.json`, `site_topics.json`은 [크리에이티브 커먼즈 저작자표시-비영리-동일조건변경허락 4.0 국제](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ko) 라이선스로 배포합니다
(전문: https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.ko).

- **저작자표시**: 가져다 쓸 때 출처를 적습니다. 예: `여밈다(yeomimda) 기여자들, https://github.com/Dongwan-Kim-Khan/yeomimda, CC BY-NC-SA 4.0`. 고쳤다면 고쳤다고 적습니다.
- **비영리**: 카드 글을 돈 버는 목적으로 복제·배포할 수 없습니다.
- **동일조건변경허락**: 카드 글을 고치거나 덧붙여 배포하면 같은 라이선스(CC BY-NC-SA 4.0)를 붙입니다.

### 왜 이 라이선스인가
카드 글은 기여자들이 직접 쓴 요약이지만, 많은 카드가 [나무위키](https://namu.wiki) 문서를 보고 썼습니다.
나무위키 문서는 CC BY-NC-SA 2.0 KR로 배포되고([나무위키 기본방침 2.3](https://namu.wiki/w/%EB%82%98%EB%AC%B4%EC%9C%84%ED%82%A4:%EA%B8%B0%EB%B3%B8%EB%B0%A9%EC%B9%A8)),
그 문서를 바탕으로 쓴 글에는 같은 조건이 따라옵니다. 그래서 카드 전체를 같은 조건의 최신판으로 맞췄습니다.

2.0 KR에서 4.0으로 올려도 되는 근거:
[CC BY-NC-SA 2.0 KR 이용허락규약 제4조 b](https://creativecommons.org/licenses/by-nc-sa/2.0/kr/legalcode)는 2차적 저작물을
"본 이용허락과 동일한 내용을 포함하는 장래의 개정된 이용허락"으로 배포할 수 있다고 정하고,
CC의 [호환 라이선스 목록](https://creativecommons.org/compatible-licenses/)도
BY-NC-SA 2.0·2.5·3.0 자료를 고쳐 쓴 사람의 기여분에 "원 라이선스 또는 그 BY-NC-SA 라이선스의 이후 버전"을 붙일 수 있다고 적고 있습니다.

다만 나무위키에서 온 부분에는 원래 라이선스(CC BY-NC-SA 2.0 KR)가 그대로 붙어 있습니다
([CC FAQ](https://creativecommons.org/faq/#if-i-derive-or-adapt-material-offered-under-a-creative-commons-license-which-cc-licenses-can-i-use): 고쳐 쓴 뒤에도 원 자료에는 원 라이선스가 적용됨).
두 라이선스 모두 저작자표시·비영리·동일조건이라, 위 세 가지를 지키면 둘 다 지키게 됩니다.

### 출처 표기
- 카드마다 참고한 문서 주소가 `origin.src`, `origin.src2`에 있습니다(별명·사용 예처럼 칸마다 따로 붙은 `src`도 있습니다).
- 주소가 `namu.wiki`인 카드는 그 나무위키 문서(나무위키 기여자들, CC BY-NC-SA 2.0 KR)를 참고해 쓴 것입니다. 카드를 가져다 쓸 때 이 주소를 지우지 마세요.
- 뉴스 기사·뉴스레터·밈 해설 사이트·위키백과 등 다른 출처에서는 **사실**(언제, 어디서, 누가)만 확인하고 문장은 새로 쓰는 것이 원칙입니다. 남의 문장이 그대로 남아 있는 카드를 보면 [카드 고치기](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose) 이슈로 알려 주세요.

### 이 라이선스가 닿지 않는 것
- **원본 영상·짤·음원**: 방송사·제작사·음반사·원작자·촬영자의 것입니다. 이 레포는 파일을 싣지 않고, 공개된 주소(유튜브 등)와 시각만 적습니다. 원본을 받아 쓰는 일과 그 책임은 쓰는 사람에게 있습니다.
- **카드에 인용된 원문 대사**(`origin.line`), 작품·프로그램·인물 이름: 무슨 밈인지 알아보기 위한 짧은 인용이고 권리는 원저작자에게 있습니다. 이 라이선스로 그 권리가 넘어가지 않습니다.
- **카드로 밈을 골라 만든 내 영상**: 카드 글을 옮겨 싣는 것이 아니라면 이 라이선스 조건(비영리·동일조건)이 영상에 따라붙지 않습니다. 사실과 아이디어는 CC 라이선스의 대상이 아니기 때문입니다([CC FAQ, 데이터](https://creativecommons.org/faq/#which-components-of-databases-are-protected-by-copyright)). 다만 영상에 넣는 원본 장면·소리의 저작권은 별개 문제이고, 카드의 `risk` 칸을 먼저 보세요.

이 문서는 법률 자문이 아닙니다.

## 삭제·수정 요청
권리자이거나 카드에 나온 당사자라면 [이슈 → '삭제 요청'](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose)으로 알려 주세요.
- 적을 것: 카드 id(또는 주소), 무엇이 문제인지(링크, 문구, 카드 전체), 권리자·당사자임을 알 수 있는 정보.
- 이슈는 공개 글이니 전화번호·주소 같은 개인 정보는 적지 마세요.
- 확인되면 카드를 지우거나 링크·문구를 고칩니다.

## 기여하는 사람에게
PR로 올린 카드 글은 CC BY-NC-SA 4.0으로, 코드는 MIT로 배포하는 데 동의하는 것으로 봅니다([CONTRIBUTING.md](CONTRIBUTING.md)).

---

**In English.** Code is MIT. The card data (`cards/*.yaml`, `synonyms.json`, `search_words.json`, `site_topics.json`) is licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): many cards were written with reference to Namuwiki articles
(CC BY-NC-SA 2.0 KR), whose ShareAlike clause allows adaptations under a later version of the same license.
Source URLs are in each card's `origin.src` / `origin.src2`. No video, image or audio files are stored in this repository —
only links and timestamps; the originals and the lines quoted from them belong to their respective rights holders.
To request removal, open a "삭제 요청 (takedown request)" issue.
