# -*- coding: utf-8 -*-
"""Ve hinh/bieu do cho bao cao GD1 -> ../02_BaoCao/hinh/*.png (doc du_lieu_bao_cao.npz + csv RM)."""
import os, csv, math
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(D, "..", "02_BaoCao", "hinh"); os.makedirs(H, exist_ok=True)
z = np.load(os.path.join(D, "du_lieu_bao_cao.npz"))
xy, el, pt, U, F = z["xy"], z["el"], z["pt"], z["U"], z["f"]
SC = list(z["scen"]); DMG = int(z["dmg"])
TEN = {"BASE": "Lý tưởng", "D1_T10": "D1: −10% lực căng", "D1_T20": "D1: −20% lực căng",
       "D2_T45": "D2: −45% lực căng", "D2_EI25": "D2: −25% EI giữa nhịp", "D3_CUT": "D3: đứt dây 4030"}
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]   # thu tu co dinh
INK, INK2, GRID, MUTE = "#191919", "#666666", "#e6e6e6", "#b8b8b8"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTE, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 200})
deck = [i for i in range(len(xy)) if abs(xy[i, 1]) < 1e-9 and i < 181]
deck = sorted(deck, key=lambda i: xy[i, 0])

def frame(ax, u=None, s=0.0, lw_c=0.6, col="#9a9a9a", col_c="#c9c9c9", hide=None):
    P = xy + (0 if u is None else s * np.c_[u[0::3], u[1::3]])
    for eid, a, b, cab in el:
        if hide is not None and eid == hide: continue
        ax.plot(P[[a, b], 0], P[[a, b], 1], color=col_c if cab else col, lw=lw_c if cab else 1.6, solid_capstyle="round", zorder=2 if cab else 3)

def save(fig, n): fig.savefig(os.path.join(H, n), bbox_inches="tight", facecolor="white"); plt.close(fig)

# H1 so do cau + diem quan trac
fig, ax = plt.subplots(figsize=(10, 3.4)); ax.grid(False)
frame(ax, col=INK, col_c="#7fa9dc", lw_c=0.8)
e = el[el[:, 0] == DMG][0]; ax.plot(xy[[e[1], e[2]], 0], xy[[e[1], e[2]], 1], color=C[7], lw=2.2, zorder=4)
ax.annotate("Dây 4030 (giả định hư hỏng)", xy=xy[[e[1], e[2]]].mean(0), xytext=(255, -32), color=INK, fontsize=8,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
lab = {1: (0, 6), 2: (0, 6), 3: (-9, -11), 4: (9, -11), 5: (0, -11), 6: (0, -11), 7: (0, -11)}
for k, i in pt:
    ax.plot(*xy[i], "o", ms=8, mfc=C[1], mec="white", mew=1.5, zorder=5)
    ax.text(xy[i, 0] + lab[k][0], xy[i, 1] + lab[k][1], str(k), ha="center", va="center", fontsize=9, weight="bold", color=INK)
for x0, x1, t in [(0, 120, "120 m"), (120, 420, "300 m"), (420, 540, "120 m")]:
    ax.annotate("", (x0, -52), (x1, -52), arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.7)); ax.text((x0 + x1) / 2, -49, t, ha="center", fontsize=8, color=INK2)
ax.text(128, 80, "T1", fontsize=8, color=INK2); ax.text(428, 80, "T2", fontsize=8, color=INK2)
ax.set_aspect("equal"); ax.set_xlim(-15, 555); ax.set_ylim(-58, 90); ax.axis("off")
save(fig, "H1_so_do_cau.png")

# H2 luc cang day ly tuong
rows = list(csv.DictReader(open(os.path.join(D, "day_vang_BASE.csv"), encoding="utf-8-sig")))
fig, ax = plt.subplots(figsize=(10, 3.2))
ids = [int(r["phan_tu"]) for r in rows]; T = [float(r["T_ly_tuong_kN"]) / 1000 for r in rows]
xpos = np.arange(len(ids)) + np.repeat([0, 1, 2, 3], 10) * 1.2
ax.bar(xpos, T, width=0.8, color=[C[7] if i == DMG else C[0] for i in ids], zorder=3)
for g, (name, x0) in enumerate([("T1 – nhịp biên", 0), ("T1 – nhịp chính", 11.2), ("T2 – nhịp chính", 22.4), ("T2 – nhịp biên", 33.6)]):
    ax.text(x0 + 4.5, 15.2, name, ha="center", fontsize=8, color=INK2)
