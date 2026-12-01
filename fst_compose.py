# 단일 FST 생성
# 사용법: python fst_compose.py [cache_dir] [fst_dir] [wetext_dir]

# 표준 패키지
import math
import os
import sys

# 상수 (인자로 대체 가능)
CACHE_DIR = sys.argv[1] if len(sys.argv) > 1 else "/opt/wetext/fst-cache"
FST_DIR = sys.argv[2] if len(sys.argv) > 2 else "/opt/wetext/fst"
WETEXT_DIR = sys.argv[3] if len(sys.argv) > 3 else "/opt/wetext"
SP = 0x20
Q = 0x22
BS = 0x5C

# R 단위 케이스 (토큰 간 공백 run 축소, 인용값/이스케이프 보존)
R_CASES = [
    ('word { value: "a" }  word { value: "b" } ',
     'word { value: "a" } word { value: "b" } '),
    ('word { value: "x  y" }  word { value: "z" } ',
     'word { value: "x  y" } word { value: "z" } '),
    ('word { value: "a\\"  b" } ', 'word { value: "a\\"  b" } '),
    ("a", "a"),
]

# sentinel 케이스 (knc 스모크 테스트의 결정적 케이스)
TN_CASES = [
    ("5000원", "오천원"),
    ("1,000,000원", "백만원"),
    ("15 달러", "십오 달러"),
    ("3.5", "삼점오"),
    ("abc 5000원 def", "abc 오천원 def"),
    ("사과와 바나나", "사과와 바나나"),
]
ITN_CASES = [
    ("오천원", "5000원"),
    ("백만원", "1000000원"),
    ("삼점오", "3.5"),
    ("일점오 달러", "1.5달러"),
    ("오천원짜리 제품은 오천원 입니다", "오천원짜리 제품은 5000원 입니다"),
    ("사과와 바나나", "사과와 바나나"),
    ("오천원이", "5000원 2"),
]


def build_r():
    # 토큰 wire 정규화 전사ducer: 토큰 간 공백 run을 1개로 축소 (인용값 내부 보존)
    # 상태: OUT, OUT_SP(공백 run 중), IN(인용값 내부), IN_ESC(\\ 다음)
    fst = Fst()
    out = fst.add_state()
    out_sp = fst.add_state()
    ins = fst.add_state()
    in_esc = fst.add_state()
    fst.set_start(out)
    fst.set_final(out)
    fst.set_final(out_sp)
    others = [i for i in range(256) if i not in (SP, Q)]
    for c in others:
        fst.add_arc(out, Arc(c, c, ONE, out))
    fst.add_arc(out, Arc(SP, SP, ONE, out_sp))
    fst.add_arc(out, Arc(Q, Q, ONE, ins))
    fst.add_arc(out_sp, Arc(SP, 0, ONE, out_sp))
    for c in others:
        fst.add_arc(out_sp, Arc(c, c, ONE, out))
    fst.add_arc(out_sp, Arc(Q, Q, ONE, ins))
    for c in range(256):
        if c == BS:
            fst.add_arc(ins, Arc(c, c, ONE, in_esc))
        elif c == Q:
            fst.add_arc(ins, Arc(c, c, ONE, out))
        else:
            fst.add_arc(ins, Arc(c, c, ONE, ins))
    for c in range(256):
        fst.add_arc(in_esc, Arc(c, c, ONE, ins))
    return fst


def apply_r(text):
    # R 전사ducer 1-best (pynini escape 입력)
    result = shortestpath(escape(text) @ build_r(), nshortest=1, unique=True)
    if result is None or result.num_states() == 0:
        return None
    return result.string()


def byte_acceptor(text):
    # 텍스트를 바이트 어셉터 FST로 변환 (C++ StringToFst와 동일)
    fst = Fst()
    state = fst.add_state()
    fst.set_start(state)
    for byte in text.encode("utf-8"):
        next_state = fst.add_state()
        fst.add_arc(state, Arc(byte, byte, ONE, next_state))
        state = next_state
    fst.set_final(state)
    return fst


def one_best(fst_fst, text):
    # 단일 FST 1-best 출력 (C++ FstToString과 동일: olabel 0 제외)
    result = shortestpath(compose(byte_acceptor(text), fst_fst),
                          nshortest=1, unique=True)
    if result is None or result.num_states() == 0:
        return None
    out = bytearray()
    state = result.start()
    while math.isinf(result.final(state)):
        arc = next(iter(result.arcs(state)), None)
        if arc is None:
            return None
        if arc.olabel:
            out.append(arc.olabel)
        state = arc.nextstate
    return out.decode("utf-8")


def check(label, text, expected, actual):
    if actual != expected:
        print(f"자기 점검 실패 [{label}]: {text!r} -> {actual!r} (기대 {expected!r})")
        sys.exit(1)


# wetext 패키지 경로 등록
sys.path.insert(0, WETEXT_DIR)

# 외부 패키지
from itn.korean.inverse_normalizer import InverseNormalizer
from pynini import Arc, Fst, Weight, compose, escape, shortestpath
from tn.korean.normalizer import Normalizer

ONE = Weight.one("tropical")


def main():
    # R 단위 검사
    for text, expected in R_CASES:
        check("R", text, expected, apply_r(text))

    # FST 로드 (한국어 FST 생성 단계의 캐시 번들)
    tn = Normalizer(cache_dir=CACHE_DIR)
    itn = InverseNormalizer(cache_dir=CACHE_DIR)
    r = build_r()
    composed_tn = compose(compose(tn.tagger, r), tn.verbalizer).optimize()
    composed_itn = compose(compose(itn.tagger, r), itn.verbalizer).optimize()

    os.makedirs(FST_DIR, exist_ok=True)
    composed_tn.write(os.path.join(FST_DIR, "ko_tn.fst"))
    composed_itn.write(os.path.join(FST_DIR, "ko_itn.fst"))

    # sentinel 자기 점검 (raw 바이트 1-best, C++ 프로세서와 동일 경로)
    for text, expected in TN_CASES:
        check("TN", text, expected, one_best(composed_tn, text))
    for text, expected in ITN_CASES:
        check("ITN", text, expected, one_best(composed_itn, text))
    print("자기 점검 통과")

    print(f"단일 FST: ko_tn.fst({composed_tn.num_states()} 상태, "
          f"{os.path.getsize(os.path.join(FST_DIR, 'ko_tn.fst'))} 바이트)")
    print(f"단일 FST: ko_itn.fst({composed_itn.num_states()} 상태, "
          f"{os.path.getsize(os.path.join(FST_DIR, 'ko_itn.fst'))} 바이트)")


if __name__ == "__main__":
    main()
