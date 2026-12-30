# MY4Z 릴레이 데모 회로 설계

진공 센서의 압력이 설정값 이하로 내려가면 MY4Z 계열 릴레이가 켜지는 데모 회로다. 릴레이 비교 조사는 [2026-12-29](../../2026-12-29/relay-compare/README.md)에 있다.

> **현재 상태**: 설계, 시뮬레이션, BOM 정리까지 했다. 부품 구매와 조립은 하지 않았고, 실물 측정값도 아직 없다.

![전체 시스템 회로도](images/02_full_system.png)

## 요약

- 회로를 두 단계로 나눴다. 먼저 버튼으로 릴레이만 확인하고, 정상이면 배선을 풀지 않고 센서와 노트북을 연결한다.
- 시뮬레이션에서 버튼을 누르면 릴레이가 켜지고, 떼면 꺼졌다. 전원을 거꾸로 연결했을 때는 전류가 거의 흐르지 않았다.
- 12-22 Numato 보드 고장과 같은 역극성 사고를 막으려고 +선에 쇼트키 다이오드(D1)를 직렬로 넣었다.
- 보유 부품을 빼면 1단계에 31,069원, 전체 시스템 필수품에 48,251원이 든다. 배송비를 포함하고, DAVC와 센서, 진공 장비는 뺀 값이다.

## 문서

| 문서 | 내용 |
|---|---|
| [1. 스위치 확인 회로](docs/01-switch-test.md) | 회로도, 배선 18단계, 켜는 순서, 안 될 때 볼 곳 |
| [2. 전체 시스템](docs/02-full-system.md) | 센서, 리더기, 노트북 연결, 배선 31단계, RS232 명령 |
| [3. 위험과 보호 부품](docs/03-risk.md) | 보호 부품이 없는 회로와의 비교, 남은 위험 |
| [4. 부품과 가격](docs/04-bom.md) | 품명 번호, 보유 수량, 구매처, 배송비 |

## 동작

| 켜는 방법 | 신호 흐름 |
|---|---|
| 압력이 설정값 이하 | 센서(B1) → DAVC(A1) → U1 → Q1 → 릴레이(K1) |
| 시험 버튼 | SW1 → U1 → Q1 → K1 |
| 노트북에서 직접 | PC1 → USB 모듈(A3) → U1 → Q1 → K1 |

세 가지 중 하나라도 켜지면 릴레이가 켜진다. 릴레이가 켜지면 LED1(녹색), 꺼지면 LED2(적색)가 켜진다.

노트북으로 압력을 읽고 설정값을 바꾸려면 RS232가 필요하다. 압력으로 릴레이를 켜는 동작에는 필요 없다.

## 시뮬레이션

