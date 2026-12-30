# 1. 스위치 확인 회로

[← 요약으로](../README.md) | [다음: 전체 시스템 →](02-full-system.md)

센서와 노트북 없이 SW1 버튼으로 릴레이만 켜 보는 회로다. 전체 시스템의 일부를 그대로 쓴다.

![스위치 확인 회로도](../images/01_switch_circuit.png)

## 정상 동작

| 조작 | 릴레이(K1) | LED |
|---|---|---|
| 전원만 켬 | 꺼짐 | LED2 적색 |
| SW1 누름 | "딸깍" 하고 켜짐 | LED1 녹색 |
| SW1 뗌 | 꺼짐 | LED2 적색 |

## 배선

전원 어댑터를 뽑고 번호 순서대로 연결한다. "→"는 사이의 부품을 차례로 거친다는 뜻이다.

### 전원 (어댑터를 뽑고 시작)

| 번호 | 여기서 | 여기로 | 선, 방향 |
| --- | --- | --- | --- |
| 1 | J1 플러그 | J2 잭 | 꽂기 |
| 2 | J2 (+) | FH1 → TB1-1 | W3 적색. FH1 안에 F1 |
| 3 | J2 (−) | TB1-2 | W3 흑색 |
| 4 | TB1-1 | D1 띠 없는 쪽 | W2 |
| 5 | D1 띠 있는 쪽 | +24VP 줄 (BB1) | W2 |
| 6 | TB1-2 | 0V 줄 (BB1) | W2 |

### 버튼과 릴레이

| 번호 | 여기서 | 여기로 | 선, 방향 |
| --- | --- | --- | --- |
| 7 | +24VP | R1 → U1의 1번 | W2 |
| 8 | U1의 2번 | SW1 → 0V | W2. SW1은 대각선 두 다리 사용 |
| 9 | U1의 4번 | +24VP | W2 |
| 10 | U1의 3번 | R2 → Q1 베이스 | W2 |
| 11 | R3 | Q1 베이스와 0V 사이 | W2 |
| 12 | Q1 이미터 | 0V | W2 |
| 13 | Q1 컬렉터 | TB4-2 → X1의 13번 | W3 |
| 14 | +24VP | TB4-1 → X1의 14번 | W3 |
| 15 | D3 | TB4-1과 TB4-2 사이 | 띠는 TB4-1 (+) |
| 16 | X1의 14번 | X1의 9번 | W3, 소켓에서 바로 연결 |
| 17 | X1의 5번 | TB5-1 → R4 → LED1 긴 다리 | 짧은 다리는 0V |
| 18 | X1의 1번 | TB5-2 → R5 → LED2 긴 다리 | 짧은 다리는 0V |

## 켜는 순서

1. J1을 뽑은 채 +24VP와 0V 사이 저항을 잰다. 0 Ω에 가까우면 배선을 다시 본다.
2. DC 전압 모드로 J2의 +와 −를 재서 +24 V가 나오는지 확인한다. 도통 시험으로는 극성을 알 수 없다.
3. J1을 꽂는다. LED2(적색)만 켜져야 한다.
4. SW1을 누른다. 소리가 나고 LED1(녹색)로 바뀌면 정상이다.
5. SW1을 떼면 LED2(적색)로 돌아온다. 여러 번 반복한다.

## 안 될 때

| 증상 | 볼 곳 |
|---|---|
| LED가 하나도 안 켜짐 | J1, F1 끊어짐, D1 띠 방향, X1의 14번과 9번 연결, LED2 긴 다리 방향 |
| 적색은 켜지는데 눌러도 소리가 없음 | SW1 다리(대각선 두 개 사용), U1 방향, Q1 다리 순서, X1의 13번 |
| 소리는 나는데 녹색이 안 켜짐 | X1의 5번, R4, LED1 긴 다리 방향 |
| 누르지 않아도 녹색 | SW1의 안에서 이어진 두 다리에 연결했는지, U1과 Q1 배선 |
| 누르면 F1이 끊어짐 | D3가 거꾸로인지. 띠가 TB4-1(+) 쪽이어야 한다 |

