# NNK 릴레이 보드 추가 시험: 큰 시계 화면 + 통신 기록
# 준비: py -m pip install pyserial    실행: py nnk_test.py
#
# - [데모 시작]은 기초부터 하나씩 보여 주는 짧은 데모다. 끝나면 다음 데모가 저절로 골라진다.
# - [시험 시작]은 정해진 시험을, [수동 모드 시작]은 버튼으로 직접 조작하는 시험을 한다.
# - 할 때마다 results 폴더에 log.csv(통신 전체), traffic.txt(화면의 송수신 기록), summary.md(요약)가 생긴다.
# - 로그 맨 위에는 모든 설정과 판정 기준이, 맨 아래에는 답이 나온다. 로그만 봐도 무엇을 어떻게 했는지 알 수 있다.
# - [전체 결과 보기]는 지금까지 한 시험을 질문 6개에 맞춰 모으고, 아직 안 한 시험을 알려 준다.
# - 화면 시계와 log.csv의 "T+초"는 같은 시계다. 영상에서 본 숫자를 기록에서 바로 찾을 수 있다.
# - 이 프로그램은 끝날 때 끄기 명령을 자동으로 보내지 않는다. [전체 끄기]를 눌렀을 때만 보낸다.
import csv
import json
import math
import queue
import re
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("pyserial이 없습니다. 명령 창에 아래 줄을 붙여 넣고 Enter를 누르세요.\n")
    print(f'"{sys.executable}" -m pip install pyserial')
    input("\nEnter를 누르면 닫힙니다.")
    sys.exit(1)

VERSION = "v6 (2026-12-28)"
TIMEOUT = 0.2          # 응답을 기다리는 시간(초)
TRIES = 10             # 틀린 요청 반복 횟수
STEP_SEC = 10          # 처리량 단계마다 보내는 시간(초)
SOAK_SEC = 60          # 안정 확인 시간(초). 길게 하려면 600으로
QUIET = 40             # PC가 멈춘 상황을 만드는 시간(초). 30초보다 길게
GAP = 0.02             # 답을 받은 뒤 다음 명령까지 쉬는 시간(초). 처리량 시험은 3.5글자만 쉰다
PATTERN = 0x55         # 시험할 때 켜 두는 상태: 1, 3, 5, 7번
BAUDS = (9600, 38400, 57600, 115200)
BR = {9600: "1 OFF, 2 OFF", 38400: "1 ON, 2 OFF", 57600: "1 OFF, 2 ON", 115200: "1 ON, 2 ON"}
RESULTS = Path(__file__).resolve().parent / "results"


