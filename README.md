# 여밈다 · yeomimda

<sub>Korean meme lookup for AI agents: 2,035 hand-structured meme cards (original line, source link + timestamps, when to use or avoid) with a Claude Code skill and a stdio MCP server. Tested on Claude Code and Antigravity (MCP); setup notes for Codex CLI, Gemini CLI, Antigravity, Cursor and Claude Desktop. <a href="#english">English ↓</a></sub>

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="여밈다, 여기 밈 다 있어요. Korean Meme Cards. Claude Code 스킬과 MCP 서버. 대본 한 줄을 넣으면 선택지 A·B·C, 원본 구간, 넣는 법 순서로 알려 줘요. 오른쪽은 밈 이름과 뜻만 적힌 글자 카드 벽이에요: this is fine 개, 지금 지쳤나요? 아니요, 슬픈 바이올린, 나락도 락이다.">
</p>

<p align="center">
  편집하다 밈이 필요할 때 <b>장면 한 줄만 말하면</b> 어울리는 한국 밈을 A·B·C로 골라 줘요.<br>
  밈 카드 <b>2,035장</b>에 원문 대사, 원본 링크와 시각, 피할 상황이 적혀 있어서 AI가 <b>밈을 지어내지 않고 원형대로</b> 넣어요.
</p>

<p align="center">
  <a href="https://yeomimda.pages.dev"><b>설치 없이 둘러보기 &rarr; yeomimda.pages.dev</b></a>
</p>

<p align="center">
  <a href="https://yeomimda.pages.dev"><img src="https://img.shields.io/badge/%EC%82%AC%EC%9D%B4%ED%8A%B8-%EB%91%98%EB%9F%AC%EB%B3%B4%EA%B8%B0-FF5A36" alt="사이트 둘러보기"></a>
  <a href="cards/"><img src="https://img.shields.io/badge/%EB%B0%88%20%EC%B9%B4%EB%93%9C-2,035%EC%9E%A5-FF5A36" alt="밈 카드 2,035장"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/%EC%BD%94%EB%93%9C-MIT-blue" alt="코드 MIT"></a>
  <a href="CARDS_LICENSE.md"><img src="https://img.shields.io/badge/%EC%B9%B4%EB%93%9C-CC%20BY--NC--SA%204.0-lightgrey" alt="카드 CC BY-NC-SA 4.0"></a>
</p>

## 이렇게 골라 줘요

<p align="center">
  <img src="./assets/readme/pick.svg" width="100%" alt="고르는 순서. 1 대본 한 줄 '시험 망했는데 괜찮은 척'을 넣어요. 2 선택지 A·B·C가 나와요: A 해외 짤 this is fine 개, B 한국 장면 지금 지쳤나요? 아니요, C 한국 소리 슬픈 바이올린. 1등, 다른 나라, 다른 종류가 섞여요. 3 고른 카드에서 원본 구간 4:46.4부터 4:51.5, 넣는 법, 피할 때, 위험 표시를 알려 줘요. 밈 파일은 레포에 없고 카드에는 글과 출처 링크·시각만 있어요.">
</p>

```
$ python scripts/meme.py pick "시험 망했는데 괜찮은 척" --no-sheet
(뜻 검색 여러 벡터 + 낱말 + 재순위)
A. [1등 · 해외]          this-is-fine     this is fine 개         [image]  다 망하는 중인데 괜찮은 척
B. [다른 나라 쪽 · 한국]  jichyeonna       지금 지쳤나요? 아니요   [scene]  누가 봐도 지쳤는데 아니라고 버팀
C. [다른 종류 · 한국]    sad-violin-meme  슬픈 바이올린           [sound]  바이올린 한 줄로 '슬프다' 과장 - 실패·좌절
더 보기: thumbs-up-crying-cat(엄지척 우는 고양이) · nakdo-rock(나락도 락이다) · manghaesseoyo(망했어요) · mentbung(멘붕) · …
```

출력 일부를 줄여 적었어요. 실제로는 카드마다 '언제 쓰는지', '피할 때', 확인 단계도 같이 나와요.

<p align="center">
  <img src="./assets/readme/demo.gif" width="720" alt="터미널에서 meme.py auto에 대본 세 줄을 넣으면 줄마다 밈을 하나씩 골라 주는 모습. 조회수 갑자기 터짐에는 over-9000, 친구가 아이디어 베낌에는 i-made-this, 기말 범위 보고 현타에는 기역빼기 이모티콘."><br>
  <b>여러 줄을 한꺼번에 주면 줄마다 하나씩 골라요</b> (오토 모드 · 같은 밈 두 번 금지, 최근 쓴 밈은 뒤로)
