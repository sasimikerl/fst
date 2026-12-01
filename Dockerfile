# 도커 파일

# 기본 이미지
FROM python:3.13-slim-trixie

# 시스템 패키지 설치
RUN apt-get update && \
    apt-get install -y curl && \
    apt-get install -y patch && \
    rm -rf /var/lib/apt/lists/*

# 일반 패키지 설치
RUN pip install pynini==2.1.7

# WeTextProcessing v1.3.0 다운로드 (sha256 검증)
RUN curl -fsSL "https://codeload.github.com/wenet-e2e/WeTextProcessing/tar.gz/refs/tags/v1.3.0" \
        -o /tmp/wetext.tar.gz && \
    echo "d7b45e878543306ebf8392ed8f529b8e1a6cb52b66a4fd6c90834d36df7498c8 /tmp/wetext.tar.gz" \
        | sha256sum -c - && \
    mkdir -p /opt/wetext && \
    tar -xzf /tmp/wetext.tar.gz -C /opt/wetext --strip-components=1 && \
    rm /tmp/wetext.tar.gz

# 작업 경로 이동
WORKDIR /opt/wetext

# 파일 복사
COPY wetext_ko.patch fst_compose.py checksums.txt /opt/wetext/

# 한국어 FST 생성
RUN mkdir -p /opt/wetext/fst && \
    patch -p1 < /opt/wetext/wetext_ko.patch && \
    python -m tn --language ko --cache_dir /opt/wetext/fst-cache && \
    python -m itn --language ko --cache_dir /opt/wetext/fst-cache && \
    python /opt/wetext/fst_compose.py && \
    [ -s /opt/wetext/fst/ko_tn.fst ] && \
    [ -s /opt/wetext/fst/ko_itn.fst ]
