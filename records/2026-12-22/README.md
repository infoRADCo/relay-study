# 26-12-22 Numato USB 릴레이 보드 고장 분석과 수리 계획

12V 전원을 거꾸로 연결해 손상된 릴레이 구동 칩 U2(TBD62083AFWG)의 진단, 교체, 검증, 재발 방지 기록입니다.

![Numato 8채널 USB 릴레이 보드](images/board-connected.jpg)

- 작성: 김현호, 2026-12-23
- 대상: Numato Lab USB RELAY 8, 12V 릴레이(HF3FF 012-1ZST) 8개
- 발표 자료: [PPT 28장](slides/numato-relay-troubleshooting.pptx)

> **현재 상태**: U2 제거 완료, 새 칩 납땜 전. 5V 회로와 USB 통신은 정상입니다.

## 요약

| 구분 | 핵심 내용 | 바로가기 |
|---|---|---|
| **원인·진단** | 극성을 거꾸로 연결해 U2가 단락됨 | [원인](docs/01-failure-analysis.md#1-원인) · [진단](docs/01-failure-analysis.md#2-진단) |
| **파악** | U2 내부 다이오드로 역전류가 흐름 | [전류 경로](docs/01-failure-analysis.md#3-역극성-전류-경로) · [칩 구조](docs/01-failure-analysis.md#4-칩-구조) · [기생 다이오드](docs/01-failure-analysis.md#5-기생-다이오드) |
| **수리** | 보유한 하코 인두기로 새 U2 납땜 | [장비](docs/02-u2-replacement.md#1-장비) · [점검](docs/02-u2-replacement.md#3-새-칩을-붙이기-전-점검) · [납땜](docs/02-u2-replacement.md#4-납땜) |
| **검증** | 7단계 검사, 8채널이 모두 통과해야 합격 | [절차](docs/03-8ch-verification.md#절차-요약) · [채널별 기준](docs/03-8ch-verification.md#5단계-채널별-검사) · [판정과 기록표](docs/03-8ch-verification.md#최종-판정) |
| **예방** | 12V + 선에 쇼트키 다이오드 직렬 연결 | [쇼트키](docs/04-prevention.md#방법-1-추천-쇼트키-직렬-연결) · [퓨즈](docs/04-prevention.md#방법-2-퓨즈-직렬-쇼트키-병렬) · [부품](docs/04-prevention.md#부품) |
| **학습** | U2와 DMOS의 동작 원리 | [학습 자료](docs/05-learning.md) |
| **시험** | 고장 전 시험 기록과 두 보드의 진행 상황 | [시험 기록](docs/06-module-test.md) · [진행 상황](docs/06-module-test.md#5-두-보드의-진행-상황) |

## 다음 작업

역극성 보호를 먼저 달고, 칩을 교체한 뒤 검증합니다.

- [ ] **케이블 극성 재확인, 표기 수정**: DC 전압 측정에서 + 값 확인
- [ ] **12V + 선에 1N5822 직렬 연결**: 띠가 보드 쪽, 수축튜브 절연 완료
- [ ] **U2 패드와 릴레이 코일 점검**: 패드 이상 없음, 코일 8개 약 400Ω
- [ ] **새 U2 납땜**: 18핀 정렬 정상, 붙은 납 없음
- [ ] **8채널 검증과 결과 기록**: 7단계 모두 합격

극성 재확인과 패드·코일 점검은 부품이 도착하기 전에도 할 수 있습니다.

## 폴더 구성

```text
.
├── README.md                   요약과 바로가기
├── docs/
│   ├── 01-failure-analysis.md  원인, 진단, 고장 메커니즘
│   ├── 02-u2-replacement.md    장비, 사전 점검, 납땜
│   ├── 03-8ch-verification.md  검증 절차, 판정 기준, 기록표
│   ├── 04-prevention.md        역극성 보호와 부품
│   ├── 05-learning.md          칩과 DMOS 학습 자료
│   └── 06-module-test.md       고장 전 시험 기록과 진행 상황
├── images/                     사진과 그림
└── slides/                     발표 자료
```

## 참고 자료

- [Toshiba TBD62083A 시리즈 데이터시트](https://toshiba.semicon-storage.com/info/datasheet_en_20160511.pdf?did=29893)
- [Numato 8 Channel USB Relay Module 문서](https://docs.numato.com/doc/8-channel-usb-relay-module/)

등가회로 그림의 원본은 Toshiba 데이터시트입니다.
