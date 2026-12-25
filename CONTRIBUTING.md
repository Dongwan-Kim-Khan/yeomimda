# 카드 기여하기

환영합니다. 카드 하나 = 파일 하나(`cards/<id>.yaml`)라서 PR 하나에 카드 몇 장씩만 담아 주세요.
(Contributions are welcome — one card is one YAML file; please keep each PR to a handful of cards.)

카드를 직접 쓰지 않아도 됩니다. [이슈](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose)로 알려 주세요.
- 이름만 알면 사이트에서 찾아보고 ‘넣어 달라고 하기’를 누르는 게 가장 빨라요. 깃허브 계정이 없어도 돼요.
- **새 밈 제보**: 카드에 없는 밈. 이름, 원문·생김새, 출처 2곳, 원본 링크·시각을 적습니다.
- **카드 고치기**: 틀린 시각·죽은 링크·잘못된 원문. 카드 id와 근거 주소를 적습니다.
- **삭제 요청**: 권리자·당사자가 카드나 링크를 내리고 싶을 때.

## 시작하기
```
pip install -r requirements.txt
python scripts/meme.py new <id> --ko "밈 이름" --kind scene     # 빈 카드를 만든다 (kind: scene image sound line format)
# cards/<id>.yaml 을 채운다
python scripts/meme.py check                                    # 반드시 OK 여야 한다
```
`id`는 파일 이름(확장자 뺀 것)과 같은 영어 소문자-하이픈. 칸 이름은 영어, 내용은 한국어.

## 카드 형식
`skills/meme-cards/SKILL.md`의 '카드 형식'과 `cards/` 안의 비슷한 카드를 보세요. 꼭 채울 칸:
`id` `name` `aliases` `kind` `origin`(source·line·look·verified·src) `fetch`(query·urls) `meaning` `emotion` `use_when` `avoid` `swap` `edit` `tts` `era` `risk` `updated`.
- `origin.line`은 원문 그대로, `origin.look`은 생김새(화면·자막·색). 사람들이 기억하는 말이 원문과 다르면 그 차이를 `avoid`/`note`에 적습니다.
- `fetch.urls`는 `{url, start, end, note}` — 원본 영상 링크와 그 밈이 나오는 구간(공식 채널 우선).
- `avoid`(쓰면 안 되는 상황)와 `edit.example`(사용 예)은 비워 두지 마세요. 검색 품질에 크게 반영됩니다. `avoid`에는 '피할 일'을 그대로 적습니다(예: '방송 원본을 길게 쓰기'). '~하지 않기'로 적으면 뜻이 뒤집힙니다.
- 카드 글은 사이트의 밈 페이지에 그대로 나옵니다. 처음 온 사람이 읽어도 알 수 있게 쓰고, 조사하면서 적은 메모는 넣지 마세요.
- **일반인의 이름·계정·학교·직장은 어느 칸에도 적지 않습니다**(`origin.who`, `labels.people`, `aliases`, 링크 메모 모두). 어릴 때 찍힌 사진이 밈이 된 사람도 마찬가지로 "사진 속 아기"처럼 적습니다. 공인과 자기 이름으로 작품을 올린 창작자는 적어도 됩니다.
- `labels`는 사이트 검색용 꼬리표입니다. 비어 있어도 되지만, 채우면 훨씬 잘 찾아집니다.
  `see` 화면에 보이는 것(강아지, 군인, 모자) · `topic` 갈래(동물, 예능, 게임) · `from` 나온 작품·프로그램(무한도전) · `find` 이름은 몰라도 사람들이 칠 만한 말(배고플 때, 회사 때려치울 때).
- `risk.level`: low / mid / high(방송·영화·음악 저작권은 high). 정치·실제 사건·성적·혐오 소재면 `risk.tags`에 `politics` `real-incident` `sexual` `hate`를 적습니다.

## 검색이 못 찾는 말 더하기
"똥개"를 쳤는데 강아지 밈이 안 나오는 것 같은 일은 `search_words.json`(말 사전)을 고치면 풀립니다. 한 줄이 한 묶음입니다.
```json
{"head": "강아지", "same": "멍멍이, 댕댕이, 똥개", "kind": "말티즈, 푸들", "near": "반려동물", "en": "dog, puppy"}
```
- `same` 같은 말(은어·애칭·초성 포함) · `kind` 더 좁은 종류 · `near` 가까운 말(약하게 찾음) · `en` 영어. 알맞은 칸에 쉼표로 붙이면 됩니다.
- 끝이 바뀌는 말은 앞부분에 `~`를 붙입니다: `졸리~`는 졸리다·졸리네·졸린데를 다 찾습니다.
- `python scripts/site.py serve`로 띄워 직접 쳐 보고, `python scripts/meme.py check`가 OK인지 봅니다.
- 고칠 줄을 모르겠으면 이슈에 "이렇게 쳤는데 이 밈이 안 나와요"만 적어 주셔도 됩니다.

