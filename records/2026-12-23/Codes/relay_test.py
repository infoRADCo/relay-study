# NNK 릴레이 보드 시험: HTerm에서 확인한 명령을 그대로 순서대로 보낸다.
# 준비: pip install pyserial    실행: python relay_test.py
import time
import serial

PORT = "COM9"      # 장치 관리자에서 확인한 번호
BAUD = 9600

# (동작, 보낼 명령, 예상 응답)
STEPS = [
    ("상태 읽기", "01 01 00 01 00 08 6C 0C", "01 01 01 00 51 88"),
    ("1번 켜기",  "01 05 00 01 FF 00 DD FA", "01 05 00 01 FF 00 DD FA"),
    ("2번 켜기",  "01 05 00 02 FF 00 2D FA", "01 05 00 02 FF 00 2D FA"),
    ("상태 읽기", "01 01 00 01 00 08 6C 0C", "01 01 01 03 11 89"),
    ("1번 끄기",  "01 05 00 01 00 00 9C 0A", "01 05 00 01 00 00 9C 0A"),
    ("2번 끄기",  "01 05 00 02 00 00 6C 0A", "01 05 00 02 00 00 6C 0A"),
    ("상태 읽기", "01 01 00 01 00 08 6C 0C", "01 01 01 00 51 88"),
]


def send(ser, command, length):
    """명령을 보내고 받은 응답을 HEX 글자로 돌려준다."""
    ser.reset_input_buffer()
    ser.write(bytes.fromhex(command))
    return ser.read(length).hex(" ").upper()   # 1초 안에 안 오면 받은 만큼만


def main():
    with serial.Serial(PORT, BAUD, timeout=1) as ser, \
         open("result.txt", "w", encoding="utf-8") as log:

        def write(text):
            print(text)
            log.write(text + "\n")

        write(time.strftime("시험 시각 %Y-%m-%d %H:%M:%S") + f"  {PORT} {BAUD}")
        all_ok = True
        try:
            for name, command, expected in STEPS:
                answer = send(ser, command, len(bytes.fromhex(expected)))
                ok = answer == expected
                write(f"{name} | 보냄 {command} | 받음 {answer or '없음'} | {'정상' if ok else '실패'}")
                if not ok:
                    all_ok = False
                    break
                time.sleep(2)              # 눈으로 확인할 시간
        finally:
            for _, command, _ in STEPS[4:6]:   # 중간에 멈춰도 1, 2번을 끈다
                send(ser, command, 8)
        write("결과: 전체 정상" if all_ok else "결과: 실패")


main()
