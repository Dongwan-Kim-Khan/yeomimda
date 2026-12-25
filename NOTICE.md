# NOTICE — 이 레포에 들어 있는 것과 따로 받는 것

코드는 MIT([LICENSE](LICENSE)), 카드 데이터는 CC BY-NC-SA 4.0([CARDS_LICENSE.md](CARDS_LICENSE.md))입니다.
아래는 그 밖의 것들입니다.

## 레포에 들어 있는 것

### Pretendard (글꼴)
- 파일: `fonts/Pretendard-Black.otf` — 짤에 글자를 얹을 때(`make`) 씁니다.
- 라이선스: **SIL Open Font License 1.1**. 전문은 `fonts/OFL_pretendard.txt`.
- Copyright (c) 2021, Kil Hyung-jin (https://github.com/orioncactus/pretendard), with Reserved Font Name 'Pretendard'.
  Pretendard가 바탕으로 삼은 Source(Adobe), Inter(The Inter Project Authors), M PLUS 1(The M+ FONTS Project Authors)의 저작권 표시도 같은 파일에 있습니다.
- 사이트(`site/index.html`)는 글꼴 파일을 싣지 않고 jsDelivr의 Pretendard 웹 글꼴을 불러옵니다.

### 로고·아이콘
- 파일: `site/brand/` (여밈다 로고, 파비콘, 앱 아이콘).
- 이 레포에서 만든 것입니다. 워드마크 글자는 Pretendard 윤곽을 바탕으로 그렸습니다. 코드와 같이 MIT를 따릅니다.

## 레포에 없고, 쓰는 사람이 따로 받는 것

### 뜻 검색 모델 (선택)
`python scripts/embed.py get`을 실행한 사람의 컴퓨터(Hugging Face 캐시)에만 받아집니다. 레포에는 모델 파일이 없습니다.

| 쓰는 곳 | 받는 곳 (Hugging Face) | 라이선스 |
|---|---|---|
| 임베딩 | [`Xenova/bge-m3`](https://huggingface.co/Xenova/bge-m3)의 `onnx/model_int8.onnx` — [`BAAI/bge-m3`](https://huggingface.co/BAAI/bge-m3)를 ONNX로 바꾼 것 | 두 모델 카드 모두 **MIT** |
| 재순위 | [`arnauld-a/bge-reranker-v2-m3-onnx-quant-v2`](https://huggingface.co/arnauld-a/bge-reranker-v2-m3-onnx-quant-v2)의 `model_quant.onnx` — [`BAAI/bge-reranker-v2-m3`](https://huggingface.co/BAAI/bge-reranker-v2-m3)를 양자화한 것 | 원본 모델 카드는 **Apache-2.0**. 양자화 저장소에는 모델 카드와 라이선스 표기가 없습니다(2026-12-20 확인) |

### 원본 영상·짤·음원
카드에는 주소와 시각만 있습니다. `fetch`로 받은 파일은 받은 사람의 컴퓨터(`$MEME_CARDS_HOME/cache`)에만 남고, 권리는 각 저작권자에게 있습니다.
공개 사이트가 보여 주는 유튜브 표지·재생 화면도 유튜브 서버에서 바로 불러오는 것이며 이 레포에 저장하지 않습니다.

### 파이썬 패키지와 도구
`requirements.txt`의 패키지(PyYAML, Pillow, NumPy, mcp, onnxruntime, tokenizers, huggingface_hub, yt-dlp)와 ffmpeg는 각자 설치하며, 각 프로젝트의 라이선스를 따릅니다.

## 카드 글의 출처
카드마다 참고한 문서 주소가 `origin.src`·`origin.src2`에 있습니다. 나무위키 문서(CC BY-NC-SA 2.0 KR)를 참고한 카드가 많아 카드 데이터 전체를 CC BY-NC-SA 4.0으로 배포합니다. 자세한 내용은 [CARDS_LICENSE.md](CARDS_LICENSE.md).
