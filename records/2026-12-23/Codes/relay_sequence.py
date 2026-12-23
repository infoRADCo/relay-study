# NNK 릴레이 보드: 1~8번 차례로 켜기 -> 전체 끄기 -> 전체 켜기 -> 전체 끄기
# 준비: py -m pip install pyserial
import time
import serial

PORT = "COM9"       # 장치 관리자에서 확인한 번호
BAUD = 9600
STEP_TIME = 0.5     # 한 개씩 켜는 간격(초)
HOLD_TIME = 2       # 전체 켜짐, 꺼짐 유지 시간(초)

ALL_ON = "01 0F 00 01 00 08 01 FF 83 15"
ALL_OFF = "01 0F 00 01 00 08 01 00 C3 55"
ALL_REPLY = "01 0F 00 01 00 08 05 CD"      # 전체 명령의 정상 응답

# (동작, 보낼 명령, 정상 응답, 기다릴 시간)  개별 켜기는 보낸 명령이 그대로 돌아온다
ON = [
    "01 05 00 01 FF 00 DD FA",
    "01 05 00 02 FF 00 2D FA",
    "01 05 00 03 FF 00 7C 3A",
    "01 05 00 04 FF 00 CD FB",
    "01 05 00 05 FF 00 9C 3B",
    "01 05 00 06 FF 00 6C 3B",
    "01 05 00 07 FF 00 3D FB",
    "01 05 00 08 FF 00 0D F8",
]
STEPS = [(f"{i}번 켜기", cmd, cmd, STEP_TIME) for i, cmd in enumerate(ON, 1)]
STEPS += [
    ("전체 끄기", ALL_OFF, ALL_REPLY, HOLD_TIME),
    ("전체 켜기", ALL_ON, ALL_REPLY, HOLD_TIME),
    ("전체 끄기", ALL_OFF, ALL_REPLY, 0),
]


def send(ser, command):
    """명령을 보내고 받은 응답(8바이트)을 HEX 글자로 돌려준다."""
    ser.reset_input_buffer()
    ser.write(bytes.fromhex(command))
    return ser.read(8).hex(" ").upper()


def main():
    with serial.Serial(PORT, BAUD, timeout=1) as ser:
        try:
            for name, command, expected, wait in STEPS:
                answer = send(ser, command)
                print(f"{name} | 보냄 {command} | 받음 {answer or '없음'}")
                if answer != expected:
                    print("결과: 실패 (응답이 다릅니다)")
                    return
                time.sleep(wait)
            print("결과: 전체 정상")
        finally:
            send(ser, ALL_OFF)      # 중간에 멈춰도 모두 끈다


try:
    main()
except Exception as e:
    print("오류:", e)
    print("HTerm Disconnect, USB 연결, COM 번호를 확인하세요.")
input("Enter를 누르면 닫힙니다.")
