#!/bin/bash
# 한글 FST 빌드 및 체크섬 검증

set -euo pipefail

# FST 빌드 이미지 생성
docker build -t fst-build .

# FST 추출 (이미지 내 빌드 산출물을 out/ 디렉터리에 수집)
rm -rf out
mkdir -p out
docker run --rm --entrypoint cat fst-build /opt/wetext/fst/ko_tn.fst > out/ko_tn.fst
docker run --rm --entrypoint cat fst-build /opt/wetext/fst/ko_itn.fst > out/ko_itn.fst

# FST 체크섬 보고
md5sum out/ko_tn.fst out/ko_itn.fst

# 체크섬 대조 (참고)
exp_tn=$(awk '$2 == "ko_tn.fst" {print $1}' checksums.txt)
exp_itn=$(awk '$2 == "ko_itn.fst" {print $1}' checksums.txt)
act_tn=$(md5sum out/ko_tn.fst | cut -d' ' -f1)
act_itn=$(md5sum out/ko_itn.fst | cut -d' ' -f1)
if [ "$act_tn" = "$exp_tn" ] && [ "$act_itn" = "$exp_itn" ]; then
    echo "FST 체크섬 일치"
else
    echo "FST 체크섬 불일치 — 기존 FST 유지 후 원인 조사 필요"
fi