ax.set_xticks(xpos); ax.set_xticklabels([str(i)[-2:] for i in ids], fontsize=6.5)
ax.set_ylabel("Lực căng T (MN)"); ax.set_ylim(0, 16.5); ax.grid(axis="x", visible=False)
ax.text(xpos[ids.index(DMG)], T[ids.index(DMG)] + 0.3, "4030", ha="center", fontsize=7, color=INK)
save(fig, "H2_luc_cang_day.png")

# H3 6 dang dao dong BASE
phi = z["phi_base"]; fig, axs = plt.subplots(3, 2, figsize=(10, 6.2))
for k, ax in enumerate(axs.T.flat):
    ax.grid(False); frame(ax, col="#d4d4d4", col_c="#ececec")
    v = phi[:, k]; s = 40 / np.abs(v).max(); frame(ax, v, s, col=C[0], col_c="#9cc4ef")
    ax.set_title(f"Mode {k + 1}: f = {F[0, k]:.3f} Hz", fontsize=9, color=INK, loc="left")
    ax.set_aspect("equal"); ax.set_xlim(-10, 550); ax.set_ylim(-60, 140); ax.axis("off")
save(fig, "H3_dang_dao_dong.png")

# H4 RM vs Python
cmp_ = list(csv.DictReader(open(os.path.join(D, "ket_qua_so_sanh.csv"), encoding="utf-8-sig")))
m = np.arange(1, 13); rm = np.array([float(r["BASE_RM"]) for r in cmp_]); py = np.array([float(r["BASE_Py"]) for r in cmp_])
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.plot(m, rm, "o", ms=8, color=C[0], mec="white", mew=1.2, label="RM Bridge", zorder=3)
ax.plot(m, py, "s", ms=4.5, color=C[1], label="FEM Python (đối chứng)", zorder=4)
ax.set_xticks(m); ax.set_xlabel("Số thứ tự dạng dao động"); ax.set_ylabel("Tần số (Hz)"); ax.legend(loc="upper left")
ax.text(12, 0.3, f"Sai lệch lớn nhất {np.max(np.abs(rm - py) / py) * 100:.2f}%", ha="right", fontsize=8, color=INK2)
save(fig, "H4_so_sanh_RM_Python.png")

# H5 do nhay tan so mode 1-6 (Python, do phan giai cao hon RM 3 chu so)
fig, ax = plt.subplots(figsize=(10, 3.4)); w = 0.15
for j, s in enumerate(SC[1:]):
    d = (F[j + 1, :6] - F[0, :6]) / F[0, :6] * 100
    ax.bar(np.arange(6) + (j - 2) * w, d, width=w * 0.88, color=C[j], label=TEN[s], zorder=3)
ax.axhline(0, color=INK2, lw=0.8); ax.set_xticks(range(6)); ax.set_xticklabels([f"Mode {k + 1}\n{F[0, k]:.3f} Hz" for k in range(6)])
ax.set_ylabel("Thay đổi tần số so với lý tưởng (%)"); ax.legend(ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=8); ax.grid(axis="x", visible=False)
save(fig, "H5_do_nhay_tan_so.png")

# H6 chuyen vi tinh doc dam (Python) + ux dinh thap (RM)
fig, ax = plt.subplots(figsize=(10, 3.4))
xd = xy[deck, 0]
for j, s in enumerate(SC):
    ax.plot(xd, U[j][[3 * i + 1 for i in deck]] * 1000, color=C[j], lw=2 if s in ("BASE", "D3_CUT") else 1.4, label=TEN[s])
for xv in (120, 420): ax.axvline(xv, color=MUTE, lw=0.8, ls="--")
ax.set_xlabel("Vị trí dọc cầu x (m)"); ax.set_ylabel("Chuyển vị đứng dầm (mm)"); ax.set_xlim(0, 540)
ax.legend(ncol=3, fontsize=8, loc="lower left")
save(fig, "H6_chuyen_vi_dam.png")

