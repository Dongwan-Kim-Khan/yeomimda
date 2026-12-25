---
name: meme-cards
description: 영상(릴스·쇼츠·틱톡)이나 캐러셀에 한국어 밈을 넣을 때 쓰는 밈 카드 묶음과 고르는 절차. 장면·대본 줄·감정에 맞는 밈(장면·짤·소리·문구)을 카드에서 찾아 원본 링크·시각·원형(원문 대사·생김새)대로 넣는 법·위험 표시를 알려 준다. '밈 넣자', '짤 추천', '이 장면에 맞는 밈', '여기 웃긴 짤 하나', '효과음 밈', '요즘 밈 뭐 있어', '이 밈 뭐야', '밈 알아서 넣어', '밈 카드 추가', 'meme for this scene', 'Korean meme', 'which meme fits this line' 같은 말에 쓴다. 한국 밈을 기억으로 지어내거나 이름만 grep하지 말고 이 카드부터 본다.
---

# 여밈다 — Korean Meme Cards (한국어 밈 카드)

카드 한 장 = 밈 하나 (`cards/<id>.yaml`). 카드에는 영상·그림 **파일이 없다** — 원본 링크(유튜브 등)와 시각, 원문 대사·생김새, 언제 쓰고 언제 피하는지, 위험 표시만 있다.
사용자 개인 규칙(말투·피할 밈·채널 취향)이 있으면 `$MEME_CARDS_HOME/local/NOTES.md`(없으면 `~/.meme-cards/local/NOTES.md`)를 **먼저** 읽는다.

## 도구
- **MCP 도구가 보이면 그걸 먼저 쓴다**: `search_memes`(이름·별명·뜻·보이는 것, `똥개`→강아지 밈처럼 은어·초성·오타도), `pick_memes`(장면 한 줄 → 선택지), `auto_memes`(여러 줄 → 줄마다 하나), `get_meme`(카드 전체·넣는 법), `fetch_meme_clip`(원본 구간 받기), `make_meme_image`(틀에 글자 얹기), `record_meme_use`(쓴 기록), `meme_preferences`(최근에 쓴 밈·논란 인물 밈을 그대로/뒤로/빼기, 단골 밈 지정).
- 아래 `${CLAUDE_PLUGIN_ROOT}`는 레포(yeomimda) 폴더다. Claude Code 플러그인이 아니면(Codex·Gemini CLI·Antigravity 등에 스킬 폴더만 복사한 경우) 사용자가 레포를 받아 둔 경로로 바꿔 읽는다. 경로를 모르면 MCP 도구를 쓰거나 사용자에게 한 번 묻는다.
- MCP가 없으면 같은 일을 CLI로: `python "${CLAUDE_PLUGIN_ROOT}/scripts/meme.py" <명령>` (`pick` · `auto` · `scan` · `search` · `show` · `fetch` · `make` · `use` · `lint` · `check` · `new` · `stats`).
- 뜻 검색 모델(`python "${CLAUDE_PLUGIN_ROOT}/scripts/embed.py" get`, 약 1.1GB)이 없으면 낱말 검색으로만 동작한다(결과에 안내가 붙는다). 모델이 없는 걸 사용자에게 한 번 알려 준다.
- 사용자가 직접 훑어보며 고르고 싶어 하면 로컬 사이트: `python "${CLAUDE_PLUGIN_ROOT}/scripts/site.py" serve` → http://127.0.0.1:8792/site/ (검색·종류 필터·원본 구간 재생·대본 줄마다 추천).

