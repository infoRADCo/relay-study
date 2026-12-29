"""모의 선로 계산: 실제 케이블(5 m씩 잘게 나눈 모델)과 25 m 모듈 회로를 비교한다.
실행: py line_sim.py  (numpy, matplotlib 필요)"""
import numpy as np

R, C, Z0 = 0.158, 42e-12, 120          # 왕복 도선 저항(ohm/m), 선간 용량(F/m), 임피던스: 24AWG 120옴 케이블
L = Z0 ** 2 * C                        # 인덕턴스(H/m)
VOC, RS = 3.3, 64.8                    # 드라이버 가정: 54옴에서 1.5V가 나오는 규격 최저 수준
TERM = {"T0": [], "T2": [0, 4], "T5": [0, 1, 2, 3, 4]}

def dc(r, term, drv=0):
    """구간당 왕복 저항 r일 때 반대쪽 끝의 직류 전압"""
    G = np.diag([1 / 12000.0] * 5); I = np.zeros(5)
    for i in range(4):
        G[i:i + 2, i:i + 2] += np.array([[1, -1], [-1, 1]]) / r
    for t in term: G[t, t] += 1 / Z0
    G[drv, drv] += 1 / RS; I[drv] = VOC / RS
    return np.linalg.solve(G, I)[4 - drv]

def wave(cells, r, l, c, term, bits, baud=115200, dt=5e-9):
    """구간마다 cells개의 파이형 회로를 넣고 보드 5의 파형을 계산 (사다리꼴 적분)"""
    n = 4 * cells; N = n + 1
    cap = np.full(N, c); cap[[0, -1]] = c / 2
    g = np.full(N, 0.0); g[[i * cells for i in range(5)]] = 1 / 12000
    for t in term: g[t * cells] += 1 / Z0
    g[0] += 1 / RS
    A = np.zeros((N + n, N + n)); B = np.zeros(N + n); B[0] = 1 / RS / cap[0]
    A[range(N), range(N)] = -g / cap
    for k in range(n):
        A[k, N + k] = -1 / cap[k]; A[k + 1, N + k] = 1 / cap[k + 1]
        A[N + k, k], A[N + k, k + 1], A[N + k, N + k] = 1 / l, -1 / l, -r / l
    t = np.arange(0, len(bits) / baud, dt)
    u = VOC * (2 * np.array(bits)[np.minimum((t * baud).astype(int), len(bits) - 1)] - 1)
    a = dt / 100e-9; v = np.empty_like(u); s = u[0]
    for i, x in enumerate(u): s += a * (x - s); v[i] = s      # 상승 시간 약 0.2us
    E = np.eye(N + n); M = np.linalg.inv(E - A * dt / 2); P = M @ (E + A * dt / 2); Q = M @ B * dt
    x = np.linalg.solve(-A, B * v[0]); y = np.empty_like(t)
    for i in range(len(t)): x = P @ x + Q * v[i]; y[i] = x[N - 1]
    return t * 1e6, y

if __name__ == "__main__":
    print("[저항만] 도선당 저항, 환산 총 길이, T2, T5 먼 쪽 끝 전압(V)")
    for q in (2.0, 6.2, 12, 20, 33, 47, 68, 100):
        print(f"{q:5}  {8 * q / R:6.0f} m  {dc(2 * q, TERM['T2']):.2f}  {dc(2 * q, TERM['T5']):.2f}")
    print("[배선 확인] 전원 끄고 보드 1 단자에서 잰 저항(ohm): 도선당 저항, T2, T5")
    for q in (2.0, 6.2, 12, 20, 33, 47, 68, 100):
        x = Z0
        for _ in range(4): x = 1 / (1 / Z0 + 1 / (x + 2 * q))
        print(f"{q:5}  {1 / (1 / Z0 + 1 / (Z0 + 8 * q)):.0f}  {x:.0f}")
    for k in ("T2", "T5"):
        lo, hi = 0.1, 500
        for _ in range(60):
            m = (lo + hi) / 2; lo, hi = (m, hi) if dc(2 * m, TERM[k]) > 0.2 else (lo, m)
        print(f"{k}: 0.2V가 되는 도선당 저항 {lo:.1f} ohm, 환산 {8 * lo / R:.0f} m")

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    bits = [1, 0, 1, 1, 0, 0, 1, 0, 1]; T = 1e6 / 115200
    fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    for p, (k, term) in zip(ax, TERM.items()):
        t, a = wave(15, R * 5, L * 5, C * 5, term, bits)               # 5 m 단위 = 실제 케이블 기준
        _, b = wave(3, 2 * 2.0, 2 * 7.5e-6, 1e-9, term, bits)          # 구간당 25 m 모듈 3개
        _, d = wave(1, 2 * 6.2, 1e-8, 1e-12, term, bits)               # 저항만
        mid = [int((i + .5) * T / (t[1] - t[0])) for i in range(1, len(bits))]
        f = lambda y: min(abs(y[m]) for m in mid)
        print(f"{k} 300 m, 비트 중앙 최소 전압(V): 케이블 {f(a):.2f} / 모듈 {f(b):.2f} / 저항만 {f(d):.2f} | 최대 {a.max():.2f} / {b.max():.2f} / {d.max():.2f} | 비트 중앙 최대 차이 {max(abs(a[m] - b[m]) for m in mid):.3f}")
        p.plot(t, a, color="#222222", lw=2.2, label="Cable 300 m (model)")
        p.plot(t, b, color="#2a78d6", lw=1.6, label="25 m modules: R + L + C")
        p.plot(t, d, color="#d9730d", lw=1.2, ls="--", label="Resistor only")
        p.axhspan(-0.2, 0.2, color="#bbbbbb", alpha=.4, lw=0)
        p.set_title(f"{k}  ({len(term)} terminators)", loc="left", fontsize=10); p.set_ylabel("Board 5, V(+) - V(-)")
        p.spines[["top", "right"]].set_visible(False)
    ax[0].legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(.6, 1.25), ncol=3); ax[2].set_xlabel("Time (us), 115200 bps. Gray band: receiver undefined, +/-0.2 V")
    fig.tight_layout(); fig.savefig("line_sim.png", dpi=130)
