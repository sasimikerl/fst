# FST

한글 숫자 변환용 OpenFST 바이너리 FST 파일과 생성 파이프라인입니다.

## FST 파일

- `ko_tn.fst` — 정규화 (아라비아 숫자 → 한글 숫자)
- `ko_itn.fst` — 역정규화 (한글 숫자 → 아라비아 숫자)

다운로드:

- https://github.com/sasimikerl/fst/raw/main/ko_tn.fst
- https://github.com/sasimikerl/fst/raw/main/ko_itn.fst

## 생성 파이프라인

| 파일 | 설명 |
|------|------|
| `Dockerfile` | FST 빌드 이미지 (python 3.13 + pynini 2.1.7 + WeTextProcessing v1.3.0) |
| `build.sh` | 빌드 실행, FST 수집 (`out/`), 체크섬 보고 |
| `fst_compose.py` | tagger∘R∘verbalizer 단일 FST 구성 + sentinel 자기점검 |
| `wetext_ko.patch` | 한국어 패치 (통화 기호 → 한글 단어, 통화 순서 value-first) |
| `checksums.txt` | WeTextProcessing tarball sha256 + FST md5 |

## 빌드

```
./build.sh
```

`out/` 디렉터리에 FST가 생성되고 `checksums.txt` 대비 체크섬을 보고합니다.

## 검증

- 빌드 시 `fst_compose.py`의 sentinel 자기점검이 실행됩니다.
- `out/` FST의 md5를 `checksums.txt`와 대조합니다.
- FST를 디렉터리에 배치하고 `knc_create` 로딩 후 knc 회귀 테스트를 실행합니다.

## 변경 이력

- 2026-12-01 — 생성 파이프라인 코드 추가 (Dockerfile, build.sh,
  fst_compose.py, wetext_ko.patch, checksums.txt)