## 고르는 순서
- **기억·grep으로 밈 이름부터 정하지 않는다.** 아는 해외 짤 1등만 반복하게 된다. 장면마다 `pick`(또는 `auto`)을 돌린다. (사용자가 이름을 댄 밈은 예외 — 그게 우선이고, 카드가 없으면 카드부터 만든다)
- **1등만 가져오지 않는다.** `pick`이 주는 A·B·C 셋을 사용자에게 보이고 고르게 한다(사용자가 '알아서'라고 하면 그때만 내가 고르고 이유 한 줄).
- 최근 쓴 밈은 뒤로 밀린다(14일 안 -2.5, 45일 안 -1.0, `⏱최근 씀` 표시). 이번만 다르게 하려면 `--recent keep|back|hide`. 사용자가 썼던 밈을 계속 쓰고 싶다고 하면 `config recent keep`(MCP는 `meme_preferences(recent="keep")`), 특정 밈만이면 `config regular add <id>`(단골, 감점 없음)로 저장한다. **쓰면 바로 기록**: `use <id> --reel "<작품 이름>"` / `record_meme_use` — 기록이 없으면 감점도 안 된다. 기록은 카드가 아니라 `local/uses.json`(내 컴퓨터에만 남는 파일)에 쌓인다.

**오토 모드** — 사용자가 '오토로', '알아서 넣어'라고 하면 선택지를 묻지 않고 `auto "<줄 1>" "<줄 2>" … --reel "<작품>" --use`(또는 `auto_memes`):
- 줄마다 하나. 같은 작품 안에서 같은 밈 두 번 금지, 바로 앞과 같은 종류·같은 나라 쪽이 이어지면 감점(한 가지로 몰리지 않게).
- 맞는 카드가 약하면 그 줄은 **비운다**(억지로 넣지 않음). `⚠약함` 표시된 줄은 카드 뜻을 읽고 안 맞으면 비운다. 비운 줄은 밈 없이 편집한다.
- 사용자에게는 고른 것 전부와 줄별 한 줄(무엇을 왜)만 보이고, 바꾸라는 것만 바꾼다.
- 여러 줄 점검만 할 땐 `scan --file 줄목록.txt --k 5`(줄마다 상위 5장 + 점수, 빈 곳 찾기용).

1. **장면을 한 줄로**: 이 컷에서 시청자가 느낄 감정 + 상황 (예: "시험 망했는데 괜찮은 척").
2. `pick <한 줄>`: A = 1등, B = 1등과 **다른 나라 쪽**(한국↔해외, `origin.region`) 또는 다른 종류, C = 남은 종류(장면·짤 / 소리 / 문구·형식) 또는 요즘 밈. '더 보기'에 6장 더. 캐러셀(정지 화면)용이면 `--for carousel`로 소리 밈을 뺀다.
   뜻 검색도 엉뚱한 카드가 끼므로 셋 다 카드를 읽고 거른다 — 안 맞으면 더 보기에서 바꿔 넣는다. 이름·별명을 아는 밈은 `search <낱말>`이 빠르다.
3. `show <id>` / `get_meme`으로 카드 전체를 읽고 아래 '넣을 때 규칙'대로 넣는다.
4. 재료: `fetch <id>` → 받은 재료 폴더. 카드의 `fetch.urls`에 원본 링크와 구간(`start`~`end`)이 있으면 그 구간만 yt-dlp로 받는다(yt-dlp·ffmpeg 필요, 없으면 사용자에게 설치를 안내). 링크가 없으면 `query`로 원본(공식 채널 우선)을 찾아 쓰고, 찾은 링크를 카드에 적어 두면 다음 사람이 쓴다.
   짤 카드에 `template:`(빈 틀 + 글자 칸)이 있으면 받을 필요 없이 `make`로 글자만 얹어 바로 만든다.
5. 쓴 뒤 `use`로 기록.