## 밈 페이지와 모음
사이트의 밈마다 페이지(`/meme/<id>`)는 카드에서 저절로 만들어집니다. 카드 글을 고치면 페이지도 바뀝니다.
상황·프로그램별 모음(`/topic/<이름>`)은 `site_topics.json`의 규칙으로 묶습니다. 카드의 `labels`가 규칙과 맞으면 저절로 들어갑니다.
- 모음에 어울리지 않는 밈이 들어가 있으면 그 모음의 `skip`에 카드 id를 넣습니다. 맨 앞에 보이고 싶은 밈은 `top`에 넣습니다.
- `python scripts/pages.py topics angry`를 치면 그 모음에 지금 어떤 밈이 들어가는지 나옵니다.
- 정치·실제 사건·성적 소재 태그가 붙은 카드, 출처를 못 찾은 카드, 일반인이 찍힌 카드는 페이지를 만들지 않습니다(검색에는 나옵니다).

## 지켜 주세요
1. **출처 2곳 규칙**: 새 카드는 서로 독립된 출처 2곳(나무위키·뉴스 기사·밈 해설 영상·커뮤니티 글 중)으로 확인해 `origin.src`, `origin.src2`에 적습니다. 두 곳을 못 맞추면 카드를 만들지 마세요.
2. **지어내지 않기**: 원문 대사·연도·출처·사용 예를 기억으로 쓰지 않습니다. 확인한 만큼만 쓰고, 원본 영상을 직접 보고 확인했으면 `verified: checked`, 문서로만 확인했으면 `web`, 모르면 `memory`.
3. **파일 넣지 않기**: 영상·짤·음원·스크린샷 파일을 PR에 넣지 않습니다. 링크와 시각만. (빈 틀은 `template.url` + 칸 좌표만)
   **남의 문장도 옮기지 않기**: 나무위키·기사·뉴스레터·해설 글에서 사실(언제, 어디서, 누가)만 확인하고 문장은 내 말로 짧게 씁니다. 원문 대사(`origin.line`)만 그대로 적습니다.
   위키백과 글은 CC BY-SA라서 문장을 가져오면 이 레포의 카드 라이선스(비영리 조건)와 맞지 않습니다. 사실만 확인하세요.
4. **넣지 않는 것**: 혐오·비하(인종·성별·장애·지역 등), 성적 소재, 사망·범죄 피해자를 조롱하는 밈, 개인정보가 들어간 카드. 정치·실제 사건에서 나온 밈은 받되 `risk.tags`를 반드시 답니다.
   - **일반인·미성년자 사진이 원본인 밈**은 카드는 받되 사진은 싣지 않습니다: `risk.level: high`, `risk.note`를 "실존 일반인 사진 — …"(아이면 "실존 일반인(미성년) 사진 — …")으로 시작하면 공개 사이트가 미리보기 없이 글자 카드와 원본 링크만 보여 줍니다. 얼굴을 바꾸거나 조롱하는 쓰임은 `avoid`에 적습니다.
5. **개인 정보·채널 이야기 없이**: 카드에 특정 채널·작품에서 썼다는 이야기, 내 컴퓨터 경로를 쓰지 않습니다(쓴 기록은 `local/uses.json`에 남습니다).
6. **`python scripts/meme.py check` 통과**, 같은 밈이 이미 있는지 먼저 검색(`meme.py search <이름>`, 뜻 모델이 있으면 `python scripts/embed.py dupes`).

## PR 단위
- 새 카드 묶음: 같은 분야 카드 5~20장 이내, 제목에 분야(예: "카드 추가: 2026 인터넷 밈 8장").
- 기존 카드 고치기(원본 시각·링크 수정, `verified` 올리기, 죽은 링크 정리 `meme.py dead`)는 따로 PR로. 고친 이유(어떤 영상의 몇 초에서 확인했는지)를 PR 설명에 적어 주세요.
- 코드 수정은 카드 PR과 섞지 마세요.

## 라이선스
PR을 올리면 아래에 동의하는 것으로 봅니다(PR 템플릿에 체크 칸이 있습니다).
- 코드: MIT ([LICENSE](LICENSE))
- 카드 글(`cards/*.yaml`, `synonyms.json`, `search_words.json`, `site_topics.json`): CC BY-NC-SA 4.0 ([CARDS_LICENSE.md](CARDS_LICENSE.md))

카드 글이 CC BY-NC-SA인 이유는 많은 카드가 나무위키 문서(CC BY-NC-SA 2.0 KR)를 보고 쓴 것이기 때문입니다. 참고한 문서 주소는 꼭 `origin.src`·`origin.src2`에 남겨 주세요. 그게 출처 표기입니다.