# ====================== 1. 명령 만들기, 응답 검사 ======================
def frame(*data):
    """명령 뒤에 CRC를 붙인다."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return bytes(data) + crc.to_bytes(2, "little")


def read_cmd(unit, code=0x01, addr=1, count=8):
    return frame(unit, code, addr >> 8, addr & 255, count >> 8, count & 255)


def write_all_cmd(unit, value):
    return frame(unit, 0x0F, 0, 1, 0, 8, 1, value)


def write_one_cmd(unit, relay, on):
    return frame(unit, 0x05, 0, relay, 0xFF if on else 0, 0)


def to_hex(data):
    return data.hex(" ").upper()


def numbers(value):
    return ",".join(str(n + 1) for n in range(8) if value >> n & 1)


def names(value):
    """상태값 0x55 -> '1,3,5,7 켜짐'"""
    return numbers(value) + "번 켜짐" if value else "모두 꺼짐"


def answer_length(buf):
    """지금까지 받은 바이트로 응답 전체 길이를 안다. 아직 모르면 None."""
    if len(buf) < 2:
        return None
    if buf[1] & 0x80:
        return 5
    if buf[1] in (1, 2, 3, 4):
        return 5 + buf[2] if len(buf) > 2 else None
    return 8


def check_answer(cmd, rx):
    if not rx:
        return "무응답"
    if len(rx) != answer_length(rx):
        return "길이 오류"
    if frame(*rx[:-2]) != rx:
        return "CRC 오류"
    if len(cmd) < 2 or rx[0] != cmd[0] or rx[1] & 0x7F != cmd[1]:
        return "다른 응답"
    if rx[1] & 0x80:
        return f"예외 응답 {rx[2]:02X}"
    if len(cmd) < 8:
        return "정상"
    if cmd[1] in (1, 2) and rx[2] != (cmd[4] * 256 + cmd[5] + 7) // 8:
        return "길이 오류"
    if cmd[1] in (3, 4) and rx[2] != 2 * (cmd[4] * 256 + cmd[5]):
        return "길이 오류"
    if cmd[1] in (5, 6, 15, 16) and rx[:6] != cmd[:6]:
        return "다른 응답"
    return "정상"


def explain_tx(cmd):
    """보낸 신호 1줄 설명"""
    if len(cmd) < 4:
        return "너무 짧아 해석할 수 없는 신호"
    bad = "" if frame(*cmd[:-2]) == cmd else f" [CRC 틀림, 맞는 값 {to_hex(frame(*cmd[:-2])[-2:])}]"
    unit, code, body = cmd[0], cmd[1], cmd[2:-2]
    who = "모든 보드(국번 0)" if unit == 0 else f"국번 {unit}"
    if len(body) < 4:
        return f"{who}: 기능 코드 {code:02X}, 해석할 수 없는 형식{bad}"
    addr, value = body[0] * 256 + body[1], body[2] * 256 + body[3]
    if code == 1 and (addr, value) == (1, 8):
        what = "릴레이 1~8번 상태 알려 줘"
    elif code in (1, 2):
        what = f"{'릴레이' if code == 1 else '입력'} 상태 읽기, 주소 {addr:04X}부터 {value}개"
    elif code in (3, 4):
        what = f"{'레지스터' if code == 3 else '입력 레지스터'} 읽기, 주소 {addr:04X}부터 {value}개"
    elif code == 5:
        what = f"릴레이 {addr}번 " + {0xFF00: "켜", 0: "꺼"}.get(value, f"값 {value:04X}(정해지지 않은 값)")
    elif code == 6:
        what = f"레지스터 {addr:04X}에 {value:04X} 쓰기"
    elif code == 15 and (addr, value) == (1, 8) and len(body) == 6:
        what = {0: "릴레이 모두 꺼", 0xFF: "릴레이 모두 켜"}.get(body[5], f"{numbers(body[5])}번만 켜고 나머지 꺼")
    elif code in (15, 16):
        what = f"{'릴레이' if code == 15 else '레지스터'} 여러 개 쓰기, 주소 {addr:04X}부터 {value}개, 값 {to_hex(body[5:])}"
    else:
        what = "이 프로그램이 모르는 기능 코드"
    return f"{who}: {what} ({code:02X}){bad}"


ERRORS = {1: "지원하지 않는 기능 코드", 2: "없는 주소", 3: "잘못된 값이나 개수", 4: "보드 내부 오류"}


def explain_rx(cmd, rx, judge):
    """받은 신호 1줄 설명. 보드가 답한 내용이며 실제 접점이 움직였다는 뜻은 아니다."""
    if not rx:
        return f"{TIMEOUT * 1000:.0f}ms 동안 답 없음"
    if judge.startswith("예외"):
        return f"국번 {rx[0]}: 거절함. {ERRORS.get(rx[2], '이유 코드 ' + format(rx[2], '02X'))} ({rx[1]:02X})"
    if judge not in ("정상", "값 다름"):
        return {"CRC 오류": "답이 깨져서 옴 (CRC 틀림)", "길이 오류": f"답 길이가 이상함 ({len(rx)}바이트)",
                "다른 응답": "보낸 명령과 맞지 않는 답"}.get(judge, judge)
    code = rx[1]
    if code == 1 and cmd[2:6] == b"\x00\x01\x00\x08":
        what = f"지금 {names(rx[3])}" + (" → 예상과 다름" if judge == "값 다름" else "")
    elif code in (1, 2, 3, 4):
        what = f"읽은 값 {to_hex(rx[3:-2])}"
    elif code == 5:
        what = f"릴레이 {rx[2] * 256 + rx[3]}번 {'켜기' if rx[4] else '끄기'} 명령 받았음"
    else:
        what = "쓰기 명령 받았음"
    return f"국번 {rx[0]}: {what} ({code:02X})"


def build_cmd(code, unit, addr, value, crc="맞는 CRC"):
    """화면에 적은 글자로 명령을 만든다. 잘못 적으면 무엇이 틀렸는지 ValueError로 알린다."""
    def number(text, base, top, name):
        try:
            n = int(text.strip(), base)
        except ValueError:
            n = -1
        if not 0 <= n <= top:
            raise ValueError(f"{name}을(를) 확인하세요")
        return n

    def words(text, name):
        text = "".join(text.split())
        try:
            return bytes.fromhex(text)
        except ValueError:
            raise ValueError(f"{name}은 16진수 두 자리씩 적으세요") from None

    if code == 0:
        data = words(value, "HEX")
        if not 1 <= len(data) <= 250:
            raise ValueError("HEX를 1~250바이트로 적으세요")
    else:
        u, a = number(unit, 10, 247, "국번"), number(addr, 16, 0xFFFF, "주소")
        data = bytes([u, code, a >> 8, a & 255])
        if code in (1, 2, 3, 4):
            n = number(value, 10, 2000 if code < 3 else 125, "개수")
            data += n.to_bytes(2, "big")
        elif code == 5:
            word = value.strip().upper()
            if word not in ("ON", "OFF"):
                raise ValueError("ON 또는 OFF로 적으세요")
            data += b"\xff\x00" if word == "ON" else b"\x00\x00"
        elif code == 15:
            digits = value.replace(",", "").replace(" ", "")
            if not digits or set(digits) - set("012345678"):
                raise ValueError("켤 번호를 1~8로 적으세요. 모두 끄기는 0")
            data += bytes([0, 8, 1, sum(1 << int(d) - 1 for d in set(digits) - {"0"})])
        elif code == 6:
            data += number(value, 16, 0xFFFF, "값").to_bytes(2, "big")
        else:
            body = words(value, "값")
            if not body or len(body) % 2 or len(body) > 246:
                raise ValueError("값은 0000 0001처럼 네 자리씩 적으세요")
            data += (len(body) // 2).to_bytes(2, "big") + bytes([len(body)]) + body
    if crc == "CRC 안 붙임":
        return data
    data = frame(*data)
    return data[:-1] + bytes([data[-1] ^ 1]) if crc == "틀린 CRC" else data


def exchange(ser, cmd, clock=time.perf_counter):
    """명령 1개를 보내고 응답을 받는다. (보낸 시각, 걸린 초, 받은 값, 앞에 남아 있던 값)"""
    left = ser.read(ser.in_waiting) if ser.in_waiting else b""
    start = clock()
    ser.write(cmd)
    rx = b""
    while True:
        part = ser.read(max(1, ser.in_waiting))   # 0.2초 안에 안 오면 빈 값
        rx += part
        need = answer_length(rx)
        if not part or (need is not None and len(rx) >= need):
            return start, clock() - start, rx, left


def open_port(cfg):
    return serial.Serial(cfg["port"], cfg["baud"], timeout=TIMEOUT, write_timeout=2)


def converter_info(port):
    """변환기 칩과 FTDI 대기시간(Latency Timer). 못 찾으면 '확인 안 됨'."""
    text = "확인 안 됨"
    for p in list_ports.comports():
        if p.device == port and p.vid:
            text = f"VID {p.vid:04X} PID {p.pid:04X}" + (" (FTDI)" if p.vid == 0x0403 else "")
    latency = "확인 안 됨"
    try:
        import winreg
        base = r"SYSTEM\CurrentControlSet\Enum\FTDIBUS"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as root:
            for i in range(winreg.QueryInfoKey(root)[0]):
                path = rf"{base}\{winreg.EnumKey(root, i)}\0000\Device Parameters"
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                        if winreg.QueryValueEx(key, "PortName")[0] == port:
                            latency = f"{winreg.QueryValueEx(key, 'LatencyTimer')[0]} ms"
                except OSError:
                    pass
    except (ImportError, OSError):
        pass
    return text, latency


def rotary_text(unit):
    return f"로터리 {unit % 16:X}, ADD {'ON' if unit > 16 else 'OFF'}"


def setting_lines(c):
    """설정을 로그에 적을 글자로 만든다."""
    return [f"[PC 설정] 포트 {c['port']} | 속도 {c['baud']}bps | 국번 {c['unit']} | 8비트, 패리티 없음, 정지 1비트",
            f"[보드 스위치] 로터리(SW1) {c['unit'] % 16:X} | ADD(DIP 3번) {'ON' if c['unit'] > 16 else 'OFF'}"
            f" | ERR(DIP 2번) {c['err']} | 120Ω(DIP 1번) {c['term']} | BR(SW2) {BR[c['baud']]}"]


# ====================== 2. 시계와 기록 ======================
class Stop(Exception):
    """[중지]를 눌렀을 때"""


class Run:
    """시험 1회. 시계, 통신, 기록을 맡는다. 화면은 이 값들을 읽어 보여 주기만 한다."""

    def __init__(self, test, cfg):
        self.test, self.cfg = test, cfg
        self.t0 = time.perf_counter()          # 시계 0초
        self.wall0 = datetime.now()
        self.last_tx = None                    # 마지막 송신 시각
        self.last_off = None                   # 마지막으로 '끄기'가 들어간 명령 시각
        self.started = False
        self.fast = False                      # 처리량 시험 중에는 화면을 천천히 갱신
        self.step, self.target = "준비", None  # target: 통신을 멈출 시간(초)
        self.state = None                      # 보드가 마지막으로 답한 상태
        self.jobs, self.auto = queue.Queue(), 0    # 수동 모드: 보낼 명령, 자동 읽기 간격(초)
        self.lock, self.shown_at = threading.Lock(), -9.0
        self.last_end = 0.0                    # 마지막 답을 받은 시각
        self.lines, self.results, self.answers = [], [], []
        self.marks, self.led = [], ""          # 스페이스바를 누른 시각, 눈으로 본 LED
        self.question, self.answer = None, ""
        self.go, self.stop = threading.Event(), threading.Event()
        self.ser, self.finished = None, False
        self.hold = False                      # 데모: 설명을 읽는 동안 10초마다 읽어 30초 꺼짐을 막는다
        stamp = self.wall0.strftime("%Y-%m-%d_%H%M%S")
        self.folder = RESULTS / (f"{stamp}_{test.key}_{cfg['baud']}_id{cfg['unit']:02d}"
                                 f"_ERR-{cfg['err']}_120-{cfg['term']}")
        self.folder.mkdir(parents=True)
        self.file = open(self.folder / "log.csv", "w", newline="", encoding="utf-8-sig")
        self.csv = csv.writer(self.file)
        self.csv.writerow(["시각", "T+초", "마지막 송신 후(초)", "종류", "내용", "보냄",
                           "받음", "응답시간(ms)", "판정", "상태값", "보낸 신호 설명", "받은 신호 설명"])
        self.text = open(self.folder / "traffic.txt", "w", encoding="utf-8")

    # ---- 기록 ----
    def t(self):
        return time.perf_counter() - self.t0

    def row(self, t, kind, text, tx="", rx="", ms="", judge="", state="", since=None, notes=("", "")):
        wall = (self.wall0 + timedelta(seconds=t)).strftime("%H:%M:%S.%f")[:-3]
        with self.lock:
            self.csv.writerow([wall, f"{t:.3f}" if self.started else "시작 전",
                               "" if since is None else f"{since:.3f}",
                               kind, text, tx, rx, ms, judge, state, *notes])
            self.file.flush()                  # 강제 종료되어도 여기까지는 남는다

    def show(self, kind, t, text):
        """송수신 기록 창과 traffic.txt에 한 줄 쓴다. t가 None이면 시각을 붙이지 않는다."""
        line = text if t is None else (f"T+{t:9.3f}" if self.started else "시작 전    ") + " " + text
        with self.lock:
            self.lines.append((kind, line))
            self.text.write(line + "\n")
            self.text.flush()

    def close_files(self):
        self.file.close()
        self.text.close()

    def event(self, text):
        t = self.t()
        self.row(t, "표시", text, since=None if self.last_tx is None else t - self.last_tx)
        self.show("표시", t, "● " + text)

    def result(self, text):
        self.results.append(text)
        self.event("결과: " + text)

    def answer_is(self, text):
        """질문에 대한 답. 로그 맨 아래와 summary.md, 전체 결과에 모인다."""
        self.answers.append(text)

    def mark(self):
        """사람이 눈으로 본 순간(스페이스바)"""
        t = self.t()
        since = None if self.last_tx is None else t - self.last_tx
        self.marks.append((t, since))
        self.event("스페이스바: 눈으로 본 순간" + ("" if since is None else f" (마지막 송신 후 {since:.2f}초)"))

    def block(self, kind, lines):
        for line in lines:
            self.show(kind, None, line)
            self.row(self.t(), "설정" if kind == "설정" else "정리", line)

    def header(self):
        """로그 맨 위: 이 로그만 봐도 조건을 모두 알 수 있게 적는다."""
        chip, latency = self.converter = converter_info(self.cfg["port"])
        self.block("설정", ["=" * 78, f"[시험] {self.test.key}  {self.test.name}   (프로그램 {VERSION})",
                          *describe(self.test), *setting_lines(self.cfg),
                          "   └ 스위치 값은 사용자가 맞췄다고 확인한 값입니다. PC는 스위치를 직접 읽지 못합니다.",
                          f"[변환기] {chip} | USB 대기시간 {latency}",
                          f"[통신 조건] 응답을 {TIMEOUT * 1000:.0f}ms까지 기다림 | 재시도 없음(준비 단계의 확인 읽기만 1번) | 명령 사이 {GAP * 1000:.0f}ms 쉼(C1, C2는 3.5글자) | 자동 끄기 명령 없음",
                          f"[시작] {datetime.now():%Y-%m-%d %H:%M:%S}   [저장] {self.folder}", "=" * 78])

    def check_link(self):
        """시작 전에 한 번 읽어 포트, 속도, 국번이 맞는지 확인한다."""
        judge = self.read("시작 전 연결 확인")[0]
        c = self.cfg
        if judge == "정상":
            self.event(f"설정 확인됨: 보드가 {c['port']}, {c['baud']}bps, 국번 {c['unit']}로 답함 "
                       "(ERR과 120Ω은 이 답으로 알 수 없음)")
        elif self.test.func in (d1, demo_address):
            self.event(f"국번 {c['unit']}로는 답이 없음({judge}). 어느 국번이 답하는지 찾아봅니다")
        else:
            raise RuntimeError(f"보드가 답하지 않음({judge}). 보드 전원, 배선, HTerm이 꺼져 있는지, "
                               f"스위치가 {rotary_text(c['unit'])}, BR {BR[c['baud']]}인지 확인하세요")

    def footer(self):
        """로그 맨 아래: 조건을 한 번 더 적고 답을 모은다."""
        self.block("답", ["=" * 78, f"[끝] {self.test.key}  {self.test.name}", *setting_lines(self.cfg),
                         *[f"[답] {a}" for a in self.answers or ["답을 낼 만큼 진행되지 않음"]],
                         f"[확인 범위] 보드 응답: {'확인함' if self.state is not None else '받지 못함'} | LED(눈으로 본 것): {self.led or '이 시험에서는 묻지 않음'}",
                         "            실제 접점: 확인 안 함 (붙었는지는 테스터, 개폐 시간은 오실로스코프 필요)",
                         "=" * 78])

    # ---- 통신 ----
    def note_tx(self, t, cmd):
        self.last_tx = t
        if len(cmd) < 8:
            return
        if (cmd[1] == 0x05 and cmd[4] == 0) or (cmd[1] == 0x0F and cmd[7] != 0xFF):
            self.last_off = t

    def send(self, cmd, text, expect=None):
        """보내고, 받고, 기록한다. (판정, 상태값, 걸린 ms, 받은 값)"""
        if self.stop.is_set():
            raise Stop
        gap = max(35 / self.ser.baudrate, 0.00175) if self.fast else GAP
        wait_until(self.last_end + gap)        # 너무 빨리 보내면 보드가 다음 명령을 놓칠 수 있다
        since = None if self.last_tx is None else self.t() - self.last_tx
        start, took, rx, left = exchange(self.ser, cmd)
        self.last_end = start + took
        start -= self.t0
        self.note_tx(start, cmd)
        return self.save(start, took, cmd, rx, left, text, expect, since)

    def save(self, start, took, cmd, rx, left, text, expect, since):
        judge, state = check_answer(cmd, rx), None
        if judge == "정상" and cmd[1] == 0x01 and cmd[2:6] == b"\x00\x01\x00\x08":
            state = self.state = rx[3]
            if expect is not None and state != expect:
                judge = "값 다름"
        if left:
            self.row(start, "남은 값", "보내기 전에 남아 있던 바이트", rx=to_hex(left))
            self.show("오류", start, f"← {to_hex(left)}  ;; 앞 명령의 늦은 답이거나 여분 신호")
        notes = explain_tx(cmd), explain_rx(cmd, rx, judge)
        self.row(start, "통신", text, to_hex(cmd), to_hex(rx), f"{took * 1000:.2f}", judge,
                 "" if state is None else f"{state:02X}", since, notes)
        # 처리량 시험은 1초에 1건과 오류만 화면에 보인다. 전체는 log.csv에 있다.
        if not self.fast or judge != "정상" or start - self.shown_at >= 1:
            self.shown_at = start
            self.show("보냄", start, f"→ {to_hex(cmd)}  ;; {notes[0]}")
            self.show("받음" if judge == "정상" else "오류", start + took,
                      f"← {to_hex(rx) or '(없음)'}  ;; {notes[1]}, {took * 1000:.1f}ms")
        return judge, state, took * 1000, rx

    def read(self, text="상태 읽기", expect=None):
        return self.send(read_cmd(self.cfg["unit"]), text, expect)

    def set_all(self, value):
        """0F로 상태를 만들고 01로 확인한다. 안 되면 시험을 멈춘다."""
        a = self.send(write_all_cmd(self.cfg["unit"], value), f"0F 쓰기: {names(value)}")
        b = self.read("쓴 뒤 확인", value)
        if b[0] == "무응답":
            self.result("준비 중 확인 읽기 1번에 답이 없어 다시 읽음")
            self.pause(0.1)
            b = self.read("쓴 뒤 다시 확인", value)
        if a[0] != "정상" or b[0] != "정상":
            raise RuntimeError(f"준비 실패: 쓰기 {a[0]}, 확인 {b[0]}. 배선, 국번, 속도를 확인하세요.")

    # ---- 기다리기, 묻기 ----
    def pause(self, seconds):
        if self.stop.wait(max(0, seconds)):
            raise Stop

    def silence(self, seconds, step):
        """마지막 송신부터 seconds초가 될 때까지 아무것도 보내지 않는다. 그 사이 스페이스바 시각을 돌려준다."""
        self.step, self.target = step, seconds
        self.event(f"통신 멈춤 시작: {seconds}초 동안 PC가 아무것도 보내지 않음")
        seen = len(self.marks)
        self.pause(self.last_tx + seconds - self.t())
        self.target = None
        return [since for _, since in self.marks[seen:]]

    def ask(self, text, entry=False):
        """화면에 안내를 띄우고 [다음]을 기다린다. entry=True면 적은 글을 돌려준다."""
        self.answer = ""
        self.go.clear()
        self.question = (text, entry)
        while not self.go.wait(0.05):
            if self.stop.is_set():
                raise Stop
            if self.hold and self.last_tx is not None and self.t() - self.last_tx > 10:
                self.read("설명을 보는 동안 켜 둔 상태를 지키는 읽기")
        self.question = None
        self.event(f"[다음] {text.splitlines()[0]}" + (f" -> {self.answer}" if entry else ""))
        return self.answer

    def ask_led(self, text="방금 LED는 어떤 상태였나요?"):
        return self.ask(text + "\n켜진 번호를 적으세요. 예: 1357  (모두 꺼짐은 0)", True) or "안 적음"

    def ask_same(self):
        """답은 이미 나온 뒤라, 여기서 [중지]를 눌러도 시험은 끝까지 한 것으로 본다."""
        try:
            self.led = self.ask("실제 LED도 로그와 똑같이 움직였나요?\n같음 / 다름(무엇이) / 못 봄", True) or "안 적음"
        except Stop:
            self.led = "안 적음"

    # ---- 전체 진행 ----
    def work(self):
        try:
            self.header()
            try:
                self.ser = open_port(self.cfg)
            except (OSError, serial.SerialException) as e:
                raise RuntimeError(f"{self.cfg['port']}를 열 수 없음. HTerm 같은 다른 프로그램이 쓰고 있는지, "
                                   f"변환기 USB와 COM 번호가 맞는지 확인하세요 ({e})") from None
            if self.test is not MANUAL:
                if self.test.func not in (t0_check, demo_signal):
                    self.check_link()
                self.ask("영상 녹화를 시작한 뒤 [다음]을 누르세요.\n이 화면과 보드 LED가 함께 보여야 합니다.")
                for n in (3, 2, 1):
                    self.step = f"{n}초 뒤 시작"
                    self.pause(1)
            self.t0, self.wall0 = time.perf_counter(), datetime.now()
            self.last_tx = self.last_off = None
            self.started = True
            self.event("시험 시작: 시계 0초")
            self.test.func(self)
            if self.test.led and self.last_tx is None:
                self.result("보낸 명령이 없어 시험하지 못함. [답]의 이유를 보고 다시 하세요")
            elif self.test.led:
                self.ask_same()
            self.step = ("끝. 녹화 중이면 멈추세요" if self.last_tx is not None else
                         "보낸 명령이 없음. 시험하지 못했습니다\n" + "".join(self.answers[-1:]))
        except Stop:
            self.step = "중지됨"
            self.result("사용자가 중지함")
        except Exception as e:
            self.step = "오류로 멈춤"
            self.result(f"오류: {e}" if type(e) is RuntimeError else f"오류: {type(e).__name__} {e}")
        finally:
            self.fast, self.target, self.question = False, None, None
            self.event("시험 종료. 자동으로 보낸 끄기 명령 없음")
            self.close_port()
            self.footer()
            self.summary()
            self.finished = True

    def close_port(self):
        try:
            if self.ser:
                self.ser.close()
        except Exception:
            pass

    def summary(self):
        c = self.cfg
        chip, latency = self.converter
        text = [f"# {self.test.key}. {self.test.name}", "", "| 항목 | 값 |", "|---|---|",
                f"| 시작 시각 (T+0) | {self.wall0:%Y-%m-%d %H:%M:%S}.{self.wall0.microsecond // 1000:03d} |",
                f"| 통신 | {c['port']}, {c['baud']}bps, 국번 {c['unit']} |",
                f"| 보드 스위치 | {rotary_text(c['unit'])}, ERR {c['err']}, 종단저항 {c['term']}, BR {BR[c['baud']]} |",
                f"| 변환기 | {chip}, 대기시간 {latency} |",
                f"| 응답 제한 시간 | {TIMEOUT * 1000:.0f} ms, 재시도 없음 |", "",
                *describe(self.test, "- "), "", "## 답", "", *[f"- {a}" for a in self.answers],
                f"- LED(눈으로 본 것): {self.led or '이 시험에서는 묻지 않음'}",
                "- 실제 접점: 확인 안 함 (테스터, 오실로스코프 필요)", "",
                "## 결과", ""] + [f"- {r}" for r in self.results] + [
                "", "## 자료", "", "- 통신 기록: [log.csv](log.csv)", "- 송수신 기록과 설명: [traffic.txt](traffic.txt)", "- 영상: [video.mp4](video.mp4)", "",
                "영상 속 시계의 `T+`와 log.csv의 `T+초`는 같은 시계다.", ""]
        (self.folder / "summary.md").write_text("\n".join(text), encoding="utf-8")

    def off_report(self, state, t_on):
        """켠 뒤에 끄기 명령이 있었는지로 누가 껐는지 가른다."""
        sent = self.last_off is not None and self.last_off > t_on
        if state is None:
            return "상태를 읽지 못함"
        if state == PATTERN:
            return "켜진 상태 유지"
        if state == 0 and not sent:
            return f"보드가 스스로 모두 끔 (T+{t_on:.2f}에 켠 뒤 보낸 끄기 명령 0건)"
        return f"상태 {state:02X} ({names(state)}), 끄기 명령 {'있음' if sent else '0건'}"

    def turn_on(self):
        self.set_all(PATTERN)
        return self.last_tx


def count_states(states):
    """[0x55, 0, 0] -> '3회 중 유지 1회, 모두 꺼짐 2회'"""
    n = len(states)
    parts = [("유지", states.count(PATTERN)), ("모두 꺼짐", states.count(0))]
    parts.append(("그 밖", n - sum(p[1] for p in parts)))
    return f"{n}회 중 " + ", ".join(f"{k} {v}회" for k, v in parts if v)


# ====================== 3. 시험 ======================
def t0_check(r):
    r.step = "연결 확인"
    good = 0
    for i in range(3):
        judge, state, ms, _ = r.read(f"상태 읽기 {i + 1}/3")
        good += judge == "정상"
        r.result(f"{i + 1}회: {judge}, 상태 {'-' if state is None else names(state)}, {ms:.1f} ms")
        r.pause(1)
    r.answer_is(f"3회 중 {good}회 정상 응답. " + ("포트, 속도, 국번이 맞음" if good == 3 else
                "포트, 속도, 국번, 배선, 전원을 확인해야 함"))


def silence_trials(r, times, after=True):
    first, later, marks = {}, [], []
    for i, sec in enumerate(times, 1):
        head = f"{i}/{len(times)}회"
        t_on = r.turn_on()
        hint = ("30초쯤 꺼질 것으로 예상" if sec > 30 else "30초 근처라 켜짐·꺼짐 모두 가능" if sec == 30
                else "아직 켜져 있는 것이 예상") if r.cfg["err"] == "ON" else "계속 켜져 있는 것이 예상"
        seen = r.silence(sec, f"{head} 통신 멈춤 {sec}초: {hint}\nLED가 꺼지면 스페이스바")
        since = r.t() - r.last_tx
        _, state, _, _ = r.read("통신 멈춤 뒤 첫 읽기")
        first.setdefault(sec, []).append(state)
        marks += seen[:1]
        r.result(f"{head} {since:.2f}초 통신 멈춤 뒤: {r.off_report(state, t_on)}"
                 + (f" | 눈으로 본 꺼짐 {seen[0]:.2f}초" if seen else ""))
        if after:                                   # A5: 제어 명령 없이 읽기만 다시 시작
            r.step = f"{head} 통신 복구 관찰: 읽기만 3초"
            back = []
            for _ in range(3):
                r.pause(1)
                back.append(r.read("복구 뒤 읽기")[1])
            same = all(s == state for s in back)
            later.append((state, same))
            r.result(f"{head} 복구 뒤 3초: " + ("첫 읽기와 같은 상태 유지" if same else
                     "상태 바뀜 " + " ".join("--" if s is None else f"{s:02X}" for s in back)))
    for sec, states in sorted(first.items()):
        r.answer_is(f"ERR {r.cfg['err']}, {sec}초 통신 멈춤: {count_states(states)}")
    if marks:
        r.answer_is(f"눈으로 본 꺼짐: 마지막 송신 후 {min(marks):.1f}~{max(marks):.1f}초 ({len(marks)}회)")
    if later:
        off = [same for state, same in later if state == 0]
        if off:
            r.answer_is(f"꺼진 뒤 통신 복구: {len(off)}회 중 {sum(off)}회가 새 제어 명령 전까지 꺼진 채 유지"
                        + (" (기존 출력 자동 복원 없음)" if all(off) else " (바뀐 경우가 있으니 결과 확인)"))
        else:
            r.answer_is("꺼진 경우가 없어 복구 뒤 복원 여부는 해당 없음")


def a1(r):
    silence_trials(r, [QUIET] * 2)


def a1b(r):
    silence_trials(r, [35, 32, 30, 28, 25], after=False)


def a2(r):
    silence_trials(r, [QUIET] * 2)


def keep_alive(r, cmd, name):
    t_on = r.turn_on()
    seen = []
    for i in range(5):
        seen += r.silence(10, f"{name}만 10초마다. LED가 꺼지면 스페이스바")
        r.send(cmd, f"{name} {i + 1}/5")
    r.pause(1)
    _, state, _, _ = r.read("마지막 정상 읽기")
    r.result(f"{name}만 50초: {r.off_report(state, t_on)}")
    r.answer_is(f"{name}만 10초마다 50초: " + (
        "켜진 상태 유지 → 이 통신이 30초 타이머를 되돌림 (A1에서 꺼지는 것을 확인했을 때만 유효)" if state == PATTERN else
        "모두 꺼짐 → 이 통신은 30초 타이머를 되돌리지 못함" if state == 0 else "판정 보류"))


def a3_1(r):
    keep_alive(r, read_cmd(r.cfg["unit"]), "정상 읽기")


def a3_2(r):
    keep_alive(r, read_cmd(r.cfg["unit"] % 32 + 1), "다른 국번 읽기")


def bad_crc(unit):
    good = read_cmd(unit)
    return good[:-1] + bytes([good[-1] ^ 0x01])


def a3_3(r):
    keep_alive(r, bad_crc(r.cfg["unit"]), "CRC 틀린 읽기")


def a4_kill(r):
    """통신만 하는 프로그램을 따로 띄우고 강제 종료한다. 시계는 이 화면에서 계속 간다."""
    c, states = r.cfg, []
    for i in range(1, 3):
        r.step = f"{i}/2회 통신 프로그램 실행"
        r.ser.close()
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--child",
                                  c["port"], str(c["baud"]), str(c["unit"])],
                                 stdout=subprocess.PIPE, text=True)
        try:
            t_on = None
            for _ in range(7):                      # 켜기 1번 + 읽기 6번
                line = child.stdout.readline()
                if not line:
                    raise RuntimeError("통신 프로그램이 시작되지 않음 (COM 번호 확인)")
                d = json.loads(line)
                start = d["wall"] - r.wall0.timestamp()
                cmd = bytes.fromhex(d["tx"])
                since = None if r.last_tx is None else start - r.last_tx
                r.note_tx(start, cmd)
                r.save(start, d["took"], cmd, bytes.fromhex(d["rx"]), b"", "별도 프로그램", None, since)
                if t_on is None:
                    t_on = start
            if r.state != PATTERN:
                raise RuntimeError("준비 실패: 별도 프로그램에서 켜지지 않음")
            r.pause(0.3)
        finally:
            child.kill()                            # Windows에서는 taskkill /F와 같은 강제 종료
            child.wait()
        r.event("통신 프로그램 강제 종료")
        r.silence(QUIET, f"{i}/2회 강제 종료 뒤 {QUIET}초. LED가 꺼지면 스페이스바")
        r.ser = open_port(c)
        since = r.t() - r.last_tx
        states.append(r.read("종료 뒤 첫 읽기")[1])
        r.result(f"{i}/2회 강제 종료, {since:.2f}초 뒤: " + r.off_report(states[-1], t_on))
    r.answer_is(f"ERR {c['err']}, 프로그램 강제 종료 {QUIET}초 뒤: {count_states(states)} (끄기 명령은 보내지 않음)")


def a4_usb(r):
    states = []
    for i in range(1, 3):
        t_on = r.turn_on()
        r.step = f"{i}/2회 지금 변환기 USB를 뽑으세요"
        for _ in range(120):
            r.pause(0.5)
            try:
                if r.read("USB 뽑기 전 읽기")[0] == "무응답":
                    r.event("응답 없음")
                    break
            except (OSError, serial.SerialException):
                r.event("USB 끊김 감지")
                break
        else:
            raise RuntimeError("60초 동안 USB가 뽑히지 않음")
        r.close_port()
        r.silence(QUIET, f"{i}/2회 USB 분리 {QUIET}초. LED가 꺼지면 스페이스바")
        r.ask("변환기 USB를 다시 꽂고 [다음]을 누르세요.")
        for n in range(20):
            try:
                r.ser = open_port(r.cfg)
                break
            except (OSError, serial.SerialException):
                r.pause(0.5)
        else:
            raise RuntimeError("포트를 다시 열지 못함 (COM 번호가 바뀌었는지 확인)")
        since = r.t() - r.last_tx
        states.append(r.read("다시 꽂은 뒤 첫 읽기")[1])
        r.result(f"{i}/2회 USB 분리, {since:.2f}초 뒤: " + r.off_report(states[-1], t_on))
    r.answer_is(f"ERR {r.cfg['err']}, 변환기 USB 분리 {QUIET}초 이상 뒤: {count_states(states)} (끄기 명령은 보내지 않음)")


def a6(r):
    states, leds = [], []
    for i in range(1, 3):
        r.step = f"{i}/2회 보드 전원 끄기"
        r.turn_on()
        r.ask("24V 어댑터를 콘센트에서 뽑고, 전원 LED가 꺼지면 [다음].")
        r.step = f"{i}/2회 전원 끈 채 5초"
        r.pause(5)
        r.ask("어댑터를 다시 꽂고 바로 [다음].\n릴레이 LED가 켜지는지 보세요.")
        r.step = f"{i}/2회 통신 없이 5초 관찰"
        r.pause(5)
        judge, state, _, _ = r.read("전원 켠 뒤 첫 읽기")
        r.result(f"{i}/2회 전원 재인가 뒤 첫 읽기({judge}): " + (
            "이전 출력 복원됨" if state == PATTERN else
            "상태를 읽지 못함" if state is None else f"{names(state)} 상태로 시작"))
        states.append(state)
        leds.append(r.ask_led("첫 읽기 전에 본 LED 상태는?"))
        r.result(f"{i}/2회 통신 전 LED: {leds[-1]}")
    r.led = "전원 켠 직후 " + ", ".join(leds)
    good = sum(s is not None for s in states)
    r.answer_is(f"ERR {r.cfg['err']}, 전원 재인가 뒤 출력: 이전 출력 복원 {states.count(PATTERN)}회, "
                f"모두 꺼짐 {states.count(0)}회, 그 밖 {2 - states.count(PATTERN) - states.count(0)}회")
    r.answer_is(f"전원 재인가 뒤 2회 중 {good}회가 같은 국번 {r.cfg['unit']}, {r.cfg['baud']}bps로 답함"
                + (" → 국번과 속도 설정 유지" if good == 2 else ""))


def a6b(r):
    r.turn_on()
    r.step = "어댑터를 뽑았다가 다시 꽂으세요. 꽂는 순간 스페이스바"
    lost, last_ok = False, r.t()
    while True:
        r.pause(0.1)
        t = r.t()
        ok = r.read("부팅 확인 읽기")[0] == "정상"
        if ok and lost:
            r.result(f"T+{t:.2f}초에 첫 정상 응답. 응답이 없던 시간 {t - last_ok:.2f}초")
            r.result(f"첫 상태: {names(r.state)}")
            plugged = [m for m, _ in r.marks if last_ok < m <= t]
            r.answer_is(f"전원을 꽂은 뒤 약 {t - plugged[-1]:.1f}초에 첫 정상 응답 (오차 약 0.5초)" if plugged else
                        "꽂는 순간 스페이스바를 누르지 않아 부팅 시간은 계산 못 함")
            r.answer_is(f"다시 켠 뒤 첫 상태: {names(r.state)}")
            return
        if ok:
            last_ok = t
        elif t - last_ok > 1.5:
            lost = True


def each_state(r):
    for value in [0] + [1 << n for n in range(8)] + [0x55, 0xAA, 0xFF, 0]:
        r.step = f"0F로 {names(value)}"
        r.send(write_all_cmd(r.cfg["unit"], value), f"0F 쓰기: {names(value)}")
        yield value
        r.pause(1.5)


def b1(r):
    bad = total = 0
    for value in each_state(r):
        total += 1
        bad += r.read("01 읽기", value)[0] != "정상"
    r.result(f"01 읽기: {total}개 상태 중 {total - bad}개가 쓴 값과 일치")
    r.answer_is(f"01로 읽은 상태가 쓴 상태와 {total}개 중 {total - bad}개 일치")


def ask_numbers(r, text, sizes):
    """16진수 주소와 값을 묻는다. 비워 두면 None, 잘못 적으면 다시 묻는다."""
    more = ""
    while True:
        words = r.ask(more + text, True).split()
        if not words:
            return None
        try:
            values = [int(w, base) for w, base in zip(words, sizes, strict=True)]
            if all(0 <= v <= 0xFFFF for v in values):
                return values
        except ValueError:
            pass
        more = "다시 적어 주세요. "


LAYOUTS = {                                         # 레지스터 값에서 릴레이 8개 상태를 꺼내는 방법
    "첫 레지스터의 아래 8비트": lambda d: d[1] if len(d) >= 2 else None,
    "첫 레지스터의 위 8비트": lambda d: d[0] if len(d) >= 2 else None,
    "레지스터 8개에 릴레이 1개씩": lambda d: sum(1 << n for n in range(8) if any(d[2 * n:2 * n + 2]))
    if len(d) == 16 else None,
}


def b2(r):
    asked = {}
    for code in (3, 4):
        asked[code] = ask_numbers(r, f"매뉴얼의 {code:02X} 읽기 주소(16진수)와 개수를 적으세요.\n"
                                  "적는 법: 0001 1   모르면 비워 두고 [다음]", (16, 10))
        if asked[code] is None:
            r.answer_is(f"{code:02X}: 주소를 적지 않아 확인하지 않음")
    if not any(asked.values()):
        return
    unit, seen = r.cfg["unit"], {code: [] for code, a in asked.items() if a}
    for value in each_state(r):
        r.read("01 읽기", value)
        for code in seen:
            judge, _, _, rx = r.send(read_cmd(unit, code, *asked[code]), f"{code:02X} 읽기")
            seen[code].append((value, judge, rx[3:-2] if judge == "정상" else b""))
    for code, rows in seen.items():
        addr, count = asked[code]
        good = [x for x in rows if x[1] == "정상"]
        where = f"{code:02X} (주소 {addr:04X}, {count}개)"
        r.result(f"{where}: 정상 응답 {len(good)}/{len(rows)}")
        if len(good) < len(rows):
            r.answer_is(f"{where}: 정상 응답 {len(good)}/{len(rows)}, 그 밖 "
                        f"{', '.join(sorted({x[1] for x in rows if x[1] != '정상'}))} → 비교 못 함. 주소를 다시 확인")
            continue
        r.result(f"{code:02X} 쓴 상태 → 읽은 값: " + ", ".join(f"{v:02X}→{to_hex(d)}" for v, _, d in good))
        how = next((k for k, get in LAYOUTS.items() if all(get(d) == v for v, _, d in good)), None)
        r.answer_is(f"{where}: " + (f"13개 상태 모두 01과 일치 ({how})" if how else
                                    "01과 바로 맞지 않음. 결과의 '쓴 상태 → 읽은 값'으로 배치를 확인해야 함"))


def b4(r):
    got = ask_numbers(r, "매뉴얼의 06/10 쓰기 주소와 '2번만 켜기' 값을 적으세요 (16진수).\n"
                      "적는 법: 0001 0002   모르면 비워 두고 [다음]", (16, 16))
    if got is None:
        r.answer_is("06, 10: 주소를 적지 않아 확인하지 않음")
        return
    addr, value = got
    head = addr.to_bytes(2, "big")
    cmds = {"06": frame(r.cfg["unit"], 6, *head, *value.to_bytes(2, "big")),
            "10": frame(r.cfg["unit"], 16, *head, 0, 1, 2, *value.to_bytes(2, "big"))}
    text = ("매뉴얼에서 확인한 주소가 맞으면 '예', 아니면 '아니요'를 적으세요.\n"
            + "\n".join(f"{k}: {to_hex(c)}" for k, c in cmds.items()))
    more = ""
    while (word := r.ask(more + text, True)) not in ("예", "네", "y", "Y"):
        if word in ("아니요", "아니오", "n", "N"):
            r.answer_is("06, 10: 사용자가 '아니요'를 골라 보내지 않음")
            return
        more = f"아직 보내지 않았습니다 (적은 글: {word or '없음'}). "
    for code, cmd in cmds.items():
        ends, judges = [], []
        for i in range(3):
            r.step = f"{code}으로 2번 켜기 {i + 1}/3"
            r.turn_on()
            r.pause(1)
            judges.append(r.send(cmd, f"{code} 쓰기")[0])
            ends.append(r.read("쓴 뒤 읽기")[1])
            r.pause(1)
        r.result(f"{code}: 응답 {judges}, 1,3,5,7번 켠 상태에서 쓴 뒤 "
                 + ", ".join("--" if e is None else f"{e:02X}({names(e)})" for e in ends))
        meaning = {0x02: "2번만 켜지고 나머지는 꺼짐 → 8개를 한꺼번에 덮어씀",
                   0x57: "2번만 더 켜짐 → 다른 채널은 그대로", 0x55: "상태 변화 없음"}
        r.answer_is(f"{code}: " + (meaning.get(ends[0], f"상태 {ends[0]:02X}, 값의 뜻을 매뉴얼에서 확인")
                                   if len(set(ends)) == 1 and ends[0] is not None else "3회 결과가 서로 다르거나 읽지 못함")
                    + f" (응답: {', '.join(sorted(set(judges)))})")


def b3(r):
    unit = r.cfg["unit"]
    steps = [("0F로 1,3,5,7 켜기", write_all_cmd(unit, 0x55), 0x55),
             ("05로 2번만 켜기", write_one_cmd(unit, 2, True), 0x57),
             ("05로 1번만 끄기", write_one_cmd(unit, 1, False), 0x56),
             ("0F로 2,4,6,8 켜기", write_all_cmd(unit, 0xAA), 0xAA),
             ("0F로 모두 끄기", write_all_cmd(unit, 0), 0)]
    good = []
    for text, cmd, expect in steps:
        r.step = text
        a = r.send(cmd, text)[0]
        b, state, _, _ = r.read("쓴 뒤 읽기", expect)
        r.result(f"{text}: 응답 {a}, 읽은 상태 {'-' if state is None else names(state)} → "
                 + ("정상" if a == b == "정상" else "다름"))
        good.append(a == b == "정상")
        r.pause(2)
    r.answer_is("05: " + ("지정한 1개만 바뀌고 나머지는 그대로" if all(good[1:3]) else "예상과 다름, 결과 확인"))
    r.answer_is("0F: " + ("8개를 한꺼번에 지정한 상태로 바꿈" if good[0] and all(good[3:]) else "예상과 다름, 결과 확인"))


def wait_until(t):
    """짧은 간격을 정확히 맞춘다."""
    while (left := t - time.perf_counter()) > 0:
        time.sleep(left - 0.002 if left > 0.004 else 0)


def burst(r, text, rate=None, seconds=None, number=None):
    """상태 읽기를 반복한다. rate=None이면 대기 없이. (초당 건수, 오류 수, 전체 수, 정상 응답시간들)"""
    gap = max(35 / r.cfg["baud"], 0.00175)          # 명령 사이 침묵: 3.5글자, 최소 1.75ms
    goal = f"{number:,}건" if number else f"{seconds:.0f}초"
    r.event(f"단계 시작: {text}, {goal}, " + (f"{1000 / rate:.0f}ms마다 1건" if rate else "답이 오면 바로 다음 명령"))
    begin, n, bad, times = time.perf_counter(), 0, {}, []
    while (number and n < number) or (seconds and time.perf_counter() - begin < seconds):
        wait_until(begin + n / rate if rate else time.perf_counter() + gap)
        judge, _, ms, _ = r.read(text, PATTERN)
        n += 1
        if judge == "정상":
            times.append(ms)
        else:
            bad[judge] = bad.get(judge, 0) + 1
            time.sleep(0.05)
        if n % 10 == 0:
            done = f"{n:,}/{number:,}건" if number else f"{time.perf_counter() - begin:.0f}/{seconds:.0f}초, {n:,}건"
            r.step = f"{text}\n{done}, 오류 {sum(bad.values())}건"
    speed = n / (time.perf_counter() - begin)
    errors = sum(bad.values())
    r.result(f"{text}: {n}건, 초당 {speed:.1f}건, 오류 {errors}건 ({errors / n * 100:.3f}%)"
             + (f" {bad}" if bad else ""))
    return speed, errors, n, times


def time_report(r, times):
    """응답시간 통계를 적고 글자로 돌려준다."""
    if len(times) < 100:
        r.result("정상 응답이 적어 응답시간 통계를 내지 않음")
        return "응답시간 통계 없음"
    q = statistics.quantiles(times, n=100)
    text = (f"응답시간(ms): 최소 {min(times):.1f}, 중앙값 {statistics.median(times):.1f}, "
            f"95% {q[94]:.1f}, 99% {q[98]:.1f}, 최대 {max(times):.1f}")
    r.result(text)
    return text


def c1(r):
    r.turn_on()
    r.fast = True
    _, errors, n, times = burst(r, "응답시간 1,000회", number=1000)
    c = r.cfg
    r.answer_is(f"{c['baud']}bps, 120Ω {c['term']}: 오류 {errors}/{n}건, {time_report(r, times)}")


def c2(r):
    r.turn_on()
    r.fast, best = True, 0
    for rate in (10, 20, 30, 40, 60, 80, 120, 160):
        speed, errors, _, _ = burst(r, f"목표 초당 {rate}건", rate, STEP_SEC)
        if errors or speed < rate * 0.99:
            r.result(f"초당 {rate}건: 미통과")
            break
        r.result(f"초당 {rate}건: 통과")
        best = rate
    speed, errors, _, _ = burst(r, "대기 없는 연속 전송", seconds=STEP_SEC)
    r.answer_is(f"{r.cfg['baud']}bps: 대기 없이 보냈을 때 초당 {speed:.1f}건, 오류 {errors}건")
    if not errors:
        best = max(best, speed)
    if not best:
        r.answer_is(f"{r.cfg['baud']}bps: 오류 없이 통과한 단계가 없음")
        return
    rate = best * 0.8
    for _ in range(3):
        speed, errors, n, times = burst(r, f"안정 확인: 초당 {rate:.1f}건", rate, SOAK_SEC)
        time_report(r, times)
        if not errors and speed >= rate * 0.99:
            r.answer_is(f"{r.cfg['baud']}bps 안정적 처리량: 초당 {rate:.1f}건 ({SOAK_SEC}초 동안 {n:,}건, 오류 0건)")
            return
        r.result(f"초당 {rate:.1f}건은 안정 기준 미달. 20% 낮춰 다시 측정")
        rate *= 0.8
    r.answer_is(f"{r.cfg['baud']}bps: 세 번 낮춰도 안정 기준을 만족하지 못함")


def d1(r):
    found = []
    for unit in range(1, 33):
        r.step = f"국번 {unit}에 읽기"
        if r.send(read_cmd(unit), f"국번 {unit} 읽기")[0] != "무응답":
            found.append(unit)
        r.pause(0.05)
    unit = r.cfg["unit"]
    r.answer_is(f"{rotary_text(unit)} → 1~32 중 답한 국번 {', '.join(map(str, found)) or '없음'}: "
                + (f"국번 {unit}만 답함, 정상" if found == [unit] else f"예상한 국번 {unit}과 다름"))


def wrong_then_good(r, cmd, name):
    r.turn_on()
    silent = first = 0
    for i in range(TRIES):
        r.step = f"{name} {i + 1}/{TRIES}"
        silent += r.send(cmd, name)[0] == "무응답"
        r.pause(0.1)
        first += r.read("바로 뒤 정상 읽기", PATTERN)[0] == "정상"
        r.pause(0.2)
    r.result(f"{name} {TRIES}회: 무응답 {silent}회")
    r.result(f"바로 뒤 정상 읽기: {first}/{TRIES}회가 첫 번에 정상 (출력 상태 {PATTERN:02X} 그대로인지도 검사)")
    r.answer_is(f"{name}: {TRIES}회 중 {silent}회 무응답. 바로 뒤 정상 요청은 {TRIES}회 중 {first}회가 첫 번에 성공하고 출력도 그대로")


def e1(r):
    wrong_then_good(r, read_cmd(r.cfg["unit"] % 32 + 1), "국번 틀린 읽기")


def e3(r):
    wrong_then_good(r, bad_crc(r.cfg["unit"]), "CRC 틀린 읽기")


def e2(r):
    right = r.cfg["baud"]
    wrong = 38400 if right != 38400 else 9600
    r.turn_on()
    silent, back = 0, []
    for i in range(1, 4):
        r.step = f"{i}/3회 PC만 {wrong}bps"
        r.event(f"PC 속도만 {wrong}bps로 바꿈 (보드는 {right}bps 그대로)")
        r.ser.baudrate = wrong
        judges = []
        for _ in range(TRIES):
            judges.append(r.send(read_cmd(r.cfg["unit"]), f"PC {wrong}bps로 읽기")[0])
            r.pause(0.1)
        r.ser.baudrate = right
        r.event(f"PC 속도를 {right}bps로 되돌림")
        r.pause(0.1)
        tries = next((n for n in range(1, 11) if r.read(f"되돌린 뒤 읽기 {n}", PATTERN)[0] == "정상"), None)
        r.result(f"{i}/3회 틀린 속도 {TRIES}회: 무응답 {judges.count('무응답')}회. 되돌린 뒤 "
                 + (f"{tries}번째 읽기에서 정상" if tries else "10번 안에 복구 안 됨"))
        silent += judges.count("무응답")
        back.append(f"{tries}번째" if tries else "복구 안 됨")
        r.pause(1)
    r.answer_is(f"보드 {right}bps, PC {wrong}bps: {3 * TRIES}회 중 {silent}회 무응답. 속도를 되돌린 뒤 정상 응답: {', '.join(back)}")


def n1(r):
    r.turn_on()
    unit = r.cfg["unit"]
    kinds = {}
    for text, cmd in (("02 기능 코드", read_cmd(unit, 0x02)), ("범위 밖 주소 0064 읽기", read_cmd(unit, 0x01, 0x64))):
        for _ in range(3):
            r.step = text
            judge, _, _, rx = r.send(cmd, text)
            r.result(f"{text}: {judge}, 받음 {to_hex(rx) or '없음'}")
            kinds.setdefault(text, set()).add(judge)
            r.pause(0.5)
    after = r.read("정상 읽기", PATTERN)[0]
    for text, judges in kinds.items():
        r.answer_is(f"{text}: {', '.join(sorted(judges))}")
    r.answer_is(f"그 뒤 정상 읽기: {after}")


def e_all(r):
    """잘못된 요청 네 가지를 이어서 한다."""
    for func in (e1, e2, e3, n1):
        func(r)


def manual(r):
    """버튼으로 넣은 명령을 순서대로 보낸다. [끝내기]를 누를 때까지 계속한다."""
    r.step = "수동 모드"
    tally, before = {}, None

    def go(cmd, text):
        nonlocal before
        judge, state, _, _ = r.send(cmd, text)
        tally[judge] = tally.get(judge, 0) + 1
        if state is not None:
            if before is not None and state != before:
                r.result(f"T+{r.last_tx:.2f}초: 그 사이 쓰기 명령이 없었는데 상태가 바뀜: {names(before)} → {names(state)}")
            before = state
        elif len(cmd) > 1 and cmd[1] in (5, 6, 15, 16):
            before = None                           # 쓰기 뒤에는 새로 읽은 값부터 비교

    try:
        go(read_cmd(r.cfg["unit"]), "연결 확인")
        while not r.stop.is_set():
            try:
                cmd, after = r.jobs.get(timeout=0.02)
            except queue.Empty:
                if r.auto and r.t() - r.last_tx >= r.auto:
                    go(read_cmd(r.cfg["unit"]), "자동 읽기")
                continue
            go(cmd, "수동 명령")
            if after and len(cmd) > 1 and cmd[1] in (5, 6, 15, 16):
                go(read_cmd(r.cfg["unit"]), "쓴 뒤 상태 읽기")
    except Stop:
        pass
    r.answer_is(f"보낸 명령 {sum(tally.values())}건: " + ", ".join(f"{k} {v}건" for k, v in tally.items()))


QUESTIONS = {
    1: "같은 동작을 다른 명령으로 수행하면?",
    2: "통신속도를 높이면 응답시간, 오류율, 처리량은?",
    3: "국번과 종단저항 설정을 바꾸면?",
    4: "PC 프로그램이 멈추면 출력은?",
    5: "통신이 복구되거나 보드 전원을 다시 켜면?",
    6: "잘못된 요청을 보내면?",
}


class Test:
    def __init__(self, key, q, name, minutes, func, how, judge, err=None, led=False):
        self.key, self.q, self.name, self.minutes, self.func = key, q, name, minutes, func
        self.how, self.judge, self.err, self.led = how, judge, err, led


def describe(test, mark=""):
    q = f"{test.q}번. {QUESTIONS[test.q]}" if test.q else "정해진 질문 없음"
    return [f"{mark}[질문] {q}", f"{mark}[방법] {test.how}", f"{mark}[판정] {test.judge}"]


STOPPED = "켠 뒤 보낸 끄기 명령이 0건인데 꺼졌으면 보드가 끈 것"
TESTS = [
    Test("T0", 0, "연결 확인", "10초", t0_check, "상태 읽기를 1초 간격으로 3번", "3번 모두 정상 응답"),
    Test("B1", 1, "01 읽기가 쓴 상태와 같은지", "30초", b1,
         "0F로 13가지 상태를 만들고 매번 01로 읽음", "쓴 상태와 읽은 상태가 13개 모두 같음", led=True),
    Test("B3", 1, "05와 0F 쓰기 차이", "15초", b3,
         "0F로 여러 개, 05로 1개를 바꾸고 01로 읽음", "05는 지정한 1개만, 0F는 8개 전체가 지정한 대로 바뀜", led=True),
    Test("B2", 1, "01, 03, 04 읽기 비교 (매뉴얼 주소 필요)", "1분", b2,
         "13가지 상태마다 01, 03, 04로 읽음", "03, 04에서 꺼낸 상태가 01과 13개 모두 같음"),
    Test("B4", 1, "06, 10 쓰기 비교 (매뉴얼 주소 필요)", "30초", b4,
         "1,3,5,7번을 켠 뒤 06, 10으로 '2번만 켜기' 값을 각 3번 씀", "2번만 남으면 전체 덮어쓰기, 1,3,5,7번도 남으면 개별 변경",
         led=True),
    Test("C1", 2, "응답시간 1,000회 (종단저항 비교에도 사용)", "1분", c1,
         "1,3,5,7번을 켜 두고 01 상태 읽기를 쉬지 않고 1,000번", "오류 수와 중앙값, 95%, 99%, 최대 응답시간을 다른 속도와 비교"),
    Test("C2", 2, "최대 처리량과 1분 안정 확인", "2~3분", c2,
         "초당 10,20,30…건을 10초씩 → 쉬지 않고 10초 → 통과한 최대값의 80%로 1분",
         "단계 통과: 오류 0건이고 목표의 99% 이상. 안정적: 1분 동안 오류 0건"),
    Test("D1", 3, "국번 설정 확인", "10초", d1,
         "보드를 한 국번에 맞추고 1~32 모든 국번에 상태 읽기", "맞춘 국번 하나만 답함"),
    Test("A1", 4, "ERR ON: 40초 통신 멈춤 2회 + 복구", "1분 30초", a1,
         "1,3,5,7번을 켜고 40초 동안 안 보냄 → 읽기만 3초. 2번 반복", STOPPED, "ON", True),
    Test("A1b", 4, "ERR ON: 꺼지는 시간 좁히기 (35초→25초)", "2분 30초", a1b,
         "켜고 35, 32, 30, 28, 25초 동안 안 보낸 뒤 한 번 읽음. 각 1번", "꺼진 시간과 켜져 있던 시간 사이가 실제 꺼지는 시간", "ON", True),
    Test("A2", 4, "ERR OFF: 40초 통신 멈춤 2회", "1분 30초", a2,
         "1,3,5,7번을 켜고 40초 동안 안 보냄 → 읽기. 2번 반복", "모두 켜진 채면 상태 유지", "OFF", True),
    Test("A3-1", 4, "정상 읽기만 10초마다", "1분", a3_1,
         "켠 뒤 쓰기 없이 읽기만 10초마다 50초", "50초 뒤에도 켜져 있으면 읽기가 30초 타이머를 되돌림", "ON", True),
    Test("A3-2", 4, "다른 국번 읽기만 10초마다", "1분", a3_2,
         "켠 뒤 다른 국번에만 10초마다 50초", "켜져 있으면 다른 보드 통신도 타이머를 되돌림", "ON", True),
    Test("A3-3", 4, "CRC 틀린 읽기만 10초마다", "1분", a3_3,
         "켠 뒤 CRC가 틀린 읽기만 10초마다 50초", "켜져 있으면 깨진 신호도 타이머를 되돌림", "ON", True),
    Test("A4-1", 4, "프로그램 강제 종료 2회", "2분", a4_kill,
         "따로 띄운 통신 프로그램이 켜고 읽는 중에 강제 종료 → 40초 뒤 읽음", STOPPED, None, True),
    Test("A4-2", 4, "변환기 USB 뽑기 2회", "2분", a4_usb,
         "켜고 읽는 중에 USB를 뽑음 → 40초 뒤 다시 꽂고 읽음", STOPPED, None, True),
    Test("A6", 5, "보드 전원 껐다 켜기 2회", "1분", a6,
         "켠 채로 전원을 5초 끊고 다시 켬. 제어 명령 없이 LED를 보고 읽음", "1,3,5,7번이 켜져 있으면 복원, 같은 국번·속도로 답하면 설정 유지"),
    Test("A6b", 5, "전원 켠 뒤 첫 응답까지 시간", "1분", a6b,
         "계속 읽으면서 전원을 뽑았다 꽂음. 꽂는 순간 스페이스바", "스페이스바부터 첫 정상 응답까지의 시간"),
    Test("E", 6, "잘못된 요청 4가지 한 번에 (E1+E2+E3+N1)", "40초", e_all,
         "국번 틀림 → PC 속도 틀림 → CRC 틀림 → 지원하지 않는 요청을 차례로 보내고 매번 정상 읽기로 돌아옴",
         "틀린 요청에는 정상 응답이 없고, 정상 요청으로 돌아오면 바로 답함"),
    Test("E1", 6, "국번 틀린 요청 10회", "10초", e1,
         "다른 국번으로 읽고, 바로 뒤에 정상 읽기. 10번", "틀린 요청은 무응답, 정상 요청은 첫 번에 성공"),
    Test("E2", 6, "PC 속도만 틀리게 3회", "15초", e2,
         "PC 속도만 바꿔 10번 읽고 되돌림. 3번 반복", "되돌린 뒤 몇 번째 읽기에서 정상인지"),
    Test("E3", 6, "CRC 틀린 요청 10회", "10초", e3,
         "CRC가 틀린 읽기를 보내고, 바로 뒤에 정상 읽기. 10번", "틀린 요청은 무응답, 정상 요청은 첫 번에 성공"),
    Test("N1", 6, "지원하지 않는 읽기 요청", "10초", n1,
         "02 기능 코드와 범위 밖 주소를 각 3번 읽음", "예외 응답 코드가 오는지, 무응답인지"),
]


# ====================== 데모: 기초부터 하나씩 ======================
class Demo(Test):
    """짧은 데모 하나. setup은 맞춰야 할 설정이며 고르면 화면에 저절로 들어간다."""
    def __init__(self, number, q, name, minutes, func, how, judge, led=False, **setup):
        self.setup = {"baud": 9600, "unit": 1, "err": "ON", "term": "OFF", **setup}
        super().__init__(f"DEMO{number:02d}", q, name, minutes, func, how, judge, self.setup["err"], led)


def compare(r, expect, actual, same):
    """예상과 실제를 나란히 적는다."""
    text = f"예상: {expect} / 실제: {actual} → {'예상대로' if same else '예상과 다름'}"
    r.result(text)
    r.answer_is(text)


def do(r, title, cmd, value, look):
    """설명을 보여 주고, [다음]을 누르면 보내고, 읽어서 예상과 비교한다."""
    r.step = title
    r.ask(f"할 일: {title}\n볼 것: {look}")
    judge = r.send(cmd, title)[0]
    state = r.read("보낸 뒤 상태 읽기")[1]
    compare(r, f"{title} 뒤 {names(value)}", "읽지 못함" if state is None else names(state),
            judge == "정상" and state == value)


def demo_signal(r):
    r.step = "PC가 묻고 보드가 답하기"
    cmd = read_cmd(r.cfg["unit"])
    r.ask(f"할 일: '지금 상태가 어때?'라고 한 번 물어보기\n보낼 신호: {to_hex(cmd)}")
    judge, state, ms, rx = r.send(cmd, "상태 묻기")
    for part, meaning in ((cmd[:1], "국번. 어느 보드에게 묻는지"), (cmd[1:2], "기능 코드. 01은 릴레이 상태 읽기"),
                          (cmd[2:4], "시작 주소. 1번 릴레이부터"), (cmd[4:6], "개수. 8개"),
                          (cmd[6:], "CRC. 신호가 깨졌는지 확인하는 값")):
        r.event(f"보낸 신호 풀이: {to_hex(part):6} = {meaning}")
    if judge == "정상":
        for part, meaning in ((rx[:1], "국번. 답한 보드"), (rx[1:2], "기능 코드"), (rx[2:3], "뒤에 오는 값의 바이트 수"),
                              (rx[3:4], f"릴레이 상태. {names(state)}"), (rx[4:], "CRC")):
            r.event(f"받은 신호 풀이: {to_hex(part):6} = {meaning}")
    compare(r, "보드가 답함", f"{judge}, {ms:.1f}ms", judge == "정상")


def demo_one(r):
    u = r.cfg["unit"]
    r.set_all(0)
    r.hold = True
    do(r, "1번 켜기 (05)", write_one_cmd(u, 1, True), 0x01, "1번 LED가 켜짐")
    do(r, "1번 끄기 (05)", write_one_cmd(u, 1, False), 0, "1번 LED가 꺼짐")


def demo_each(r):
    u, good = r.cfg["unit"], 0
    r.set_all(0)
    r.ask("할 일: 1번부터 8번까지 1초 간격으로 켜고, 다시 1번부터 끄기\n볼 것: LED가 번호 순서대로 켜지고 꺼짐")
    value = 0
    for on in (True, False):
        for n in range(1, 9):
            value = value | 1 << n - 1 if on else value & ~(1 << n - 1)
            r.step = f"{n}번 {'켜기' if on else '끄기'}"
            r.send(write_one_cmd(u, n, on), r.step)
            good += r.read("보낸 뒤 상태 읽기", value)[0] == "정상"
            r.pause(1)
    compare(r, "켜기 8번, 끄기 8번이 모두 맞음", f"16번 중 {good}번 맞음", good == 16)


def demo_many(r):
    u = r.cfg["unit"]
    r.set_all(0)
    r.hold = True
    do(r, "1,3,5,7번 한꺼번에 켜기 (0F)", write_all_cmd(u, 0x55), 0x55, "1,3,5,7번이 동시에 켜짐")
    do(r, "2번만 켜기 (05)", write_one_cmd(u, 2, True), 0x57, "2번이 더 켜지고 1,3,5,7번은 그대로")
    do(r, "2,4,6,8번 켜기 (0F)", write_all_cmd(u, 0xAA), 0xAA, "1,3,5,7번이 꺼지고 2,4,6,8번만 켜짐")
    do(r, "모두 끄기 (0F)", write_all_cmd(u, 0), 0, "모두 꺼짐")


def demo_bad(r, cmd, name, look):
    """틀린 요청을 보내고 바로 정상 요청으로 돌아온다."""
    r.set_all(PATTERN)
    r.hold = True
    r.step = name
    r.ask(f"할 일: {name} 3번, 바로 이어서 정상 읽기\n볼 것: {look}")
    bad = [r.send(cmd, name)[0] for _ in range(3)]
    judge, state, _, _ = r.read("정상 읽기", PATTERN)
    compare(r, "틀린 요청에는 답이 없음", f"3번 중 {bad.count('무응답')}번 답 없음", bad.count("무응답") == 3)
    compare(r, "정상 요청은 바로 답하고 출력은 그대로", f"{judge}, {'-' if state is None else names(state)}", judge == "정상")


def demo_unit(r):
    demo_bad(r, read_cmd(r.cfg["unit"] % 32 + 1), "다른 국번에게 묻기", "보드가 자기에게 온 것이 아니라 답하지 않음")


def demo_crc(r):
    demo_bad(r, bad_crc(r.cfg["unit"]), "CRC가 틀린 신호 보내기", "보드가 깨진 신호로 보고 답하지 않음")


def demo_baud(r):
    r.set_all(PATTERN)
    r.hold = True
    r.step = "PC 속도만 틀리게 하기"
    r.ask("할 일: PC만 38400bps로 3번 묻고, 9600bps로 되돌려 묻기\n볼 것: 속도가 다르면 답이 없고, 되돌리면 다시 답함")
    r.event("PC 속도만 38400bps로 바꿈 (보드는 9600bps 그대로)")
    r.ser.baudrate = 38400
    bad = []
    for _ in range(3):
        bad.append(r.read("틀린 속도로 읽기")[0])
        r.pause(0.1)
    r.ser.baudrate = r.cfg["baud"]
    r.event("PC 속도를 9600bps로 되돌림")
    r.pause(0.1)
    judges = [r.read(f"되돌린 뒤 읽기 {n}", PATTERN)[0] for n in range(1, 4)]
    compare(r, "속도가 다르면 정상 응답 없음", f"3번 중 정상 {bad.count('정상')}번", "정상" not in bad)
    compare(r, "되돌리면 첫 번에 정상", ", ".join(judges), judges[0] == "정상")


def demo_stop(r):
    on = r.cfg["err"] == "ON"
    r.step = "PC가 멈춘 상황 만들기"
    r.ask("할 일: 1,3,5,7번을 켜고 40초 동안 아무것도 보내지 않기\n볼 것: " +
          ("30초쯤 LED가 꺼짐. 꺼지는 순간 스페이스바" if on else "40초가 지나도 LED가 켜져 있음"))
    t_on = r.turn_on()
    seen = r.silence(40, "PC가 멈춘 상황: 40초 동안 안 보냄\n" +
                     ("30초쯤 꺼질 것으로 예상. 꺼지면 스페이스바" if on else "계속 켜져 있는 것이 예상"))
    state = r.read("40초 뒤 첫 읽기")[1]
    compare(r, "보드가 스스로 모두 끔" if on else "켜진 상태 유지", r.off_report(state, t_on),
            state == (0 if on else PATTERN))
    if seen:
        r.answer_is(f"눈으로 본 꺼짐: 마지막 송신 후 {seen[0]:.1f}초")
    if not on:
        return
    r.step = "통신 복구: 읽기만 5번"
    back = []
    for _ in range(5):
        r.pause(1)
        back.append(r.read("복구 뒤 읽기")[1])
    compare(r, "통신이 돌아와도 꺼진 채 유지", "모두 꺼짐 유지" if back == [0] * 5 else
            "상태 " + " ".join("--" if b is None else f"{b:02X}" for b in back), back == [0] * 5)
    r.hold = True
    do(r, "1번 켜기 (05)", write_one_cmd(r.cfg["unit"], 1, True), 0x01, "새 명령을 보내면 다시 켜짐")


def demo_keep(r):
    r.step = "읽기만 보내기"
    r.ask("할 일: 1,3,5,7번을 켜고 50초 동안 10초마다 '읽기'만 보내기\n볼 것: 30초가 지나도 LED가 켜져 있는지")
    t_on = r.turn_on()
    seen = []
    for i in range(5):
        seen += r.silence(10, f"읽기만 10초마다: {i * 10 + 10}/50초\nLED가 꺼지면 스페이스바")
        state = r.read(f"읽기 {i + 1}/5")[1]
    compare(r, "읽기도 통신이라 켜진 상태 유지", r.off_report(state, t_on), state == PATTERN)


def demo_power(r):
    r.hold = False
    r.step = "보드 전원 껐다 켜기"
    r.set_all(PATTERN)
    r.ask("1,3,5,7번을 켰습니다. 24V 어댑터를 콘센트에서 뽑고\n전원 LED가 꺼지면 [다음]")
    r.step = "전원 끈 채 5초"
    r.pause(5)
    r.ask("어댑터를 다시 꽂고 [다음]\n볼 것: 릴레이 LED가 다시 켜지는지")
    r.step = "통신 없이 5초 관찰"
    r.pause(5)
    judge, state, _, _ = r.read("전원 켠 뒤 첫 읽기")
    compare(r, "모두 꺼진 채 시작", "읽지 못함" if state is None else
            "이전 출력 복원됨" if state == PATTERN else names(state), state == 0)
    compare(r, "국번과 속도는 그대로", judge, judge == "정상")


def demo_speed(r):
    r.turn_on()
    r.step = "빠르게 200번 읽기"
    r.hold = True
    r.ask(f"할 일: {r.cfg['baud']}bps, 120Ω {r.cfg['term']}에서 쉬지 않고 200번 읽기\n볼 것: 응답시간과 오류 수")
    r.fast = True
    speed, errors, n, times = burst(r, "연속 읽기", number=200)
    r.fast = False
    r.answer_is(f"{r.cfg['baud']}bps, 120Ω {r.cfg['term']}: 초당 {speed:.1f}건, 오류 {errors}/{n}건, {time_report(r, times)}")
    r.event("지금까지 한 속도 데모 비교:")
    for run in load_runs():
        for text in run["answers"] if run["key"].startswith("DEMO") and run["done"] else []:
            if "초당" in text:
                r.event("   이전 " + text)
    r.event("   이번 " + r.answers[-1])


def demo_address(r):
    r.step = "보드의 국번 찾기"
    r.ask(f"할 일: 국번 1~32에게 차례로 묻기\n볼 것: {rotary_text(r.cfg['unit'])}일 때 국번 {r.cfg['unit']}만 답함")
    d1(r)


DEMOS = [
    Demo(1, 0, "신호 한 번 주고받기", "30초", demo_signal, "상태를 한 번 묻고 신호를 한 바이트씩 풀이", "보드가 답하면 연결 성공"),
    Demo(2, 1, "릴레이 1개 켜고 끄기 (05)", "30초", demo_one, "1번을 켜고 끔", "로그와 LED가 1번만 바뀜", led=True),
    Demo(3, 1, "1~8번 차례대로 켜고 끄기 (05)", "30초", demo_each, "1초 간격으로 하나씩", "16번 모두 읽은 상태가 맞음", led=True),
    Demo(4, 1, "여러 개 한꺼번에 (0F)와 05의 차이", "1분", demo_many, "0F → 05 → 0F → 0F 순서로 보냄",
         "05는 1개만, 0F는 8개 전체를 바꿈", led=True),
    Demo(5, 1, "켠 대로 읽히는지 (01)", "30초", b1, "13가지 상태를 만들고 01로 읽음", "13개 모두 일치", led=True),
    Demo(6, 1, "03, 04로 읽기 (매뉴얼 주소 필요)", "1분", b2, "같은 상태를 01, 03, 04로 읽음", "세 명령의 상태가 같음"),
    Demo(7, 1, "06, 10으로 쓰기 (매뉴얼 주소 필요)", "1분", b4, "1,3,5,7번을 켠 뒤 06, 10으로 2번 켜기",
         "2번만 남으면 전체를 덮어쓰는 명령", led=True),
    Demo(8, 6, "국번이 틀리면", "30초", demo_unit, "다른 국번에게 3번 묻고 정상 읽기", "무응답 뒤 바로 정상"),
    Demo(9, 6, "CRC가 틀리면", "30초", demo_crc, "CRC가 틀린 신호 3번 뒤 정상 읽기", "무응답 뒤 바로 정상"),
    Demo(10, 6, "PC 속도가 틀리면", "30초", demo_baud, "PC만 38400bps로 3번 묻고 되돌림", "되돌리면 바로 정상"),
    Demo(11, 4, "PC가 멈추면: ERR ON", "1분 30초", demo_stop, "켜고 40초 동안 안 보냄 → 읽기만 → 새 명령",
         "끄기 명령 0건인데 꺼지면 보드가 끈 것", led=True),
    Demo(12, 4, "읽기만 계속 보내면: ERR ON", "1분", demo_keep, "켜고 50초 동안 10초마다 읽기만", "30초가 지나도 켜져 있으면 읽기가 꺼짐을 막음", led=True),
    Demo(13, 5, "보드 전원을 껐다 켜면", "1분", demo_power, "켠 채로 전원을 끊었다 켬", "출력이 돌아오는지, 설정이 그대로인지", led=True),
    Demo(14, 2, "속도 9,600bps", "30초", demo_speed, "쉬지 않고 200번 읽기", "응답시간과 오류 수를 다른 속도와 비교"),
    Demo(15, 4, "PC가 멈추면: ERR OFF", "1분", demo_stop, "켜고 40초 동안 안 보냄", "40초 뒤에도 켜져 있으면 상태 유지", led=True, err="OFF"),
    Demo(16, 2, "속도 38,400bps", "30초", demo_speed, "쉬지 않고 200번 읽기", "9,600bps와 비교", baud=38400),
    Demo(17, 2, "속도 57,600bps", "30초", demo_speed, "쉬지 않고 200번 읽기", "앞 속도와 비교", baud=57600),
    Demo(18, 2, "속도 115,200bps", "30초", demo_speed, "쉬지 않고 200번 읽기", "앞 속도와 비교", baud=115200),
    Demo(19, 3, "종단저항 120Ω ON", "30초", demo_speed, "115200bps에서 120Ω만 켜고 200번 읽기", "바로 앞 데모(OFF)와 비교",
         baud=115200, term="ON"),
    Demo(20, 3, "국번 16", "30초", demo_address, "로터리 0, ADD OFF로 맞추고 1~32에게 묻기", "16만 답함", unit=16),
    Demo(21, 3, "국번 17", "30초", demo_address, "로터리 1, ADD ON으로 맞추고 1~32에게 묻기", "17만 답함", unit=17),
    Demo(22, 3, "국번 32", "30초", demo_address, "로터리 0, ADD ON으로 맞추고 1~32에게 묻기", "32만 답함", unit=32),
]


MANUAL = Test("M", 0, "수동 모드", "", manual, "버튼과 직접 만든 명령을 보냄", "로그의 응답과 LED를 보고 사람이 판단")


# ====================== 4. 전체 결과 모으기 ======================
def plan():
    """질문별로 해야 할 시험과 조건. (시험 번호, 조건)"""
    yield from ((k, {}) for k in ("B1", "B3", "B2", "B4"))
    for key in ("C1", "C2"):
        yield from ((key, {"baud": b, "term": "OFF"}) for b in BAUDS)
    yield from (("D1", {"unit": u}) for u in (1, 2, 4, 8, 15, 16, 17, 31, 32))
    yield from (("C1", {"baud": b, "term": "ON"}) for b in (9600, 115200))
    yield from ((k, {}) for k in ("A1", "A1b", "A2", "A3-1", "A3-2", "A3-3"))
    yield from ((k, {"err": e}) for k in ("A4-1", "A4-2") for e in ("ON", "OFF"))
    yield from (("A6", {"err": e}) for e in ("ON", "OFF"))
    yield from ((k, {}) for k in ("A6b", "E"))


def load_runs():
    """results 폴더의 summary.md를 모두 읽는다."""
    runs = []
    for path in sorted(RESULTS.glob("*/summary.md")):
        m = re.fullmatch(r"(\d{4}-\d\d-\d\d_\d{6})_(.+)_(\d+)_id(\d+)_ERR-(ON|OFF)_120-(ON|OFF)", path.parent.name)
        if not m:
            continue
        text = path.read_text(encoding="utf-8")

        def part(title):
            body = text.partition(f"## {title}\n")[2].partition("\n## ")[0]
            return [x[2:] for x in body.splitlines() if x.startswith("- ")]

        results = part("결과")
        answers = [x for x in part("답")[:-1] if "묻지 않음" not in x]
        skipped = any(w in x for x in answers for w in ("확인하지 않음", "보내지 않음", "비교 못 함", "계산 못 함"))
        runs.append({"folder": path.parent.name, "key": m[2], "baud": int(m[3]), "unit": int(m[4]), "err": m[5],
                     "term": m[6], "answers": answers, "results": results,
                     "done": not skipped and not any(x == "사용자가 중지함" or x.startswith("오류:") for x in results)})
    return runs


def report():
    """질문별 답과 안 한 시험을 모아 (화면 줄들, 남은 수)를 돌려주고 report.md를 쓴다."""
    runs, tests = load_runs(), {t.key: t for t in TESTS}
    lines, md, left, last_q = [], ["# NNK 릴레이 보드 추가 시험 전체 결과", "", f"만든 시각: {datetime.now():%Y-%m-%d %H:%M}"], 0, 0
    label = {"baud": "{}bps", "unit": "국번 {}", "err": "ERR {}", "term": "120Ω {}"}
    medians = {}
    for key, need in plan():
        q = 3 if key == "C1" and need["term"] == "ON" else tests[key].q
        if q != last_q:
            last_q = q
            lines.append(("설정", f"[질문 {q}] {QUESTIONS[q]}"))
            md += ["", f"## {q}. {QUESTIONS[q]}", "", "| 시험 | 조건 | 상태 | 답 | 기록 |", "|---|---|---|---|---|"]
        same = [r for r in runs if r["key"] == key and all(r[k] == v for k, v in need.items())]
        done = [r for r in same if r["done"]]
        where = ", ".join(label[k].format(v) for k, v in need.items())
        name = f"{key} {where}".strip()
        if done:
            run = done[-1]
            answers = run["answers"] or run["results"][-3:]      # 예전 프로그램의 기록에는 답이 없다
            lines.append(("답", f"  [완료]   {name}"))
            lines += [("표시", f"             {a}") for a in answers]
            m = re.search(r"중앙값 ([\d.]+)", " ".join(answers))
            if key == "C1" and m:
                medians[need["baud"], need["term"]] = float(m[1])
            status, text, link = "완료", "<br>".join(answers), f"[{run['folder']}]({run['folder']}/summary.md)"
        else:
            left += 1
            status = "다시 필요" if same else "안 함"
            lines.append(("오류", f"  [{status}] {name}  {tests[key].name}"))
            text, link = "", ""
        md.append(f"| {key} | {where} | {status} | {text.replace('|', '/')} | {link} |")
    for baud in BAUDS:
        if (baud, "OFF") in medians and (baud, "ON") in medians:
            off, on = medians[baud, "OFF"], medians[baud, "ON"]
            text = f"종단저항 비교 {baud}bps: 응답시간 중앙값 OFF {off:.1f}ms, ON {on:.1f}ms (차이 {on - off:+.1f}ms)"
            lines.append(("답", text))
            md += ["", text]
    note = "이 결과는 보드 응답과 LED 기준이다. 실제 접점은 테스터(정지 상태), 오실로스코프(개폐 시간), 전류 센서(부하 전류)가 필요하다."
    lines += [("설정", note), ("답" if not left else "오류", f"남은 시험 {left}개")]
    md += ["", note, "", f"남은 시험: {left}개", ""]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "report.md").write_text("\n".join(md), encoding="utf-8")
    return lines, left


def child_main(port, baud, unit):
    """A4-1에서 강제 종료될 프로그램. 켜고, 1초마다 읽기만 한다."""
    with serial.Serial(port, int(baud), timeout=TIMEOUT) as ser:
        cmd = write_all_cmd(int(unit), PATTERN)
        while True:
            start, took, rx, _ = exchange(ser, cmd, time.time)
            print(json.dumps({"wall": start, "took": took, "tx": cmd.hex(), "rx": rx.hex()}), flush=True)
            cmd = read_cmd(int(unit))
            time.sleep(1)


# ====================== 5. 화면 ======================
def gui():
    import tkinter as tk
    from tkinter import messagebox, ttk

    BG, FG, DIM, GREEN = "#101418", "#F2F2F2", "#9AA4AE", "#2ECC71"
    root = tk.Tk()
    root.title("NNK 릴레이 보드 시험")
    root.configure(bg=BG)
    root.geometry("1250x700")
    font = "Malgun Gothic"
    run = {"r": None, "shown": 0, "asked": None}

    # ---- 설정 줄 ----
    top = tk.Frame(root)
    top.pack(fill="x")
    ports = [p.device for p in list_ports.comports()]
    var = {"port": tk.StringVar(value="COM9" if "COM9" in ports or not ports else ports[-1]),
           "baud": tk.StringVar(value="9600"), "unit": tk.StringVar(value="1"),
           "err": tk.StringVar(value="ON"), "term": tk.StringVar(value="OFF"),
           "test": tk.StringVar()}
    inputs = []
    for name, key, values, width in (("포트", "port", ports, 8), ("속도", "baud", BAUDS, 7),
                                     ("국번", "unit", list(range(1, 33)), 3), ("ERR", "err", ("ON", "OFF"), 4),
                                     ("120Ω", "term", ("OFF", "ON"), 4)):
        tk.Label(top, text=name).pack(side="left", padx=(8, 2), pady=5)
        box = ttk.Combobox(top, textvariable=var[key], values=values, width=width,
                           state="normal" if key == "port" else "readonly")
        box.pack(side="left")
        inputs.append(box)
    second = tk.Frame(root)
    second.pack(fill="x")
    tk.Label(second, text="시험").pack(side="left", padx=(8, 2))
    menu = ttk.Combobox(second, textvariable=var["test"], width=50, state="readonly",
                        values=[f"{t.key}  {t.name}  [{t.minutes}]" for t in TESTS])
    menu.current(0)
    menu.pack(side="left")
    inputs.append(menu)

    def button(parent, text, command, **more):
        return tk.Button(parent, text=text, command=command, takefocus=0, **{"padx": 2, "pady": 1, **more})

    b_start = button(second, "시험 시작", lambda: start(TESTS[menu.current()]))
    b_manual = button(second, "수동 모드 시작", lambda: start(MANUAL))
    b_stop = button(second, "중지", lambda: run["r"] and run["r"].stop.set(), state="disabled")
    b_report = button(second, "전체 결과 보기", lambda: show_report())
    for b in (b_start, b_manual, b_stop, b_report):
        b.pack(side="left", padx=3, pady=2)

    third = tk.Frame(root)
    third.pack(fill="x")
    tk.Label(third, text="데모").pack(side="left", padx=(8, 2))
    demos = ttk.Combobox(third, width=50, state="readonly",
                         values=[f"{i}/{len(DEMOS)}  {d.name}  [{d.minutes}]" for i, d in enumerate(DEMOS, 1)])
    demos.current(0)
    demos.pack(side="left")
    inputs.append(demos)
    b_demo = button(third, "데모 시작", lambda: start_demo())
    b_demo.pack(side="left", padx=3, pady=2)
    tk.Label(third, text="기초부터 순서대로. 끝나면 다음 데모가 저절로 골라집니다.", fg="#555555",
             font=(font, 9)).pack(side="left", padx=6)

    body = tk.Frame(root, bg=BG)
    body.pack(fill="both", expand=True)
    left = tk.Frame(body)
    left.pack(side="left", fill="y")
    right = tk.Frame(body, bg=BG)
    right.pack(side="left", fill="both", expand=True)

    # ---- 왼쪽 1: 보드 스위치 그림 ----
    f_switch = tk.LabelFrame(left, text="보드 스위치: 보드를 이 그림과 똑같이 맞추세요")
    f_switch.pack(fill="x", padx=6, pady=(4, 2))
    pic = tk.Canvas(f_switch, width=390, height=104, highlightthickness=0)
    pic.pack(fill="x")
    tk.Label(f_switch, text="위에서 고른 값의 그림입니다. PC는 실제 스위치를 읽지 못합니다.\n"
             "스위치는 전원을 끄고 바꾼 뒤 다시 켜세요.", fg="#555555", justify="left",
             font=(font, 8)).pack(anchor="w", padx=6)

    def config():
        return {"port": var["port"].get().strip(), "baud": int(var["baud"].get()),
                "unit": int(var["unit"].get()), "err": var["err"].get(), "term": var["term"].get()}

    def switch_text():
        c = config()
        return (f"로터리 {c['unit'] % 16:X}\nADD(DIP 3번) {'ON' if c['unit'] > 16 else 'OFF'}\n"
                f"ERR(DIP 2번) {c['err']}\n120(DIP 1번) {c['term']}\nBR {BR[c['baud']]}")

    def draw(*_):
        c = config()
        pic.delete("all")

        def dip(x, title, items):
            pic.create_text(x + len(items) * 17, 9, text=title, font=(font, 9, "bold"))
            pic.create_rectangle(x, 18, x + len(items) * 34, 82, fill="#C0392B", outline="")
            pic.create_text(x + 14, 25, text="ON↑", fill="white", font=(font, 7))
            for i, (name, on) in enumerate(items):
                a = x + i * 34 + 9
                pic.create_rectangle(a, 33, a + 16, 78, fill="#7B241C", outline="")
                y = 34 if on else 56
                pic.create_rectangle(a + 1, y, a + 15, y + 21, fill="white", outline="")
                pic.create_text(a + 8, 93, text=name, font=(font, 8, "bold" if on else "normal"))

        dip(12, "DIP (SW3)", (("120", c["term"] == "ON"), ("ERR", c["err"] == "ON"), ("ADD", c["unit"] > 16)))
        x, y, n = 190, 52, c["unit"] % 16
        pic.create_text(x, 9, text="로터리 (SW1)", font=(font, 9, "bold"))
        pic.create_oval(x - 34, y - 34, x + 34, y + 34, fill="#2471A3", outline="")
        for i in range(16):
            a = math.radians(i * 22.5 - 90)
            pic.create_text(x + 27 * math.cos(a), y + 27 * math.sin(a), text=f"{i:X}",
                            fill="#FFD54A" if i == n else "white", font=("Consolas", 8, "bold"))
        a = math.radians(n * 22.5 - 90)
        pic.create_line(x, y, x + 18 * math.cos(a), y + 18 * math.sin(a), fill="#FFD54A", width=4, arrow="last")
        pic.create_text(x, 95, text=f"{n:X}  (국번 {c['unit']})", font=(font, 9, "bold"))
        bits = BAUDS.index(c["baud"])
        dip(262, "BR (SW2)", (("1", bits & 1), ("2", bits & 2)))
        pic.create_text(338, 52, text=f"{c['baud']}\nbps", anchor="w", font=(font, 9, "bold"))

    for key in ("baud", "unit", "err", "term"):
        var[key].trace_add("write", draw)
    draw()

    # ---- 왼쪽 2: 릴레이 확인과 조작 ----
    f_relay = tk.LabelFrame(left, text="릴레이: 초록은 보드의 마지막 응답 (실제 LED 아님)")
    f_relay.pack(fill="x", padx=6, pady=2)
    grid = tk.Frame(f_relay)
    grid.pack(padx=4, pady=2)
    lamp, manual_buttons = [], []

    def push(cmd):
        """수동 명령을 통신 쪽에 넘긴다. 실제 송신은 통신 스레드가 순서대로 한다."""
        r = run["r"]
        if r and r.test is MANUAL and r.started and not r.finished:
            r.jobs.put((cmd, after_read.get()))

    def panel_button(parent, text, make, width=5):
        b = button(parent, text, lambda: push(make(config()["unit"])), width=width, state="disabled")
        manual_buttons.append(b)
        return b

    for n in range(8):
        row, col = n % 4, n // 4 * 4
        x = tk.Label(grid, text=str(n + 1), width=3, font=(font, 14, "bold"), bg="#333A41", fg=FG)
        x.grid(row=row, column=col, padx=(6, 3), pady=1)
        lamp.append(x)
        panel_button(grid, "켜기", lambda u, k=n + 1: write_one_cmd(u, k, True), 4).grid(row=row, column=col + 1)
        panel_button(grid, "끄기", lambda u, k=n + 1: write_one_cmd(u, k, False), 4).grid(row=row, column=col + 2)
        tk.Label(grid, width=1).grid(row=row, column=col + 3)
    line = tk.Frame(f_relay)
    line.pack(padx=4, pady=2)
    panel_button(line, "전체 켜기", lambda u: write_all_cmd(u, 0xFF), 8).pack(side="left", padx=2)
    b_off = button(line, "전체 끄기", lambda: all_off(), width=8)
    b_off.pack(side="left", padx=2)
    panel_button(line, "1357 켜기", lambda u: write_all_cmd(u, 0x55), 8).pack(side="left", padx=2)
    panel_button(line, "상태 읽기", lambda u: read_cmd(u), 8).pack(side="left", padx=2)
    line = tk.Frame(f_relay)
    line.pack(anchor="w", padx=4)
    after_read, auto_on, auto_sec = tk.BooleanVar(value=True), tk.BooleanVar(), tk.StringVar(value="1")
    tk.Checkbutton(line, text="쓴 뒤 상태 읽기", variable=after_read, takefocus=0).pack(side="left")
    tk.Checkbutton(line, text="자동 읽기", variable=auto_on, takefocus=0).pack(side="left", padx=(8, 0))
    ttk.Combobox(line, textvariable=auto_sec, values=("0.5", "1", "5", "10", "20", "40"), width=4,
                 state="readonly").pack(side="left")
    tk.Label(line, text="초마다").pack(side="left")
    tk.Label(f_relay, text="30초 꺼짐을 볼 때는 자동 읽기를 끄세요. 읽기도 통신이라 안 꺼질 수 있습니다.",
             fg="#A04000", font=(font, 8)).pack(anchor="w", padx=6)

    # ---- 왼쪽 3: 명령 직접 만들기 ----
    f_make = tk.LabelFrame(left, text="명령 직접 보내기 (수동 모드)")
    f_make.pack(fill="x", padx=6, pady=2)
    KINDS = (("01 릴레이 상태 읽기", 1, "개수", "8"), ("02 입력 상태 읽기", 2, "개수", "8"),
             ("03 레지스터 읽기", 3, "개수", "1"), ("04 입력 레지스터 읽기", 4, "개수", "1"),
             ("05 릴레이 1개 켜기/끄기", 5, "ON/OFF", "ON"), ("0F 릴레이 8개 한꺼번에", 15, "켤 번호", "1357"),
             ("06 레지스터 1개 쓰기", 6, "값(16진)", "0000"), ("10 레지스터 여러 개 쓰기", 16, "값들(16진)", "0000"),
             ("직접 입력 (HEX)", 0, "HEX", "01 01 00 01 00 08"))
    kind = tk.StringVar(value=KINDS[0][0])
    m_unit, m_addr, m_value = tk.StringVar(value="1"), tk.StringVar(value="0001"), tk.StringVar(value="8")
    crc_mode = tk.StringVar(value="맞는 CRC")
    line = tk.Frame(f_make)
    line.pack(anchor="w", padx=4, pady=2)
    k_box = ttk.Combobox(line, textvariable=kind, values=[k[0] for k in KINDS], width=24, state="readonly")
    k_box.pack(side="left")
    ttk.Combobox(line, textvariable=crc_mode, values=("맞는 CRC", "틀린 CRC", "CRC 안 붙임"), width=11,
                 state="readonly").pack(side="left", padx=4)
    line = tk.Frame(f_make)
    line.pack(anchor="w", padx=4)
    fields = {}
    for key, name, v, width in (("unit", "국번", m_unit, 3), ("addr", "주소(16진)", m_addr, 5),
                                ("value", "개수", m_value, 20)):
        label = tk.Label(line, text=name)
        label.pack(side="left")
        e = tk.Entry(line, textvariable=v, width=width, font=("Consolas", 10))
        e.pack(side="left", padx=(0, 4))
        fields[key] = (label, e)
    preview = tk.Label(f_make, justify="left", anchor="w", height=3, wraplength=375, font=("Consolas", 9))
    preview.pack(fill="x", padx=6)

    def build():
        """입력 칸으로 명령을 만든다. 잘못 적으면 ValueError."""
        code = next(k[1] for k in KINDS if k[0] == kind.get())
        return build_cmd(code, m_unit.get(), m_addr.get(), m_value.get(), crc_mode.get())

    def show_preview(*_):
        try:
            cmd = build()
            preview.config(text=f"{to_hex(cmd)}\n;; {explain_tx(cmd)}", fg="#1B4F72")
        except ValueError as e:
            preview.config(text=f"보낼 수 없음: {e}", fg="#B03A2E")

    def change_kind(*_):
        k = next(k for k in KINDS if k[0] == kind.get())
        fields["value"][0].config(text=k[2])
        m_value.set(k[3])
        for key in ("unit", "addr"):
            fields[key][1].config(state="normal" if k[1] else "disabled")
        show_preview()

    kind.trace_add("write", change_kind)
    for v in (m_unit, m_addr, m_value, crc_mode):
        v.trace_add("write", show_preview)
    var["unit"].trace_add("write", lambda *_: m_unit.set(var["unit"].get()))
    show_preview()

    def send_made(_=None):
        r = run["r"]
        if not (r and r.test is MANUAL and r.started):
            return
        try:
            cmd = build()
        except ValueError as e:
            messagebox.showwarning("명령 확인", str(e))
            return
        if len(cmd) > 1 and cmd[1] in (6, 16) and not messagebox.askokcancel(
                "레지스터 쓰기", f"{to_hex(cmd)}\n\n매뉴얼에서 확인한 주소와 값인가요?\n"
                "모르는 주소에 쓰면 보드 설정이 바뀔 수 있습니다."):
            return
        push(cmd)

    line = tk.Frame(f_make)
    line.pack(anchor="w", padx=4, pady=(0, 3))
    b_send = button(line, "보내기", send_made, width=8, state="disabled")
    b_send.pack(side="left")
    manual_buttons.append(b_send)
    tk.Label(line, text="  메모").pack(side="left")
    memo = tk.Entry(line, width=22)
    memo.pack(side="left", padx=2)

    def save_memo(_=None):
        r = run["r"]
        if r and r.started and memo.get().strip():
            r.event("메모: " + memo.get().strip())
            memo.delete(0, "end")
            root.focus_set()

    b_memo = button(line, "기록", save_memo, state="disabled")
    b_memo.pack(side="left")
    memo.bind("<Return>", save_memo)

    # ---- 오른쪽 위: 시계 ----
    title = tk.Label(right, bg=BG, fg=DIM, font=(font, 11))
    title.pack(fill="x", pady=(4, 0))
    clocks = tk.Frame(right, bg=BG)
    clocks.pack(fill="x")

    def clock_box(name, color):
        f = tk.Frame(clocks, bg=BG)
        f.pack(side="left", expand=True, fill="x")
        tk.Label(f, text=name, bg=BG, fg=DIM, font=(font, 12)).pack()
        label = tk.Label(f, text="--", bg=BG, fg=color, font=("Consolas", 54, "bold"), width=8)
        label.pack()
        return label

    c_total = clock_box("T+ 시작 후 (초)", FG)
    c_since = clock_box("마지막 송신 후 (초)", "#FFD54A")
    flash = tk.Label(right, text="", bg=BG, fg="#000000", font=(font, 12, "bold"))
    flash.pack(fill="x")
    step = tk.Label(right, bg=BG, fg="#6FD3FF", font=(font, 18, "bold"), wraplength=820)
    step.pack(fill="x", pady=2)

    # ---- 오른쪽: 안내와 입력 ----
    ask_box = tk.Frame(right, bg="#FFF3C4")
    ask_text = tk.Label(ask_box, bg="#FFF3C4", fg="#000000", font=(font, 14, "bold"))
    ask_text.pack(side="left", padx=12, pady=6)
    entry = tk.Entry(ask_box, font=(font, 14), width=12)
    b_next = button(ask_box, "다음 (Enter)", lambda: next_step(), font=(font, 13))
    b_next.pack(side="right", padx=12)

    # ---- 오른쪽 아래: 송수신 기록 ----
    f_log = tk.Frame(right, bg=BG)
    f_log.pack(side="bottom", fill="both", expand=True)
    head = tk.Frame(f_log, bg=BG)
    head.pack(fill="x")
    tk.Label(head, text="송수신 기록   → 보냄   ← 받음   ;; 설명", bg=BG, fg=DIM, font=(font, 10, "bold")).pack(
        side="left", padx=6)
    button(head, "화면 지우기", lambda: clear_log()).pack(side="right", padx=4)
    follow = tk.BooleanVar(value=True)
    tk.Checkbutton(head, text="최신 줄 따라가기", variable=follow, takefocus=0).pack(side="right", padx=4)
    bar = tk.Scrollbar(f_log)
    bar.pack(side="right", fill="y")
    log = tk.Text(f_log, height=8, bg="#0A0D10", fg="#C8D0D8", font=("Consolas", 10), wrap="char",
                  state="disabled", yscrollcommand=bar.set)
    log.pack(side="left", fill="both", expand=True)
    bar.config(command=log.yview)
    log.bind("<Configure>", lambda e: follow.get() and run["r"] and log.see("end"))   # 안내가 떠도 마지막 줄이 보이게
    for tag, color in (("보냄", "#7CFC7C"), ("받음", "#FFFFFF"), ("오류", "#FF7B72"), ("표시", "#6FD3FF"),
                       ("설정", "#C9A7FF"), ("답", "#7CFC7C"),
                       ("설명", "#FFD54A")):
        log.tag_config(tag, foreground=color, lmargin2=90)      # 긴 줄은 들여서 다음 줄로

    def write_log(kind_, text):
        log.config(state="normal")
        signal, mark_, note = text.partition(";;")
        log.insert("end", signal, kind_)
        log.insert("end", mark_ + note + "\n", "오류" if kind_ == "오류" else "설명")
        if int(log.index("end").split(".")[0]) > 3000:
            log.delete("1.0", "500.0")              # 화면만 줄인다. 파일에는 모두 남는다
        log.config(state="disabled")
        if follow.get():
            log.see("end")

    def clear_log():
        log.config(state="normal")
        log.delete("1.0", "end")
        log.config(state="disabled")

    def show_test(*_):
        """시험을 고르면 무엇을 어떻게 하는지 로그 창에 보여 준다."""
        if run["r"]:
            return
        explain(TESTS[menu.current()], "고른 시험")

    def show_demo(*_):
        """데모를 고르면 맞춰야 할 설정을 화면에 넣고 설명한다."""
        demo = DEMOS[demos.current()]
        before = config()
        for key, value in demo.setup.items():
            var[key].set(str(value))
        explain(demo, "고른 데모")
        labels = {"baud": "속도(BR)", "unit": "국번(로터리, ADD)", "err": "ERR", "term": "120Ω"}
        changed = [labels[k] for k, v in demo.setup.items() if before[k] != v]
        if changed:
            write_log("오류", f"※ 바뀐 설정: {', '.join(changed)}. 보드 전원을 끄고 왼쪽 그림처럼 맞춘 뒤 켜세요.")

    def start_demo():
        demo = DEMOS[demos.current()]
        if any(config()[k] != v for k, v in demo.setup.items()):
            show_demo()
        start(demo)

    def explain(test, title_):
        write_log("설정", "-" * 78)
        write_log("설정", f"[{title_}] {test.key}  {test.name}  (약 {test.minutes})"
                  + (f"  ※ ERR {test.err}에서만" if test.err else ""))
        for text in describe(test) + setting_lines(config()):
            write_log("설정", text)

    def show_settings(*_):
        if not run["r"]:
            for text in setting_lines(config()):
                write_log("설정", "바뀜 → " + text)

    def show_report():
        lines, _ = report()
        clear_log()
        write_log("표시", f"저장: {RESULTS / 'report.md'}")
        for kind_, text in lines[-1:] + lines:
            write_log(kind_, text)
        log.see("1.0")

    menu.bind("<<ComboboxSelected>>", show_test)
    demos.bind("<<ComboboxSelected>>", show_demo)
    for w in inputs[:5]:
        w.bind("<<ComboboxSelected>>", show_settings)

    # ---- 시작과 끝 ----
    def start(test):
        cfg = config()
        if test.err and test.err != cfg["err"]:
            messagebox.showwarning("ERR 스위치", f"{test.key}는 ERR {test.err}에서 하는 시험입니다.\n"
                                   "보드 전원을 끄고 스위치를 바꾼 뒤, 위의 ERR도 바꾸세요.")
            return
        if not messagebox.askokcancel("시작 전 확인", switch_text() +
                                      "\n\n보드 스위치가 위와 같고, 출력 단자가 비어 있나요?\n"
                                      "스위치를 바꿨다면 전원을 껐다 켰나요?"):
            return
        r = run["r"] = Run(test, cfg)
        run["shown"], run["asked"] = 0, None
        clear_log()                                 # 이전 기록은 파일에 있다
        for w in inputs + [b_start, b_manual, b_off, b_report, b_demo]:
            w.config(state="disabled")
        b_stop.config(state="normal", text="수동 모드 끝내기" if test is MANUAL else "중지")
        b_memo.config(state="normal")
        if test is MANUAL:
            for b in manual_buttons + [b_off]:
                b.config(state="normal")
        root.focus_set()
        threading.Thread(target=r.work, daemon=True).start()

    def finish(r):
        for w in inputs:
            w.config(state="readonly")
        inputs[0].config(state="normal")
        for b in manual_buttons + [b_stop, b_memo]:
            b.config(state="disabled")
        for b in (b_start, b_manual, b_off, b_report, b_demo):
            b.config(state="normal")
        write_log("표시", f"저장: {r.folder}")
        write_log("표시", "릴레이가 켜져 있을 수 있습니다. 끄려면 [전체 끄기]를 누르세요.")
        r.close_files()
        run["r"] = None
        if r.test in DEMOS and not any(x == "사용자가 중지함" or x.startswith("오류:") for x in r.results):
            i = DEMOS.index(r.test) + 1
            if i < len(DEMOS):
                demos.current(i)
                show_demo()
            else:
                write_log("답", f"데모 {len(DEMOS)}개를 모두 마쳤습니다.")

    def all_off():
        """수동 모드에서는 보통 명령으로, 그 밖에는 '시험 후 정리'로 따로 기록한다."""
        if run["r"]:
            push(write_all_cmd(config()["unit"], 0))
            return
        c = config()
        now = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
        cmd = write_all_cmd(c["unit"], 0)
        try:
            with open_port(c) as ser:
                _, _, rx, _ = exchange(ser, cmd)
                _, _, rx2, _ = exchange(ser, read_cmd(c["unit"]))
            judge = check_answer(cmd, rx)
            lines = [("보냄", f"정리  → {to_hex(cmd)}  ;; {explain_tx(cmd)}"),
                     ("받음" if judge == "정상" else "오류", f"정리  ← {to_hex(rx) or '(없음)'}  ;; {explain_rx(cmd, rx, judge)}")]
            if check_answer(read_cmd(c["unit"]), rx2) == "정상":
                for n in range(8):
                    lamp[n].config(bg=GREEN if rx2[3] >> n & 1 else "#333A41")
        except (OSError, serial.SerialException) as e:
            lines = [("오류", f"시험 후 정리 실패: {e}")]
        RESULTS.mkdir(exist_ok=True)
        with open(RESULTS / "cleanup.txt", "a", encoding="utf-8") as f:
            for tag, text in lines:
                f.write(f"{now} {text}\n")
                write_log(tag, text)

    def next_step(_=None):
        r = run["r"]
        if r and r.question and not r.go.is_set():
            r.answer = entry.get().strip()
            r.go.set()
            root.focus_set()

    def mark(e):
        r = run["r"]
        if r and r.started and not r.finished and not isinstance(e.widget, (tk.Entry, ttk.Combobox)):
            r.mark()
            flash.config(text="표시 기록됨", bg="#6FD3FF")

    def leave_entry(e):
        """입력 칸 밖을 누르거나 목록을 고르면 스페이스바가 다시 '표시'로 쓰인다."""
        if not isinstance(e.widget, (tk.Entry, ttk.Combobox, str)):
            root.focus_set()

    root.bind("<Return>", next_step)
    root.bind("<space>", mark)
    root.bind_all("<Button-1>", leave_entry, add="+")
    root.bind_all("<<ComboboxSelected>>", lambda e: root.after_idle(root.focus_set), add="+")

    def refresh():
        r = run["r"]
        now = datetime.now()
        if r:
            c = r.cfg
            title.config(text=f"{now:%Y-%m-%d %H:%M:%S}.{now.microsecond // 100000}   {r.test.key} {r.test.name}   "
                              f"{c['baud']}bps 국번{c['unit']} ERR {c['err']} 120 {c['term']}")
            r.auto = float(auto_sec.get()) if auto_on.get() else 0
            if r.started:
                t = r.t()
                last = r.last_tx
                c_total.config(text=f"{t:.2f}")
                c_since.config(text="--" if last is None else f"{max(0, t - last):.2f}")
                if last is not None and t - last < 0.15:
                    flash.config(text="송신", bg="#7CFC7C")
                elif flash["text"] == "송신":
                    flash.config(text="", bg=BG)
            else:
                c_total.config(text="--")
                c_since.config(text="--")
                flash.config(text="", bg=BG)
            step.config(text=r.step + (f"  (목표 {r.target}초)" if r.target else ""))
            for n in range(8):
                on = r.state is not None and r.state >> n & 1
                lamp[n].config(bg=GREEN if on else "#333A41")
            while run["shown"] < len(r.lines):
                write_log(*r.lines[run["shown"]])
                run["shown"] += 1
            q = r.question
            if q != run["asked"]:
                run["asked"] = q
                if q:
                    ask_text.config(text=q[0])
                    entry.delete(0, "end")
                    entry.pack_forget()
                    if q[1]:
                        entry.pack(side="left", padx=8)
                    ask_box.pack(fill="x", after=step)
                    entry.focus_set() if q[1] else root.focus_set()
                else:
                    ask_box.pack_forget()
            if r.finished and run["shown"] >= len(r.lines):
                finish(r)
        else:
            title.config(text=f"{now:%Y-%m-%d %H:%M:%S}")
        root.after(200 if r and r.fast else 30, refresh)

    write_log("설정", f"NNK 릴레이 보드 시험 {VERSION}   찾은 포트: {', '.join(ports) or '없음 (변환기 USB 확인)'}")
    write_log("설정", "처음이면 [데모 시작]을 누르세요. 기초부터 하나씩 진행합니다. 고른 데모와 시험의 설명은 여기에 나옵니다.")
    show_demo()
    refresh()
    return root


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--child":
        child_main(*sys.argv[2:])
    else:
        try:                                        # Windows 대기 시간을 1ms 단위로
            import ctypes
            ctypes.windll.winmm.timeBeginPeriod(1)
        except (ImportError, AttributeError, OSError):
            pass
        gui().mainloop()