| 회로 | 바로 열기 | 파일 |
|---|---|---|
| 스위치 확인 | [Falstad](https://www.falstad.com/circuit/circuitjs.html?ctz=CQAgjCAMB0l5AmEBmSICsb0cgKGQCzgBy6AHGAJxRSzzJgDstk6EY0yjyIBaehEn0jM0jWAkYA2RgFMAtNRiRC7aGUgaeYeFFwA3XmQxgkBY1ST9eaBEWsx0uAE5HwlM8cpSaj3HyJzEG9wAiIQ-k5aRmw0ADMAQwAbAGdZXAATUPCfOzQQpDBSCkpcAHcQPODcsi8fPAqEWuqUKTq9CuQ2lrD2ht4gkPQmlv7h9qk+UfKQSfyfbh8ImcWWsknpivWckDIQ5a39pbDNtzYkJuNzjsrm666r0xuHkzMg6-7e14wRj5nx77oaTfMbA65zEEzCHXVZ-Cqwp7bSFbDbXHToHxw8CsTFPMBgYaQgDmZye7xOeFcEJCEIQmhoBEYcH8IlmUzpxiZRA5N1pUwhyC6ehSbLQgp80KeaAgABdnABXdLwoU81bLVyrKqrcU0HTwFwgbVChFWbH65U+HUUS1CvAy3ZgG0+JE66W+SpwEAZWSJeVJGUzF2EpFYl103YbBB2G5IqPhE5xvRZWPRpEFIRwRiBo67Ar0-p7XL0ygJ-MzEs7CvgYF4JheE5MHw6aON3UoaCm5TYMCyJQSahSKQIGbNoiWbEY9xWEc4qcT3JTfqj8BSaUEwqrm74wmOteEqqU+eVKbop0Mpm1odHnWn75Ib2+-3yJKyLJuyJwJyubcXE-rlC2rwF64I6hT-je-7XPePoJH6MrPq+4DusorC4AAHm4J70lM3JoIAJUOACDjgAac4AM50ADopIAqmuAB7jgAaq4AKU0UYAMWuADodABcFEAMoAOpgIAIuMUYAIE2AC6dgAHNRRgAR44APOOAByDgApY+hbIoJg4DRsgKljkQABSYAUXYABqilXmAGiqYUpmaSAgAgE4AC2OAASDFGAAATgC2q4pwLAmAxo+JZABiukpJgkAALYAIKKbuhq5OGwKWQAIv5RTkFQRnoIE7lgGl3mhCAPFgClgQloaGW8IVlmACE9gA9S0ZkBNipg61WglkAEp5RhUjkJUjBEIwJmdYE2UAKr+QACgAwhQWYYUyFyUGIV4ILNvDZU1w5TYgAxzW8jXLcgim1GKKklgd23FQAiiNxBRlGYUYRoDURvdcW7RhlAqQgk46DolSTpZADS-kALIAJoEAAWhRsWjXY4WIDN0qaHDS3FU1BDhfixgLWujAY4tzVOBhOiMGYKn4sgxMnUQgCejYAkwMUQAFIAOPOAAuTACUaPdAQJNRsYnMUyAgCAE7TKR04APXWs7gAD2NhKY1kCUNQi7QBA0q4EAA) | [1_switch_falstad.txt](sim/1_switch_falstad.txt) |
| 보호 회로 | [Falstad](https://www.falstad.com/circuit/circuitjs.html?ctz=CQAgjCAMB0l5AmEBmSICsb0cgKGQCzgBy6AHGAJxRSzzJgDstk6EY0yjyIBaehEn0jM0jWAkYA2RgFMAtNRiRC7aGUgaeYeFHxEAClIDSAUVQBBGmAVLojbB2yo9AN15kMYJAU9Uk-LxoCESBMOi4AE4e4JQ+npRSNOG4fES+IIngBERZ-Jy0DjQAZgCGADYAzrK4ACbZuUkhaFlIYKQUlLgA7iDNmU1kCUl4vQhDAyhSw3q9yNOTOTOjvBlZ6OOTKxszUnxbPSB7LUncSXmHZ5Nkewe9N40gZFkX9y-nOXcxbEjjnj+zPoTAHzf7eQGgrw+DIAlZLKEYTaww47BHoaQI7YYgHHTGHXEAq7I3pE8EPPH3W4AnToJLE8CsOngsBgDZ4gDm33BMM+eAAXkCwb8Jq0QEYzJZcAhINRIVlIbCWHAIIEwLgAMarGbwxU2eSiPTRVHrJHgtBkaVRI77LK46WeNAERhwVIia3BTQgZ1Ee2Au37XHIeZ+-ZBukYsN6SoYCPB9FMgLgEBlKo1aOB4MEs1JgAukQArjUScHfVcLtErv0rpG0Dp4Fbq8HSYm6y7i0lIxQO8G8DmnmBu0lyTWk4FpWharIyvnyjnDsO2eT6cPpU9bggQoDyRvcp8d3p6tvN+TRe1hIx5+8nq1PStnk1PZQ97fDk-Hm-wBi8EwEp8mEkdE3f9rBQaBE2URxZDsRBqCkKQEEOQCiH8BlaViAJEMZdDUKafYViQ8ApFrVk2iIwEWTZAdiLZfo8GiGlcNrLCRydF0BzaZjgwYhEkEnadZ3kcpZHqWtkjoCJ6JIvp9gopAWOdb94PAKTI1kniQD40oZxzQThNHMS4AiAAPGIZM9fYfTQABZABNAgAC0AB1KgAEQAYRCZzABbOwAIDsAF3HnMAG1rAE3m5zAAdmwAKroALmclyLAANTc5zABKhwAQccADTnAB9O5zABcFwBazsADVXAAcawAMhucgBlAB1MBABFx5zABAmwAXTsAA5rnMACPHAB5xwAOQcAFLHcBM25kEwcBNyGx1shAAApMBnJCeL+qONoNBGpbxrAIhABAJwAFscAAkHnMAAAnAFtVhaMQxMAmySZCiAAMRmypMEgABbCwFqor0mlXDErpAFy7vacgqAWhB5WGoaO2G76XIQZyABV4vKhauE8MbeGQZGIYmty1RMghyBQYa2HRtaiA8hbcaaAmBz6DH1p+hK3LJtCEAWNgmgWb7ABjBwARPo2wBSDoW8hLoxPYhcuia4sSgWbl4J9rUu2XvsAHNn+YG9B0lO2mnTF2mquxo41ZlohGE1hWJsAEJ7AB6lhaiIA4a4Nt4mQAAJT1qQ8ckI2wE8D3eAmgBVO6DDcigLxM51fkoMQlOBx2nYQsPEFWKPoVj5AFqGNAUafTOaaIABFQPiA3DcXpMjQHbXCvIbTkzKGGhA0J0HRqe1ohjDu2yHNijyCFexAI6Yi0+kj33aad3uTJZL3h+IxhvZH76neMhlGB8YaWWQNfHcAT0bAEmB5yAApABx5wAFyYASlegdPFx2sN2v3OQEAQAn98qA-AB668-cAAe14JJbkdGU1A8LQBVOAXAQA) | [2_protected_falstad.txt](sim/2_protected_falstad.txt), [SPICE](sim/protected_spice.cir) |
| 기본 회로 (비교용) | [Falstad](https://www.falstad.com/circuit/circuitjs.html?ctz=CQAgjCAMB0l5AmEBmSICsb0cgKAG4gBsALCCSQBzFlgCcSaaJaCZTU06uATjeA350iUTtwDuQkQkjVhUXJJlyRLNPLyS1IeVXUjN-CtWXkqCpbLPVkM6xZR3j5OPcPbn6Qc8NekzokpqH1wAcyNzUnJKJl4QU3lTHxBKGUUXfQz4q3dXJJjs6ncC3QKwAHYDdL14tiyEOtzWOu0EIIdW9ttWdrwAZ0cemydzNAgAMwBDABs+gFNcAc7g12SIABceAFcFiuCyyowiMcOxlGhGTkhsMDm6K4R7oiIEdPRjgSQ-T4dv+i-BA12G8PmAPoFqGDYpIIeBwe0gQo+N9Ed9UOxyOU4LgwQCkOiMN5zEgACZzKZbabrAC00zmJNEECYsGucVhiNhBOYWLwuOIXUgZFhzlJ5MmlJpdIZTNEMDg3AAHkYxi1mOBqIAGOsAHz0AHT6gBi1wA6HXqABSAF57ABxresAY6OAGXGAJQALj1ABEAIIANQAwnrACVDgBBxwAac4AfTr1gBcFwC1nYANVcADjWADIa9QBlADqYEAIuN6wAgTYAXTsABzV6wAR44AeccAHIOAFLHcEqCshMOAWCha7QyAApMB6tgeyspMZletgApNkCAEAnAAtjgAJBvWAAAnALarXbAqHitforEbdZA7u9c4XCECAlYu8HgBjBwAifUPAKQdXZ3zFc3Syg43XsvHxI-cG5Ffg8AObMXpUvsgecp-1WNcUzALsSDoFcRHQWsEHecg1wAaTbPoAFkAE0SAALVdL02C7GDpCxYgwXiYjBwAJRILsiHQJAEGI8owHo8i1woxViCsF80GeYIwDVMAyEAT0bAEmB01ABx5wAFyftLssX-fiQEqeSBLIQBACbEvoTUAHrrpNwAB7bJ+GvOh7nrGAZTAoA) | [3_basic_falstad.txt](sim/3_basic_falstad.txt) |

[index.html](index.html)을 내려받아 브라우저로 열면 회로도를 눌러 가며 부품 설명과 배선 순서를 볼 수 있다. 화면의 압력 조절은 동작 원리를 보여 주는 모형이다.

## 막힌 곳과 남은 일

- [ ] 없는 부품을 주문한다. 목록은 [부품과 가격](docs/04-bom.md)에 있다.
- [ ] 보유한 24 V 어댑터의 플러그 규격(5.5×2.1 mm, 가운데 +)을 확인한다.
- [ ] 스위치 확인 회로를 조립하고 전압과 전류를 잰다.
- [ ] DAVC 3번, 4번 선의 +, −를 infoRAD에 확인한다. 매뉴얼 안에서 표기가 서로 다르다.
- [ ] DAVC 2번 출력의 기준선을 매뉴얼 Figure 2에서 확인한다. 지금은 4번(0 V)으로 가정했다.
- [ ] A3 모듈을 정한다. 지금 고른 제품은 출력만 있어 릴레이 상태를 읽을 수 없다.