## 넣을 때 규칙
- **원형 그대로**: 원문 대사·순서·말투는 `swap.keep`, 바꿔도 되는 건 `swap.change`(대상 낱말 정도)뿐. 바꾼 줄은 한 번에 읽혀야 한다. 사람들이 기억하는 말이 원문과 다르면 기억하는 말이 기준.
- **글자가 아니라 생김새로**: 장면 밈은 짤·장면(`origin.look`)으로 넣는다. 원본을 못 쓰면 **틀 재현**(같은 틀에 글자만 바꿈).
- **명대사는 TTS로 읽지 않는다**(`tts.ok: false`) → 원음·짤로. `tts.ok: true`면 `tts.read`의 끊어 읽기·강세대로.
- **소리 밈**: 앱의 '오디오 사용'이 가능하면 소리만 빌리고 화면은 내 것. 대사·박이 1초 안에 오게 시작점을 고른다. 효과음은 -12~-6dB, 음악보다 5~6dB 크게. 영어 대사 밈에 번역 자막을 달지 않는다.
- **배치** `edit.layout`: full(전체 화면) / hero(칸 주인공) / band(위 띠 글자) / sticker / audio_only. 최소 노출 시간 `edit.sec`.
- **첫 1초는 밈 말고 사람 + 한 줄**: 밈으로 시작하더라도 1초 안에 읽혀야 한다. 웃음이 3초 뒤에 오면 이탈한다.
- **낡음** `era.status`: now(요즘) / steady / classic(옛날 맛) / stale(낡음). stale은 일부러 옛날 느낌일 때만, 쓰기 전에 사용자에게 "낡은 밈"이라고 말한다.
- **확인 단계** `origin.verified`: local(만든 사람이 원본 보고 씀) > checked(원본 장면·소리로 확인) > web(나무위키·기사 등 문서로만 확인, `origin.src`) > memory(기억뿐).
  web·memory 카드는 쓰기 전에 원본 장면으로 원문·생김새를 확인하고, 확인되면 `checked`로 올린다(카드 고치기 → 기여). 에이전트가 판단한 `era.status`·`ages`·`risk`는 추정값이다.
- **위험** `risk.level`: high = 방송·영화·음악 저작권 → 개인 SNS 짧은 영상 정도에만, 학교·공모전·광고·외부 제출에는 쓰지 않는다. 남의 캐릭터 계정 그림은 쓰지 않는다.
- **위험 태그** `risk.tags`: politics(정당·정권 편 가르기) · real-incident(사망·범죄 피해자가 있는 사건) · sexual(성적) · hate(혐오). 태그가 붙은 카드는 search·pick·list에 **기본으로 안 나온다**(`--allow politics`처럼 사용자가 그 밈을 쓰자고 할 때만 켠다).
  (공개 카드 묶음에서는 hate 카드를 처음부터 뺐다.) 대본을 쓴 뒤 `lint <대본.txt>`로 태그 밈의 이름·원문이 섞였는지 확인할 수 있다.

## 틀 재현 (짤 만들기) — `make`
짤 카드의 `template:`(빈 틀 이미지 + 글자 칸 비율 좌표)에 글자를 얹어 PNG(움직이는 짤은 mp4)를 만든다.
- 칸 보기: `make <id>` → 번호·이름·스타일. 만들기: `make <id> --text "칸1" "칸2" … [--caption "위·아래 띠 글자"] [--out 경로] [--width 1080]`. MCP는 `make_meme_image(id, texts, caption)`.
  만든 경로를 출력한다. **만든 뒤엔 이미지를 직접 열어** 글자가 칸에 맞는지 본다.
- 글자는 칸 안에 맞게 크기를 줄이고 낱말 단위로 줄바꿈한다(`\n` = 강제 줄바꿈). 스타일은 칸마다: `outline` 흰 글씨 + 굵은 검정 테두리 / `dark` 검은 글씨 / `light` 흰 글씨.
- 반응 짤(칸 없음)은 `--caption`으로 위·아래 띠에 글자. 움직이는 틀(gif/mp4)은 같은 글자를 모든 프레임에 얹은 mp4로 나온다.
- 빈 틀 파일은 레포에 없다. `template.url`을 처음 만들 때 받아 로컬 캐시에 둔다. 글자가 이미 박힌 짤(`blank: false`)은 원래 글자째 쓰는 게 보통이다.
- 글꼴은 Pretendard Black(`fonts/`). 없으면 OS 한글 굵은 글꼴을 찾는다.
- 한계: 칸은 가로 글자 상자라 기울어진 판에는 글자가 판선을 넘을 수 있다 — 그런 틀은 `\n`으로 끊는다.