st = list(csv.DictReader(open(os.path.join(D, "chuyen_vi_tinh_RM.csv"), encoding="utf-8-sig")))
fig, ax = plt.subplots(figsize=(7, 3.2)); xx = np.arange(len(st))
ax.bar(xx - 0.19, [float(r["ux_dinh_thap1(1)"]) for r in st], 0.36, color=C[0], label="Điểm 1 – đỉnh tháp T1", zorder=3)
ax.bar(xx + 0.19, [float(r["ux_dinh_thap2(2)"]) for r in st], 0.36, color=C[1], label="Điểm 2 – đỉnh tháp T2", zorder=3)
ax.set_xticks(xx); ax.set_xticklabels([r["kich_ban"] for r in st]); ax.set_ylabel("Chuyển vị dọc cầu đỉnh tháp (mm)")
ax.legend(loc="upper left"); ax.grid(axis="x", visible=False); ax.axhline(0, color=INK2, lw=0.8)
save(fig, "H7_chuyen_vi_dinh_thap.png")

# H8 chi so nao nhay: f mode 3 tong the vs f1 day 4030
r4030 = [r for r in rows if int(r["phan_tu"]) == DMG][0]; L4030 = float(r4030["L_m"]); A = float(r4030["A_m2"])
import json; Tj = json.load(open(os.path.join(D, "tom_tat_python.json"), encoding="utf-8"))["T_day_hu_hong"]
lv = ["D1_T10", "D1_T20", "D2_T45"]
dfc = [(math.sqrt(Tj[s] / Tj["BASE"]) - 1) * 100 for s in lv]
dfg = [(F[SC.index(s), 2] - F[0, 2]) / F[0, 2] * 100 for s in lv]
fig, ax = plt.subplots(figsize=(7, 3.2)); xx = np.arange(3)
b1 = ax.bar(xx - 0.19, dfg, 0.36, color=C[0], label="Tần số tổng thể mode 3 (FFT điểm 1–7)", zorder=3)
b2 = ax.bar(xx + 0.19, dfc, 0.36, color=C[1], label="Tần số riêng dây 4030 (cảm biến trên dây)", zorder=3)
for b, v in list(zip(b1, dfg)) + list(zip(b2, dfc)):
    ax.text(b.get_x() + b.get_width() / 2, v - 0.6, f"{v:.2f}%", ha="center", va="top", fontsize=7.5, color=INK)
ax.set_xticks(xx); ax.set_xticklabels([TEN[s] for s in lv]); ax.set_ylabel("Thay đổi tần số (%)"); ax.set_ylim(-20, 1)
ax.axhline(0, color=INK2, lw=0.8); ax.legend(loc="lower left", fontsize=8); ax.grid(axis="x", visible=False)
save(fig, "H8_chi_so_nhay.png")

# H9 mode 3: ly tuong vs dut day
pc = z["phi_cut"]; fig, ax = plt.subplots(figsize=(10, 3)); ax.grid(False)
for j, (v, col, lab_) in enumerate([(phi[:, 2], C[0], f"Lý tưởng, f = {F[0, 2]:.3f} Hz"), (pc[:, 2], C[1], f"Đứt dây 4030, f = {F[5, 2]:.3f} Hz")]):
    v = v * (1 if v[3 * deck[90] + 1] > 0 else -1); s = 40 / np.abs(v).max()
    P = xy + s * np.c_[v[0::3], v[1::3]]; ax.plot(P[deck, 0], P[deck, 1], color=col, lw=2, label=lab_)
ax.plot(xy[deck, 0], xy[deck, 1], color=MUTE, lw=1); ax.legend(ncol=2, loc="lower right", bbox_to_anchor=(1.0, 1.0), fontsize=8); ax.set_xlabel("Vị trí dọc cầu x (m)")
ax.set_yticks([]); ax.set_title("Dạng dao động 3 dọc dầm (chuẩn hóa)", loc="left", fontsize=9, color=INK)
save(fig, "H9_mode3_dut_day.png")
print("so hinh:", len([f for f in os.listdir(H) if f.endswith(".png")]))
