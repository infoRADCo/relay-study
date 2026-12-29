"""NNK 5대 RS-485 버스 시험 (상태 읽기 01만 사용, 릴레이는 움직이지 않음)
예: py bus5.py COM9 115200 --ids 1-5 --min 60 --tag T5_100m"""
import argparse, csv, statistics, time
from collections import Counter
from datetime import datetime
import serial

def crc(b):
    c = 0xFFFF
    for x in b:
        c ^= x
        for _ in range(8): c = c >> 1 ^ (0xA001 if c & 1 else 0)
    return b + c.to_bytes(2, "little")

def judge(u, rx):
    if not rx: return "무응답"
    if len(rx) < 6: return "짧음"
    if crc(rx[:-2]) != rx: return "CRC"
    return "정상" if rx[:3] == bytes([u, 1, 1]) else "내용"

p = argparse.ArgumentParser()
p.add_argument("port"); p.add_argument("baud", type=int)
p.add_argument("--ids", default="1-5"); p.add_argument("--min", type=float, default=1)
p.add_argument("--tag", default="test"); p.add_argument("--timeout", type=float, default=0.2)
a = p.parse_args()
lo, hi = map(int, (a.ids + "-" + a.ids).split("-")[:2])
ids = range(lo, hi + 1)
gap = max(0.002, 35 / a.baud)                      # 명령 사이 3.5글자 이상 쉼
n, ms = {u: Counter() for u in ids}, {u: [] for u in ids}
name = f"{datetime.now():%m%d_%H%M%S}_{a.tag}_{a.baud}"

with serial.serial_for_url(a.port, a.baud, timeout=a.timeout) as s, \
        open(name + "_err.csv", "w", newline="", encoding="utf-8-sig") as f:
    log = csv.writer(f); log.writerow(["시각", "국번", "판정", "받은 값", "ms"])
    t0 = time.perf_counter(); end = t0 + a.min * 60
    try:
        while time.perf_counter() < end:
            for u in ids:
                time.sleep(gap)
                junk = s.read(s.in_waiting)        # 보내기 전에 들어온 값 = 버스 잡음
                t = time.perf_counter()
                s.write(crc(bytes([u, 1, 0, 1, 0, 8]))); rx = s.read(6)
                d = (time.perf_counter() - t) * 1000
                r = judge(u, rx); n[u][r] += 1
                if junk: n[u]["잡음"] += 1
                if r == "정상": ms[u].append(d)
                if r != "정상" or junk:
                    log.writerow([f"{datetime.now():%H:%M:%S.%f}", u, r + ("+잡음" if junk else ""), (junk + rx).hex(" "), f"{d:.1f}"]); f.flush()
    except KeyboardInterrupt: pass
    sec = time.perf_counter() - t0

out = [f"{name}  {sec / 60:.1f}분"]
tot = bad = 0
for u in ids:
    k = sum(v for x, v in n[u].items() if x != "잡음"); e = k - n[u]["정상"]; tot += k; bad += e
    m = sorted(ms[u]) or [0]
    out.append(f"국번 {u}: {k}건, 오류 {e} {dict(n[u])}, 중앙값 {statistics.median(m):.1f}ms, 99% {m[int(len(m) * .99)]:.1f}ms")
rate = f"{bad / tot:.2e}" if bad else f"0 (95% 상한 {3 / max(tot, 1):.1e})"
out.append(f"합계: {tot}건, 초당 {tot / sec:.1f}건, 오류 {bad}건, 오류율 {rate}")
print("\n".join(out)); open(name + ".txt", "w", encoding="utf-8").write("\n".join(out))