</p>

- 여러 줄을 한꺼번에: `python scripts/meme.py auto "조회수 갑자기 터짐" "친구가 아이디어 베낌" --no-sheet`
- '죽빵'처럼 모델이 모르는 은어는 은어 사전이 쉬운 말로 풀어서 찾아요.
- 맞는 카드가 아직 없는 상황도 있어요. 그런 줄은 비워 두고, [새 밈 제보](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose)로 알려 주세요.

## 30초 만에 써 보기

Claude Code에서 두 줄로 설치해요.

```
/plugin marketplace add Dongwan-Kim-Khan/yeomimda
/plugin install yeomimda@yeomimda
```

그다음 그냥 말하면 돼요.

```
시험 망했는데 괜찮은 척하는 장면에 맞는 밈 추천해 줘
```

파이썬이 있어야 하고, 처음 한 번 `pip install pyyaml pillow numpy mcp`가 필요해요. 다른 에이전트와 자세한 방법은 [설치](#설치)에 있어요.
설치 없이 구경만 하려면 → **[사이트](https://yeomimda.pages.dev)**

## 카드 한 장에 적혀 있는 것

<p align="center">
  <img src="./assets/readme/card.svg" width="100%" alt="카드 파일 cards/jichyeonna.yaml 한 장을 펼친 그림. 왼쪽에는 이름 '지금 지쳤나요? 아니요', 원문 대사, 생김새, 원본 유튜브 링크와 시작·끝 시각 4:46.4부터 4:51.5, 뜻이 있어요. 오른쪽에는 쓸 만한 상황, 피할 상황, 바꿔도 되는 부분, 그리고 확인 단계, 유행, TTS로 읽어도 되는지, 위험 표시가 있어요. 카드에는 글만 있고 그림·영상 파일은 없어요.">
</p>

카드 한 장이 파일 하나(`cards/<id>.yaml`)예요. 위 그림은 실제 카드 [`cards/jichyeonna.yaml`](cards/jichyeonna.yaml)의 내용을 옮긴 거예요.

- 원문 대사와 생김새
- **원본 유튜브 링크 + 시작·끝 시각**
- 뜻, 쓸 만한 상황, 피할 상황, 바꿔도 되는 부분
- TTS로 읽어도 되는지, 요즘 밈인지 낡은 밈인지
- 확인 단계(원본으로 확인 / 문서로만 확인 / 기억뿐)
- **위험 표시**(방송·영화 저작권, 정치·실제 사건·성적 소재 태그)

## 무엇이 들어 있나

| 무엇 | 하는 일 |
|---|---|
| **밈 카드 2,035장** (`cards/*.yaml`) | 장면·짤·소리·문구·형식. 카드마다 위 항목이 적혀 있어요. |
| **고르기** | 장면 한 줄 → 선택지 A·B·C(한국/해외, 장면/소리/문구가 섞이게). 여러 줄을 주면 줄마다 하나씩 골라요(오토 모드, 같은 밈 중복·최근 쓴 밈 감점). |
| **뜻 검색** | 이름이 아니라 "시험 망했는데 괜찮은 척" 같은 상황으로 찾아요(bge-m3 임베딩 + 재순위, 모델은 선택 설치). 은어 사전도 들어 있어요. |
| **틀 재현** | 빈 틀이 있는 짤은 글자만 얹어 바로 만들어요(`make`). |
| **고르기 사이트** | 검색·필터·원본 구간 재생·대본 줄마다 추천. `똥개`로 쳐도 강아지 밈이 나오고, 초성(`ㅇㅉㅌㅂ`)·오타·한/영 실수도 알아들어요. [공개 사이트](https://yeomimda.pages.dev)에서 바로 보거나 내 컴퓨터에서 띄워요. |
| **밈마다 페이지** | 뜻·유래·쓰는 법을 글로 적은 페이지가 밈마다 있어서 링크 하나로 보낼 수 있어요. 예: [킹받네](https://yeomimda.pages.dev/meme/king-batne). 상황·프로그램별 모음도 있어요. 예: [화날 때 쓰는 밈](https://yeomimda.pages.dev/topic/angry), [전체 목록](https://yeomimda.pages.dev/meme/) |

## 왜 만들었나

한국어 밈을 다루는 스킬·MCP가 없었어요. 그래서 편집할 때마다 기억나는 밈 한두 개(그것도 해외 짤)만 돌려 쓰게 돼요.
"원문·생김새·원본 시각·피할 때"를 카드로 미리 적어 두면 밈을 지어내지 않고 원형대로 넣을 수 있어요.

## 설치

<p align="center">
  <img src="./assets/readme/install.svg" width="100%" alt="쓰는 방법 네 가지. 1 플러그인: Claude Code에서 스킬과 MCP를 한 번에. 2 MCP 서버 + 스킬 폴더: Codex CLI, Gemini CLI, Antigravity. 3 MCP 서버만: Cursor, Claude 데스크톱 앱. 4 에이전트 없이: 사이트에서 검색하거나 명령줄 meme.py.">
</p>

| 에이전트 | 방식 | MCP 서버 | 스킬 | 확인 |
|---|---|---|---|---|
| **Claude Code** | ① 플러그인 | 플러그인이 같이 등록 | 플러그인에 포함 | 확인함 |
| **Codex CLI** | ② MCP + 스킬 폴더 | `codex mcp add` | `~/.agents/skills/` | 공식 문서 기준 |
| **Gemini CLI** | ② MCP + 스킬 폴더 | `gemini mcp add` | `gemini skills install` | 공식 문서 기준 |
| **Antigravity** | ② MCP + 스킬 폴더 | `mcp_config.json` | `~/.gemini/config/skills/` | 확인함 (MCP) |
| **Cursor** | ③ MCP만 | `~/.cursor/mcp.json` | 안내 없음 | 공식 문서 기준 |
| **Claude 데스크톱 앱** | ③ MCP만 | `claude_desktop_config.json` | 해당 없음 | 공식 문서 기준 |
| 에이전트 없이 | ④ 사이트 · 명령줄 | | | 확인함 |

'확인함'은 직접 시험한 것이에요. '공식 문서 기준'은 2026-12-21에 각 도구 공식 문서를 보고 적은 것이라, 설치한 버전의 `--help`나 문서로 한 번 확인해 주세요.

### 1) Claude Code 플러그인 (스킬 + MCP 한 번에)

```
/plugin marketplace add Dongwan-Kim-Khan/yeomimda
/plugin install yeomimda@yeomimda
```

터미널에서는 `claude plugin marketplace add Dongwan-Kim-Khan/yeomimda`, `claude plugin install yeomimda@yeomimda`로 같은 일을 해요.

MCP 서버는 `python`으로 `scripts/mcp_server.py`를 실행해요. 그 파이썬에 의존 패키지가 있어야 해요.

```
pip install -r requirements.txt          # 플러그인 폴더 안의 requirements.txt
python scripts/embed.py get              # (선택) 뜻 검색 모델 받기, 약 1.1GB
```

- `python`이 아니라 `python3`만 있는 환경이면 `.mcp.json`의 `command`를 바꾸세요.
- 스킬은 `/yeomimda:meme-cards`로도 부를 수 있고, "이 장면에 맞는 밈 추천해 줘"처럼 말하면 저절로 쓰여요.
- 플러그인 없이 MCP 서버만: `claude mcp add yeomimda -- python /경로/yeomimda/scripts/mcp_server.py`
- 플러그인 없이 스킬만: `skills/meme-cards/` 폴더를 `~/.claude/skills/meme-cards/`로 복사해요.

### 2) 다른 에이전트 (MCP 서버 + 스킬 폴더)

먼저 레포를 받아 두고 의존 패키지를 깔아요. 어느 에이전트든 여기까지는 같아요.

```
git clone https://github.com/Dongwan-Kim-Khan/yeomimda
cd yeomimda
pip install -r requirements.txt
```

MCP 설정 파일을 쓰는 도구는 모두 같은 모양이에요. 경로만 레포를 받은 자리로 바꾸세요(윈도는 `\\` 또는 `/`).

```json
{
  "mcpServers": {
    "yeomimda": {
      "command": "python",
      "args": ["/경로/yeomimda/scripts/mcp_server.py"]
    }
  }
}
```

<details>
<summary><b>Codex CLI</b></summary>

```
codex mcp add yeomimda -- python /경로/yeomimda/scripts/mcp_server.py
```

- 또는 `~/.codex/config.toml`에 `[mcp_servers.yeomimda]`를 만들고 `command`·`args`를 적어요.
- 스킬: `skills/meme-cards/` 폴더를 `~/.agents/skills/meme-cards/`(사용자) 또는 저장소의 `.agents/skills/`로 복사해요.
- 문서: https://developers.openai.com/codex/mcp
</details>

<details>
<summary><b>Gemini CLI</b></summary>

```
gemini mcp add -s user yeomimda python /경로/yeomimda/scripts/mcp_server.py
gemini skills install https://github.com/Dongwan-Kim-Khan/yeomimda --path skills/meme-cards --scope user
```

- MCP는 `~/.gemini/settings.json`의 `mcpServers`에 직접 적어도 돼요.
- 스킬은 `skills/meme-cards/` 폴더를 `~/.gemini/skills/` 또는 `~/.agents/skills/`에 복사해도 돼요.
- 문서: https://geminicli.com/docs/tools/mcp-server/ · https://geminicli.com/docs/cli/skills/
</details>

<details>
<summary><b>Antigravity</b></summary>

- MCP: 에이전트 패널 `…` → MCP Servers → Manage MCP Servers → View raw config에서 위 JSON을 넣어요. 파일은 전역 `~/.gemini/config/mcp_config.json`, 워크스페이스 `<워크스페이스>/.agents/mcp_config.json`이에요.
- 스킬: `skills/meme-cards/` 폴더를 전역 `~/.gemini/config/skills/meme-cards/` 또는 워크스페이스 `.agents/skills/meme-cards/`로 복사해요(앱·CLI는 `~/.agents/skills/`도 읽어요).
- 문서: https://antigravity.google/docs/mcp · https://antigravity.google/docs/skills
</details>

<details>
<summary><b>Cursor</b> (MCP만)</summary>

- `~/.cursor/mcp.json`(전역) 또는 프로젝트의 `.cursor/mcp.json`에 위 JSON을 넣어요. 안 되면 서버 항목에 `"type": "stdio"`를 더해 보세요.
- 스킬 폴더 자리는 공식 문서에서 확인하지 못해서 MCP만 안내해요.
</details>

<details>
<summary><b>Claude 데스크톱 앱</b> (MCP만)</summary>

- Settings → Developer → Edit Config로 설정 파일을 열고 위 JSON을 넣어요.
  - 윈도: `%APPDATA%\Claude\claude_desktop_config.json`
  - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- 저장한 뒤 앱을 완전히 껐다 켜요. 스킬은 이 방식으로 넣지 않아서 MCP만 써요.
</details>

- **스킬 폴더만 복사하면 스크립트가 없어요.** 레포 전체를 받아 두고 MCP 서버를 등록한 뒤에 스킬 폴더를 복사하거나 링크하세요. 스킬은 MCP 도구가 보이면 그걸 먼저 써요.
- 서버는 stdio로 동작해요. 도구는 `search_memes` · `pick_memes` · `auto_memes` · `get_meme` · `fetch_meme_clip` · `make_meme_image` · `record_meme_use` · `meme_preferences`.
- 최근에 쓴 밈은 기본으로 뒤로 밀려요. 썼던 밈을 계속 쓰고 싶으면 에이전트에게 “최근 쓴 밈도 그대로 추천해 줘” 또는 “무야호는 단골로 해 줘”라고 말하면 저장돼요(`meme.py config recent keep`, `config regular add muyaho`).

### 3) 명령줄만

```
git clone https://github.com/Dongwan-Kim-Khan/yeomimda
cd yeomimda
pip install -r requirements.txt
python scripts/meme.py pick "기말 범위 보고 현타"
python scripts/site.py serve            # 로컬 고르기 사이트 http://127.0.0.1:8792/site/
```

원본 영상 구간 받기(`fetch`)는 `yt-dlp`와 `ffmpeg`가 PATH에 있어야 해요.

### 뜻 검색 모델 받기 (선택)

```
python scripts/embed.py get
```

`bge-m3` int8 ONNX(약 570MB)와 재순위 `bge-reranker-v2-m3` int8(약 570MB)를 Hugging Face에서 한 번 받아요(합쳐 약 1.1GB).
**이 명령을 실행하기 전에는 저절로 받지 않아요.** 모델이 없으면 낱말 + 은어 사전 검색으로 동작하고, 결과에 안내가 붙어요. 처음 카드 벡터를 만들 때 몇 분 걸려요.
모델 출처와 라이선스는 [NOTICE.md](NOTICE.md)에 있어요.

### 내 컴퓨터에 쌓이는 것

쓴 기록(`local/uses.json`), 받은 재료·썸네일·검색 벡터(`cache/`), 만든 짤(`out/`)은 레포 폴더가 아니라 **`$MEME_CARDS_HOME`**(기본 `~/.meme-cards`)에 쌓여요. 플러그인을 업데이트해도 지워지지 않아요.
개인 규칙(말투, 피할 밈)은 `$MEME_CARDS_HOME/local/NOTES.md`에 적어 두면 스킬이 먼저 읽어요.

## 저작권·라이선스

- **레포에는 영상·짤·음원 파일이 없어요.** 카드에는 글(뜻·상황·원문 대사 한 줄)과 **출처 링크·시각**만 있어요. 원본은 각 저작권자의 것이에요.
- 원본 구간은 쓰는 사람이 자기 컴퓨터에서 `fetch`로 받아 로컬 캐시에만 둬요. 빈 틀 이미지도 레포에 없고 처음 만들 때 받아요.
- 방송·영화·음악 원본은 카드에 `risk.level: high`로 표시해 두었어요. 개인 SNS의 짧은 영상에서 인용할지는 쓰는 사람이 판단해요. 학교·공모전·광고에는 쓰지 않기를 권해요.
- 혐오 태그가 붙은 카드는 공개 묶음에서 뺐어요. 정치·실제 사건·성적 소재 태그 카드는 기본으로 검색에 나오지 않아요.

| 무엇 | 라이선스 |
|---|---|
| 코드 (`scripts/`, `site/`, 플러그인 설정, `skills/`) | MIT — [LICENSE](LICENSE) |
| 카드 데이터 (`cards/*.yaml`, `synonyms.json`, `search_words.json`, `site_topics.json`) | CC BY-NC-SA 4.0 — [CARDS_LICENSE.md](CARDS_LICENSE.md) |
| 글꼴 Pretendard, 뜻 검색 모델(레포에 없음) | [NOTICE.md](NOTICE.md) |

카드 글 일부는 나무위키 문서(CC BY-NC-SA 2.0 KR)를 보고 썼기 때문에 카드 데이터는 같은 조건의 최신판인 CC BY-NC-SA 4.0을 따라요.
카드 글을 가져다 쓸 때는 출처를 적고, 비영리로만, 고쳐서 나눌 때는 같은 라이선스로 나눠 주세요.
카드로 밈을 골라 내 영상을 만드는 데는 이 조건이 붙지 않아요(영상에 넣는 원본의 저작권은 별개예요).

**권리자·당사자라면**: 카드나 링크를 내리고 싶을 때 [이슈 → '삭제 요청'](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose)으로 알려 주세요.

## 카드 기여

카드 하나가 파일 하나(`cards/<id>.yaml`)라서 PR이 작아요.

- 카드에 없는 밈을 알려만 주셔도 돼요 → [사이트](https://yeomimda.pages.dev)에서 찾아보고 ‘넣어 달라고 하기’를 누르거나 [새 밈 제보](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose)
- 틀린 시각·죽은 링크·잘못된 원문 → [카드 고치기](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose)
- 직접 쓰기: 형식, 출처 2곳 규칙, 넣지 않는 것은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있어요. `python scripts/meme.py check`가 통과해야 해요.

---

## English

**Yeomimda** (여밈다, "all the memes are here") is **Korean Meme Cards**: a Korean meme lookup for AI agents. It ships 2,035 hand-structured meme cards, a Claude Code plugin (skill + stdio MCP server), a CLI, and a search site.

Give it a scene or a script line ("pretending I'm fine after bombing the exam") and it proposes three candidates, A/B/C, mixed on purpose: Korean vs. global, scene vs. sound vs. caption. Pass several lines and it picks one meme per line without repeating itself.

**What a card holds.** One YAML file per meme (`cards/<id>.yaml`): the original line and look, **source links with start and end timestamps**, the meaning, when to use and when to avoid it, what may be changed, whether TTS may read it, freshness, a verification level (checked against the source / documents only / memory only), and risk flags (broadcast or film copyright, politics, real incidents, sexual content). Hate-tagged cards are excluded from this release. **No media files are stored in this repo**; cards are text plus links.

**Try it without installing:** https://yeomimda.pages.dev (search, filters, per-line suggestions). Each meme also has its own page with a short English section, for example [muyaho](https://yeomimda.pages.dev/meme/muyaho). Cards are written in Korean.

### Install

| Agent | How | MCP server | Skill | Status |
|---|---|---|---|---|
| **Claude Code** | Plugin (skill + MCP) | registered by the plugin | bundled | tested |
| **Codex CLI** | MCP + skill folder | `codex mcp add` | `~/.agents/skills/` | per official docs |
| **Gemini CLI** | MCP + skill folder | `gemini mcp add` | `gemini skills install` | per official docs |
| **Antigravity** | MCP + skill folder | `mcp_config.json` | `~/.gemini/config/skills/` | tested (MCP) |
| **Cursor** | MCP only | `~/.cursor/mcp.json` | not covered | per official docs |
| **Claude Desktop** | MCP only | `claude_desktop_config.json` | n/a | per official docs |
| No agent | Website or CLI | | | tested |

"Tested" means I ran it myself. "Per official docs" was written from each tool's documentation on 2026-12-21, so check your installed version.

**Claude Code**

```
/plugin marketplace add Dongwan-Kim-Khan/yeomimda
/plugin install yeomimda@yeomimda
```

Then `pip install -r requirements.txt` in the plugin folder (the MCP server runs with `python`). Then ask in plain words for a meme that fits a scene.

**Any other agent**

```
git clone https://github.com/Dongwan-Kim-Khan/yeomimda
cd yeomimda
pip install -r requirements.txt
```

Register `scripts/mcp_server.py` as a stdio MCP server. Tools that use a JSON config all take the same shape:

```json
{
  "mcpServers": {
    "yeomimda": {
      "command": "python",
      "args": ["/path/to/yeomimda/scripts/mcp_server.py"]
    }
  }
}
```

- **Codex CLI**: `codex mcp add yeomimda -- python /path/to/yeomimda/scripts/mcp_server.py`, or `[mcp_servers.yeomimda]` in `~/.codex/config.toml`. Copy `skills/meme-cards/` to `~/.agents/skills/meme-cards/`.
- **Gemini CLI**: `gemini mcp add -s user yeomimda python /path/to/yeomimda/scripts/mcp_server.py`, then `gemini skills install https://github.com/Dongwan-Kim-Khan/yeomimda --path skills/meme-cards --scope user`.
- **Antigravity**: agent panel `…` → MCP Servers → Manage MCP Servers → View raw config (`~/.gemini/config/mcp_config.json`). Copy the skill to `~/.gemini/config/skills/meme-cards/` or the workspace `.agents/skills/meme-cards/`.
- **Cursor**: `~/.cursor/mcp.json` or the project's `.cursor/mcp.json`. Add `"type": "stdio"` if the server does not start.
- **Claude Desktop**: Settings → Developer → Edit Config (`%APPDATA%\Claude\claude_desktop_config.json` on Windows, `~/Library/Application Support/Claude/claude_desktop_config.json` on macOS), then quit and reopen the app.

Copying the skill folder alone is not enough, because the scripts live in the repo: clone the repo, register the MCP server, then copy or link the skill. The skill uses the MCP tools first when it sees them: `search_memes`, `pick_memes`, `auto_memes`, `get_meme`, `fetch_meme_clip`, `make_meme_image`, `record_meme_use`, `meme_preferences`.

**CLI only**: `python scripts/meme.py pick "<scene in Korean>"`, and `python scripts/site.py serve` for the local site. Fetching a source clip (`fetch`) needs `yt-dlp` and `ffmpeg` on PATH.

**Semantic search is optional**: `python scripts/embed.py get` downloads about 1.1 GB of ONNX models (bge-m3 + reranker). Nothing is downloaded until you run it; without the models, keyword + slang-dictionary search is used.

### License

- Code is MIT ([LICENSE](LICENSE)).
- Card data (`cards/*.yaml`, `synonyms.json`, `search_words.json`) is CC BY-NC-SA 4.0 ([CARDS_LICENSE.md](CARDS_LICENSE.md)), because many cards were written with reference to Namuwiki articles (CC BY-NC-SA 2.0 KR). Picking memes with the cards for your own video does not put that video under this license; the copyright of the original footage is a separate matter.
- Fonts and models: [NOTICE.md](NOTICE.md).
- Original videos, images and audio belong to their rights holders. Cards for broadcast, film and music sources are marked `risk.level: high`. To request removal of a card or link, open a ["삭제 요청" (removal request) issue](https://github.com/Dongwan-Kim-Khan/yeomimda/issues/new/choose).
- Contributions follow the two-independent-sources rule in [CONTRIBUTING.md](CONTRIBUTING.md).
