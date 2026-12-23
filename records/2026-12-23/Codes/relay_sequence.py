# NNK 릴레이 보드: 1~8번 차례로 켜기 -> 전체 끄기 -> 전체 켜기 -> 전체 끄기
# 준비: py -m pip install pyserial    실행: py relay_sequence.py
import sys
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("pyserial이 없습니다. 명령 창에 아래 줄을 붙여 넣고 Enter를 누르세요.\n")
    print(f'"{sys.executable}" -m pip install pyserial')
    input("\nEnter를 누르면 닫힙니다.")
    sys.exit(1)

# ---------- 기본값 (Enter만 누르면 이 값이 들어간다) ----------
PORT = "COM9"
BAUD = 9600
UNIT = 1            # 통신 번호(국번)
ERR = "ON"          # 보드 DIP 2번
TERM = "OFF"        # 보드 DIP 1번 (종단저항 120옴)
STEP_TIME = 0.5     # 한 개씩 켜는 간격(초)
HOLD_TIME = 2       # 전체 켜짐, 꺼짐 유지 시간(초)

BR = {9600: "1번 OFF, 2번 OFF", 38400: "1번 ON, 2번 OFF",
      57600: "1번 OFF, 2번 ON", 115200: "1번 ON, 2번 ON"}


# ---------- 설정 묻기 ----------
def ask(question, default, check):
    """Enter면 기본값, 잘못 적으면 다시 묻는다."""
    while True:
        text = input(f"{question} [기본값 {default}]: ").strip()
        if not text:
            return default
        try:
            return check(text)
        except ValueError as e:
            print("   다시 입력하세요:", e)


def check_port(text):
    text = text.upper()
    if text.isdigit():
        text = "COM" + text
    if not (text.startswith("COM") and text[3:].isdigit()):
        raise ValueError("COM9 또는 9처럼 적습니다")
    return text


def check_baud(text):
    if not text.isdigit() or int(text) not in BR:
        raise ValueError("9600, 38400, 57600, 115200 중 하나")
    return int(text)


def check_unit(text):
    if not text.isdigit() or not 1 <= int(text) <= 32:
        raise ValueError("1~32 사이의 숫자")
    return int(text)


def check_onoff(text):
    if text.upper() not in ("ON", "OFF"):
        raise ValueError("ON 또는 OFF")
    return text.upper()


def check_seconds(text):
    try:
        value = float(text)
    except ValueError:
        raise ValueError("숫자로 적습니다") from None
    if not 0 <= value <= 25:       # ERR이 ON이면 30초 뒤 모두 꺼진다
        raise ValueError("0~25초")
    return value


def ask_settings():
    print("설정을 입력하세요. Enter만 누르면 기본값이 들어갑니다.\n")
    print("연결된 포트:")
    ports = list(list_ports.comports())
    for p in ports:
        print("  ", p.description if p.device in p.description else f"{p.device} {p.description}")
    if not ports:
        print("   없음 (변환기 연결과 드라이버를 확인하세요)")
    print()
    s = {
        "port": ask("1. COM 번호", PORT, check_port),
        "baud": ask("2. 통신 속도 (9600/38400/57600/115200)", BAUD, check_baud),
        "unit": ask("3. 통신 번호, 국번 (1~32)", UNIT, check_unit),
        "err": ask("4. 보드 ERR 스위치 (ON/OFF)", ERR, check_onoff),
        "term": ask("5. 보드 종단저항 120 스위치 (ON/OFF)", TERM, check_onoff),
        "step": ask("6. 한 개씩 켜는 간격 (초)", STEP_TIME, check_seconds),
        "hold": ask("7. 전체 켜짐, 꺼짐 유지 시간 (초)", HOLD_TIME, check_seconds),
    }
    print("\n보드 스위치가 아래와 같아야 합니다. (바꾸면 전원을 껐다 켜기)")
    print(f"   로터리 {s['unit'] % 16:X}, ADD {'ON' if s['unit'] > 16 else 'OFF'}, "
          f"ERR {s['err']}, 120 {s['term']}")
    print(f"   BR {BR[s['baud']]}")
    if input("\n출력 단자가 비어 있으면 Enter, 그만두려면 n: ").strip().lower() == "n":
        return None
    return s


# ---------- 명령 만들고 보내기 ----------
def frame(*data):
    """명령 뒤에 CRC(오류 검사값)를 붙인다."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return bytes(data) + crc.to_bytes(2, "little")


def to_hex(data):
    return data.hex(" ").upper()


def send(ser, command, length):
    """명령을 보내고 받은 응답을 돌려준다. 1초 안에 안 오면 받은 만큼만."""
    ser.reset_input_buffer()
    ser.write(command)
    return ser.read(length)


def make_steps(s):
    """(동작, 보낼 명령, 정상 응답, 기다릴 시간) 목록"""
    unit, step, hold = s["unit"], s["step"], s["hold"]
    all_on = frame(unit, 0x0F, 0, 1, 0, 8, 1, 0xFF)
    all_off = frame(unit, 0x0F, 0, 1, 0, 8, 1, 0x00)
    all_reply = frame(unit, 0x0F, 0, 1, 0, 8)
    steps = []
    for n in range(1, 9):       # 개별 켜기는 보낸 명령이 그대로 돌아온다
        on = frame(unit, 0x05, 0, n, 0xFF, 0)
        steps.append((f"{n}번 켜기", on, on, step))
    steps += [
        ("전체 끄기", all_off, all_reply, hold),
        ("전체 켜기", all_on, all_reply, hold),
        ("전체 끄기", all_off, all_reply, 0),
    ]
    return steps


def main(s):
    steps = make_steps(s)
    all_off = steps[-1][1]
    with serial.Serial(s["port"], s["baud"], timeout=1) as ser:
        print()
        try:
            for name, command, expected, wait in steps:
                answer = send(ser, command, len(expected))
                print(f"{name} | 보냄 {to_hex(command)} | 받음 {to_hex(answer) or '없음'}")
                if answer != expected:
                    print("결과: 실패 (응답이 다릅니다)")
                    return
                time.sleep(wait)
            print("결과: 전체 정상")
        finally:
            send(ser, all_off, 8)       # 중간에 멈춰도 모두 끈다


try:
    settings = ask_settings()
    if settings:
        main(settings)
    else:
        print("그만두었습니다.")
except serial.SerialException as e:
    print("\n통신 오류:", e)
    print("HTerm Disconnect, USB 연결, COM 번호를 확인하세요.")
except KeyboardInterrupt:
    print("\n멈췄습니다.")
except Exception as e:
    print("\n오류:", type(e).__name__, e)
input("\nEnter를 누르면 닫힙니다.")