## 카드 형식
```yaml
id: muyaho                      # 파일 이름과 같게, 영어 소문자-하이픈
name: {ko: 무야호, en: Muyaho}
aliases: [그만큼 신나시는 거지]   # 검색용 다른 이름
kind: scene                     # scene(영상 장면) image(짤) sound(소리) line(대사·문구) format(구도·형식)
origin:
  source: 무한도전 (MBC) 알래스카 편
  year: 2010
  who: 말한 사람
  line: 원문 그대로
  look: 생김새 (화면 비율, 자막 모양, 색)
  verified: web                 # local checked web memory
  src: 확인한 문서 URL
  src2: 두 번째 출처 URL         # 새 카드는 서로 다른 출처 2곳
fetch:
  query: [유튜브 검색어]
  urls: [{url: ..., start: "1:23", end: "1:26", note: 공식 채널}]
meaning: 한 줄 뜻 (목록·검색에 쓰는 짧은 말)
explain: 풀어 쓴 뜻 30~220자, meaning이 아주 짧을 때만   # 나온 곳 + 뜻 + 언제 쓰나. 밈 페이지의 '뜻'에 나온다
emotion: [신남, 환호]           # 검색에 크게 반영
use_when: [언제 쓰나 — 구체적인 장면 3~5개("다이어트 첫날 저녁에 치킨 시킬 때"). 검색이 이 줄들로 카드를 찾는다]
avoid: [쓰면 안 되는 상황·방식]
swap: {keep: [바꾸면 안 되는 것], change: [바꿔도 되는 곳]}
edit: {layout: hero, sec: 2.0, audio: original, note: 넣는 법 메모,   # audio: original | none | tts_ok
       example: {situation: 시험 범위 반만 나옴, text: 완전 럭키비키잖아}}
tts: {ok: false, read: 끊어 읽기 표기}
era: {status: classic, ages: [20s, 30s], popular_since: 2026-11}
risk: {level: high, note: 방송사 저작권, tags: []}   # tags: politics real-incident sexual hate
labels: {see: [화면에 보이는 것], topic: [갈래], from: [나온 작품·프로그램], find: [사람들이 칠 만한 말]}   # 사이트 검색용 꼬리표
examples: [{where, url, note}]  # 남이 써서 터진 예
updated: 2026-12-14
```
쓴 기록(`our_uses`)은 카드에 쓰지 않는다 — `local/uses.json`에만 쌓인다(카드는 공유, 기록은 개인).

## 새 카드 만들기
- 기억으로 '요즘 밈'을 만들지 않는다. 나무위키·뉴스·밈 해설 영상·커뮤니티 글 중 **서로 다른 2곳**으로 확인된 것만 카드로 만든다(`src`·`src2`). 못 맞추면 '유래 미확인'으로 두고 카드를 만들지 않는다.
- `new <id> --ko 이름 --kind scene`으로 빈 카드를 만들고(처음엔 `verified: memory`) 채운 뒤 `check`가 OK여야 한다. 칸 이름은 영어, 내용은 한국어.
- 원본 영상·짤 파일을 레포나 카드에 넣지 않는다. 링크와 시각만 적는다.
- 혐오·비하·성적 소재, 사망·피해자 조롱 밈은 넣지 않는다.
- `stats`(`--todo`면 기억뿐·링크 없는 카드), `dead`(죽은 링크 찾기)로 상태를 본다. 자세한 기여 규칙은 레포의 `CONTRIBUTING.md`.