## 시뮬레이션 결과

Falstad 회로 엔진(CircuitJS)으로 계산한 값이다. 실물 측정값이 아니다.

| 항목 | 버튼 뗌 | 버튼 누름 | 전원 반대 연결, 버튼 누름 |
|---|---|---|---|
| 전원 전류 | 4.7 mA | 47.6 mA | 거의 0 mA |
| SW1 전류 | 0 mA | 4.9 mA | 0 mA |
| LED1 녹색 전류 | 0 mA | 4.7 mA | 0 mA |
| LED2 적색 전류 | 4.7 mA | 0 mA | 0 mA |

| 버튼 뗌 | 버튼 누름 |
|---|---|
| ![버튼 뗌](../images/sim_switch_off.png) | ![버튼 누름](../images/sim_switch_on.png) |

직접 열기: [Falstad](https://www.falstad.com/circuit/circuitjs.html?ctz=CQAgjCAMB0l5AmEBmSICsb0cgKGQCzgBy6AHGAJxRSzzJgDstk6EY0yjyIBaehEn0jM0jWAkYA2RgFMAtNRiRC7aGUgaeYeFFwA3XmQxgkBY1ST9eaBEWsx0uAE5HwlM8cpSaj3HyJzEG9wAiIQ-k5aRmw0ADMAQwAbAGdZXAATUPCfOzQQpDBSCkpcAHcQPODcsi8fPAqEWuqUKTq9CuQ2lrD2ht4gkPQmlv7h9qk+UfKQSfyfbh8ImcWWsknpivWckDIQ5a39pbDNtzYkJuNzjsrm666r0xuHkzMg6-7e14wRj5nx77oaTfMbA65zEEzCHXVZ-Cqwp7bSFbDbXHToHxw8CsTFPMBgYaQgDmZye7xOeFcEJCEIQmhoBEYcH8IlmUzpxiZRA5N1pUwhyC6ehSbLQgp80KeaAgABdnABXdLwoU81bLVyrKqrcU0HTwFwgbVChFWbH65U+HUUS1CvAy3ZgG0+JE66W+SpwEAZWSJeVJGUzF2EpFYl103YbBB2G5IqPhE5xvRZWPRpEFIRwRiBo67Ar0-p7XL0ygJ-MzEs7CvgYF4JheE5MHw6aON3UoaCm5TYMCyJQSahSKQIGbNoiWbEY9xWEc4qcT3JTfqj8BSaUEwqrm74wmOteEqqU+eVKbop0Mpm1odHnWn75Ib2+-3yJKyLJuyJwJyubcXE-rlC2rwF64I6hT-je-7XPePoJH6MrPq+4DusorC4AAHm4J70lM3JoIAJUOACDjgAac4AM50ADopIAqmuAB7jgAaq4AKU0UYAMWuADodABcFEAMoAOpgIAIuMUYAIE2AC6dgAHNRRgAR44APOOAByDgApY+hbIoJg4DRsgKljkQABSYAUXYABqilXmAGiqYUpmaSAgAgE4AC2OAASDFGAAATgC2q4pwLAmAxo+JZABiukpJgkAALYAIKKbuhq5OGwKWQAIv5RTkFQRnoIE7lgGl3mhCAPFgClgQloaGW8IVlmACE9gA9S0ZkBNipg61WglkAEp5RhUjkJUjBEIwJmdYE2UAKr+QACgAwhQWYYUyFyUGIV4ILNvDZU1w5TYgAxzW8jXLcgim1GKKklgd23FQAiiNxBRlGYUYRoDURvdcW7RhlAqQgk46DolSTpZADS-kALIAJoEAAWhRsWjXY4WIDN0qaHDS3FU1BDhfixgLWujAY4tzVOBhOiMGYKn4sgxMnUQgCejYAkwMUQAFIAOPOAAuTACUaPdAQJNRsYnMUyAgCAE7TKR04APXWs7gAD2NhKY1kCUNQi7QBA0q4EAA)
