# -*- coding: utf-8 -*-
"""
Sinh mo hinh cau day vang 2 thap (2D, mat phang X-Y, Y huong len) cho RM Bridge (TCL)
+ tu giai FEM doi chung (numpy/scipy): luc cang day "ly tuong" va tan so dao dong rieng.

Chay:  python gen_cdv.py            -> ghi tat ca file vao thu muc chua script
So lieu la GIA DINH (xem THONG_SO_GIA_DINH.md).
Don vi: m, kN, kN/m2, t (khoi luong), s.
"""
import os, json, math, csv
import numpy as np
from scipy.linalg import eigh, solve

OUT = os.path.dirname(os.path.abspath(__file__))
G = 9.81

# ---------------------------------------------------------------- THONG SO GIA DINH
P = dict(
    L_side=120.0, L_main=300.0,          # nhip 120 + 300 + 120 m
    dx=3.0,                              # buoc luoi dam
    y_base=-40.0, y_top=80.0,            # chan thap / dinh thap (mat cau y=0)
    n_cab=10,                            # so day moi phia moi thap (moi mat phang day)
    y_anc0=55.0, dy_anc=2.5,             # neo tren thap: 55 ... 77.5 m
    a_main0=30.0, da_main=12.0,          # neo tren dam phia nhip chinh: 30..138 m tu tim thap
    a_side0=30.0, da_side=9.0,           # neo phia nhip bien: 30..111 m
    # Dam BTCT DUL 2 suon bien, B=25 m, be tong f'c=50 MPa (TCVN 11823-5:2017 / AASHTO LRFD)
    fc=50.0, K1=1.0, nu_c=0.2,
    deck=dict(A=12.0, Ix=14.0, Iy=440.0, Iz=8.0),
    w_road=22.5,                         # be rong phan xe chay (m) -> so lan thiet ke
    t_DW=0.075, gam_DW=2250*9.81/1000,   # lop phu BT nhua 75 mm, 2250 kg/m3 (Bang 3.5.1-1)
    DC2=25.0,                            # lan can + go chan banh + dai phan cach + chieu sang (kN/m, gia dinh)
    # Thap BTCT C50, 2 cot rong (gop 2 cot cho mo hinh 2D)
    tower_up=dict(A=26.9, Ix=150.0, Iy=200.0, Iz=110.0),
    tower_lo=dict(A=30.1, Ix=200.0, Iy=300.0, Iz=166.0),
    # Day vang: tao cap 7 soi D15.2 (140 mm2/tao), fpu=1860 MPa, 2 mat phang day
    E_s=1.97e8, G_s=7.6e7,               # Ep = 197 000 MPa (TCVN 11823-5 Dieu 5.4.4.2)
    gam_s=7850*9.81/1000*1.15,           # thep 7850 kg/m3 (Bang 3.5.1-1) x1.15 (vo HDPE, sap) = 88.6 kN/m3
    A_strand=1.40e-4, fpu=1.86e6, n_plane=2, sig_lim=0.45,   # gioi han su dung 0.45 fpu (PTI DC45.1, AASHTO tham chieu)
    # Hoat tai HL-93 (TCVN 11823-3 Dieu 3.6.1.2), IM = 33% (Bang 3.6.2.1-1)
    truck=[(35.0, 0.0), (145.0, 4.3), (145.0, 8.6)], tandem=[(110.0, 0.0), (110.0, 1.2)], q_lane=9.3, IM=0.33,
    m_pres={1: 1.2, 2: 1.0, 3: 0.85},    # he so lan (Bang 3.6.1.1.2-1), >3 lan: 0.65
)
# Vat lieu be tong theo TCVN 11823-3 Bang 3.5.1-1 va TCVN 11823-5 Pt 5.4.2.4-1
P["gc_plain"] = 2240 + 2.29 * P["fc"]                    # kg/m3 (35 < f'c <= 105 MPa)
P["gam_c"] = (P["gc_plain"] + 80) * 9.81 / 1000           # BTCT: +80 kg/m3 -> kN/m3
P["E_c"] = 0.043 * P["K1"] * P["gc_plain"] ** 1.5 * math.sqrt(P["fc"]) * 1000   # kN/m2
P["G_c"] = P["E_c"] / (2 * (1 + P["nu_c"]))
P["DW"] = P["t_DW"] * P["w_road"] * P["gam_DW"]
P["SDL"] = P["DC2"] + P["DW"]
P["NL"] = int(P["w_road"] // 3.5)                          # so lan thiet ke (Dieu 3.6.1.1.1)

# Vi tri hu hong (theo tai lieu: day vang thap 2)
DMG_CABLE = 4030          # thap 2, phia nhip chinh, day ngoai cung (dai nhat, neo gan giua nhip)
SCEN = {
    "BASE":       dict(desc="Ly tuong (baseline)"),
    "D1_T10":     dict(desc="Nhe: giam 10% luc cang day 4030 (thap 2)", T=0.90),
    "D1_T20":     dict(desc="Nhe: giam 20% luc cang day 4030 (thap 2)", T=0.80),
    "D2_T45":     dict(desc="Trung binh: giam 45% luc cang day 4030 (thap 2)", T=0.55),
    "D2_EI25":    dict(desc="Trung binh: giam 25% EI dam giua nhip (270 +/- 6 m)", EI=0.75),
    "D3_CUT":     dict(desc="Nang: dut hoan toan day 4030 (thap 2)", cut=True),
}

# ---------------------------------------------------------------- HINH HOC
xT1 = P["L_side"]; xT2 = P["L_side"] + P["L_main"]; Ltot = 2 * P["L_side"] + P["L_main"]
nd = int(round(Ltot / P["dx"]))
nodes = {}                      # id -> (x, y)
for i in range(nd + 1):
    nodes[1001 + i] = (i * P["dx"], 0.0)
deck_node = lambda x: 1001 + int(round(x / P["dx"]))

anc_y = [P["y_anc0"] + k * P["dy_anc"] for k in range(P["n_cab"])]
lv = [-40, -30, -20, -10, 0, 10, 20, 30, 40, 50] + anc_y + [P["y_top"]]
tow_nodes = {}
for t, (base, xT) in enumerate([(2001, xT1), (3001, xT2)]):
    ids = []
    for j, y in enumerate(lv):
        nodes[base + j] = (xT, float(y)); ids.append(base + j)
    tow_nodes[t] = ids
tow_anchor = lambda t, k: tow_nodes[t][lv.index(anc_y[k])]

elems = []   # dict(id, type, n1, n2, sec)
for i in range(nd):
    elems.append(dict(id=1001 + i, typ="BEAM", n1=1001 + i, n2=1002 + i, grp="deck"))
for t, base in [(0, 2001), (1, 3001)]:
    ids = tow_nodes[t]
    for j in range(len(ids) - 1):
        grp = "tlo" if lv[j + 1] <= 0 else "tup"
        elems.append(dict(id=base + j, typ="BEAM", n1=ids[j], n2=ids[j + 1], grp=grp))
cables = []  # (eid, tower, side, k)
for k in range(P["n_cab"]):
    a_m = P["a_main0"] + k * P["da_main"]; a_s = P["a_side0"] + k * P["da_side"]
    for eid, t, xd in [(4001 + k, 0, xT1 - a_s), (4011 + k, 0, xT1 + a_m),
                       (4021 + k, 1, xT2 - a_m), (4031 + k, 1, xT2 + a_s)]:
        elems.append(dict(id=eid, typ="CABLE", n1=tow_anchor(t, k), n2=deck_node(xd), grp="cab"))
elems.sort(key=lambda e: e["id"])
E = {e["id"]: e for e in elems}
cab_ids = sorted(e["id"] for e in elems if e["typ"] == "CABLE")

# Diem quan trac 1..7
PT = {1: tow_nodes[0][-1], 2: tow_nodes[1][-1], 3: deck_node(xT1), 4: deck_node(xT2),
      5: deck_node(Ltot / 2), 6: deck_node(0.0), 7: deck_node(Ltot)}
# Gio tua: chan thap ngam; mo A1 (x,y), mo A2 (y); goi tai thap (y) -> diem 3,4
SUP = {tow_nodes[0][0]: (1, 1, 1), tow_nodes[1][0]: (1, 1, 1),
       PT[6]: (1, 1, 0), PT[7]: (0, 1, 0), PT[3]: (0, 1, 0), PT[4]: (0, 1, 0)}

def geom(e):
    (x1, y1), (x2, y2) = nodes[e["n1"]], nodes[e["n2"]]
    L = math.hypot(x2 - x1, y2 - y1); return L, (x2 - x1) / L, (y2 - y1) / L

# ---------------------------------------------------------------- FEM 2D
nid = sorted(nodes); idx = {n: i for i, n in enumerate(nid)}; ndof = 3 * len(nid)
def dofs(e): a, b = 3 * idx[e["n1"]], 3 * idx[e["n2"]]; return [a, a+1, a+2, b, b+1, b+2]
fixed = [3 * idx[n] + d for n, f in SUP.items() for d in range(3) if f[d]]
free = np.setdiff1d(np.arange(ndof), fixed)

def props(e, sc, A_cab, Eeq):
    if e["typ"] == "CABLE":
        return dict(E=Eeq[e["id"]], A=A_cab[e["id"]], I=0.0, w=P["gam_s"] * A_cab[e["id"]])
    s = P["deck"] if e["grp"] == "deck" else (P["tower_up"] if e["grp"] == "tup" else P["tower_lo"])
    I = s["Iz"]
    if e["grp"] == "deck" and sc.get("EI") and abs(nodes[e["n1"]][0] + P["dx"]/2 - Ltot/2) <= 6.0:
        I *= sc["EI"]
    w = P["gam_c"] * s["A"] + (P["SDL"] if e["grp"] == "deck" else 0.0)
    xm = 0.5 * (nodes[e["n1"]][0] + nodes[e["n2"]][0])
    if e["grp"] == "deck" and (xm < xT1 - P["a_side0"] + P["da_side"]/2 or xm > xT2 + P["a_side0"] - P["da_side"]/2):
        w += P.get("CW", 0.0)
    return dict(E=P["E_c"], A=s["A"], I=I, w=w)

def T_mat(c, s):
    R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]); T = np.zeros((6, 6)); T[:3, :3] = R; T[3:, 3:] = R; return T

def assemble(sc, A_cab, Eeq, active):
    K = np.zeros((ndof, ndof)); M = np.zeros((ndof, ndof)); F = np.zeros(ndof)
    for e in elems:
        if e["id"] not in active: continue
        L, c, s = geom(e); p = props(e, sc, A_cab, Eeq); d = dofs(e); T = T_mat(c, s)
        EA, EI = p["E"] * p["A"] / L, p["E"] * p["I"]
        k = np.zeros((6, 6))
        k[0, 0] = k[3, 3] = EA; k[0, 3] = k[3, 0] = -EA
        if e["typ"] == "BEAM":
            a, b, cc = 12*EI/L**3, 6*EI/L**2, EI/L
            k[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = [[a, b, -a, b], [b, 4*cc, -b, 2*cc], [-a, -b, a, -b], [b, 2*cc, -b, 4*cc]]
        K[np.ix_(d, d)] += T.T @ k @ T
        m = p["w"] / G * L
        if e["typ"] == "BEAM":   # khoi luong nhat quan
            ml = m / 420.0 * np.array([[140, 0, 0, 70, 0, 0], [0, 156, 22*L, 0, 54, -13*L], [0, 22*L, 4*L*L, 0, 13*L, -3*L*L],
                                       [70, 0, 0, 140, 0, 0], [0, 54, 13*L, 0, 156, -22*L], [0, -13*L, -3*L*L, 0, -22*L, 4*L*L]])
            M[np.ix_(d, d)] += T.T @ ml @ T
        else:                     # day: khoi luong tap trung
            for q in (0, 1, 3, 4): M[d[q], d[q]] += m / 2
        # tai trong ban than + SDL: phan bo deu theo chieu dai phan tu, phuong -Y
        W = p["w"] * L
        F[d[1]] -= W / 2; F[d[4]] -= W / 2
        if e["typ"] == "BEAM" and abs(s) < 1e-9:
            F[d[2]] -= p["w"] * L * L / 12; F[d[5]] += p["w"] * L * L / 12
    return K, M, F

def fx0_vec(e, F0=1.0):
    L, c, s = geom(e); d = dofs(e); f = np.zeros(ndof)
    f[d[0]] += F0 * c; f[d[1]] += F0 * s; f[d[3]] -= F0 * c; f[d[4]] -= F0 * s   # keo 2 nut lai gan nhau
    return f

def solve_static(K, F):
    u = np.zeros(ndof); u[free] = solve(K[np.ix_(free, free)], F[free], assume_a="sym"); return u

def cab_force(e, u, F0, A, Ecab):
    L, c, s = geom(e); d = dofs(e)
    return F0 + Ecab * A / L * (c * (u[d[3]] - u[d[0]]) + s * (u[d[4]] - u[d[1]]))

def ernst(e, T, A):
    L, c, s = geom(e); Lh = L * abs(c); w = P["gam_s"] * A
    return P["E_s"] / (1 + (w * Lh) ** 2 * P["E_s"] * A / (12 * T ** 3))

# ---------------------------------------------------------------- 1) LUC CANG LY TUONG (zero-displacement)
# Phuong phap "dien tich chiu tai" (dam gian don giua cac neo): luc day muc tieu
#  - day nhip chinh: thanh phan dung = trong luong dam trong pham vi chiu tai cua neo
#  - day nhip bien: can bang luc ngang tai tung neo thap (thap khong chiu uon do day)
#  - nhip bien co doi trong (ballast) de can bang thanh phan dung cua day nhip bien
def deck_reactions(w_of_x):
    dn = list(range(1001, 1001 + nd + 1)); li = {n: i for i, n in enumerate(dn)}; nn = 2 * len(dn)
    K = np.zeros((nn, nn)); F = np.zeros(nn); EI = P["E_c"] * P["deck"]["Iz"]; L = P["dx"]
    a, b, c = 12*EI/L**3, 6*EI/L**2, EI/L
    ke = np.array([[a, b, -a, b], [b, 4*c, -b, 2*c], [-a, -b, a, -b], [b, 2*c, -b, 4*c]])
    for i in range(nd):
        d = [2*i, 2*i+1, 2*i+2, 2*i+3]; K[np.ix_(d, d)] += ke
        w = w_of_x(nodes[1001+i][0] + L/2); F[d] += [-w*L/2, -w*L*L/12, -w*L/2, w*L*L/12]
    sup = sorted({E[i]["n2"] for i in cab_ids} | {PT[3], PT[4], PT[6], PT[7]})
    fx = [2*li[n] for n in sup]; fr = np.setdiff1d(np.arange(nn), fx)
    u = np.zeros(nn); u[fr] = solve(K[np.ix_(fr, fr)], F[fr]); R = K @ u - F
    return {n: R[2*li[n]] for n in sup}

w_deck = P["gam_c"] * P["deck"]["A"] + P["SDL"]
# dien tich chiu tai (dam gian don giua cac neo): k=1 nhan 1/2 khoang tu goi thap, k=n_cab nhan 1/2 khe giua nhip
trib = [P["a_main0"]/2 + P["da_main"]/2] + [P["da_main"]]*(P["n_cab"]-2) + [P["da_main"]/2 + (P["L_main"]/2 - P["a_main0"] - (P["n_cab"]-1)*P["da_main"])]
Rm = {E[i0 + k]["n2"]: w_deck * trib[k] for i0 in (4011, 4021) for k in range(P["n_cab"])}
T_tar = {}
for t, (im, is_) in enumerate([(4011, 4001), (4021, 4031)]):
    for k in range(P["n_cab"]):
        em, es = E[im + k], E[is_ + k]
        _, cm, sm = geom(em); _, cs, ss = geom(es)
        Tm = Rm[em["n2"]] / abs(sm); T_tar[em["id"]] = Tm
        T_tar[es["id"]] = Tm * abs(cm) / abs(cs)
# doi trong nhip bien: bu phan chenh luc dung day nhip bien so voi trong luong dam nhip bien
V_side = sum(T_tar[i] * abs(geom(E[i])[2]) for i in list(range(4001, 4011)))
P["CW"] = max(0.0, (V_side - w_deck * (P["L_side"] - P["a_side0"] + P["da_side"]/2)) / (P["L_side"] - P["a_side0"] + P["da_side"]/2))
# tinh lai phan luc co doi trong -> luc day nhip chinh khong doi (doi xung qua thap) - giu T_tar
# ---- hoat tai HL-93 bang duong anh huong (TCVN 11823-3 Dieu 3.6.1.3)
deck_ids = list(range(1001, 1001 + nd + 1)); xd = np.array([nodes[n][0] for n in deck_ids])
def ll_max(y):
    """Hieu ung duong lon nhat cua 1 lan: (xe*(1+IM), lan) tu duong anh huong y(x) (tai don vi huong xuong)."""
    lane = P["q_lane"] * np.trapezoid(np.clip(y, 0, None), xd)
    best = 0.0
    for veh in (P["truck"], P["tandem"]):
        span = max(o for _, o in veh)
        for p in np.arange(0, xd[-1] - span + 1e-9, 0.25):
            for sg in (1, -1):
                xs = [p + (o if sg > 0 else span - o) for _, o in veh]
                best = max(best, sum(w * np.interp(x, xd, y) for (w, _), x in zip(veh, xs)))
    return best * (1 + P["IM"]), lane
def lanes_factor():
    return max(n * P["m_pres"].get(n, 0.65) for n in range(1, P["NL"] + 1))
def influence(K, A, Ee, act=None):
    act = act or set(E)
    Fu = np.zeros((ndof, len(deck_ids)))
    for j, n in enumerate(deck_ids): Fu[3 * idx[n] + 1, j] = -1.0
    Uu = np.zeros((ndof, len(deck_ids))); Uu[free] = solve(K[np.ix_(free, free)], Fu[free], assume_a="sym")
    Ic = {i: np.array([cab_force(E[i], Uu[:, j], 0.0, A[i], Ee[i]) for j in range(len(deck_ids))]) for i in cab_ids if i in act}
    return Uu, Ic

# ---- trang thai "ly tuong": luc muc tieu theo dien tich chiu tai, sau do hieu chinh FX0 bang binh phuong toi thieu
#      de mat cau gan phang va thap khong vong (trong so 10 mm ~ 1000 kN lech so voi luc muc tieu)
A_cab = {i: P["n_plane"] * max(19, math.ceil(T_tar[i] / (0.40 * P["fpu"]) / P["A_strand"] / P["n_plane"])) * P["A_strand"] for i in cab_ids}
Eeq = {i: ernst(E[i], T_tar[i], A_cab[i]) for i in cab_ids}
active = set(E)
sel = [3 * idx[n] + 1 for n in deck_ids] + [3 * idx[tow_anchor(t, k)] for t in (0, 1) for k in range(P["n_cab"])]
for it in range(4):
    K, M, Fg = assemble({}, A_cab, Eeq, active)
    u0 = solve_static(K, Fg)
    N0 = np.array([cab_force(E[i], u0, 0.0, A_cab[i], Eeq[i]) for i in cab_ids])
    Ui = [solve_static(K, fx0_vec(E[j])) for j in cab_ids]; Ub = np.column_stack(Ui)
    Bm = np.array([[cab_force(E[i], Ui[jj], 1.0 if i == j else 0.0, A_cab[i], Eeq[i]) for jj, j in enumerate(cab_ids)] for i in cab_ids])
    Ftr = solve(Bm, np.array([T_tar[i] for i in cab_ids]) - N0)
    wu, wf = 1 / 0.010, 1 / 1000.0
    Aa = np.vstack([wu * Ub[sel], wf * Bm]); bb = np.concatenate([-wu * u0[sel], wf * (np.array([T_tar[i] for i in cab_ids]) - N0)])
    Fsol = np.linalg.lstsq(Aa, bb, rcond=None)[0]
    F0 = dict(zip(cab_ids, Fsol)); U_base = u0 + Ub @ Fsol
    T_base = {i: cab_force(E[i], U_base, F0[i], A_cab[i], Eeq[i]) for i in cab_ids}
    Uu, Ic = influence(K, A_cab, Eeq)
    T_LL = {i: lanes_factor() * sum(ll_max(Ic[i])) for i in cab_ids}
    newA = {i: P["n_plane"] * max(19, math.ceil((T_base[i] + T_LL[i]) / (P["sig_lim"] * P["fpu"]) / P["A_strand"] / P["n_plane"])) * P["A_strand"] for i in cab_ids}
    if all(abs(newA[i] - A_cab[i]) < 1e-12 for i in cab_ids): break
    A_cab = newA; Eeq = {i: ernst(E[i], T_base[i], A_cab[i]) for i in cab_ids}
assert min(T_base.values()) > 0, "Co day bi nen"

# ---- kiem toan do vong do hoat tai (TCVN 11823-2 Dieu 2.5.2.6.2: L/800; 3.6.1.3.2: max(xe, 25% xe + lan))
DEFL = {}
for name, x0, Lsp in [("giua nhip chinh", Ltot / 2, P["L_main"]), ("giua nhip bien trai", P["L_side"] / 2, P["L_side"])]:
    y = -Uu[3 * idx[deck_node(x0)] + 1]
    tr, ln = ll_max(y); d = lanes_factor() * max(tr, 0.25 * tr + ln)
    DEFL[name] = dict(vong_mm=1000 * d, gioi_han_mm=1000 * Lsp / 800, dat=bool(d <= Lsp / 800))
CHK = {i: dict(T_DL=T_base[i], T_LL=T_LL[i], sig_DL=T_base[i] / A_cab[i] / P["fpu"], sig_tot=(T_base[i] + T_LL[i]) / A_cab[i] / P["fpu"]) for i in cab_ids}

# ---------------------------------------------------------------- 2) KICH BAN + MODAL
def scenario(name, sc):
    A = dict(A_cab); Ee = dict(Eeq); Fx = dict(F0); act = set(E)
    if sc.get("cut"): act.discard(DMG_CABLE); Fx.pop(DMG_CABLE)
    if sc.get("T"):
        # giam luc cang = tang chieu dai khong ung suat (tut neo): giam FX0 sao cho luc cuoi ~ T*T0
        Tt = sc["T"] * T_base[DMG_CABLE]
        Fx[DMG_CABLE] = F0[DMG_CABLE] - (T_base[DMG_CABLE] - Tt)
        Ee[DMG_CABLE] = ernst(E[DMG_CABLE], Tt, A[DMG_CABLE])     # do vong -> E Ernst giam
    K, M, Fg = assemble(sc, A, Ee, act)
    u = solve_static(K, Fg + sum(Fx[i] * fx0_vec(E[i]) for i in Fx))
    T = {i: cab_force(E[i], u, Fx[i], A[i], Ee[i]) for i in Fx}
    if sc.get("T"):
        Ee[DMG_CABLE] = ernst(E[DMG_CABLE], T[DMG_CABLE], A[DMG_CABLE])
    K, M, _ = assemble(sc, A, Ee, act)
    w2, V = eigh(K[np.ix_(free, free)], M[np.ix_(free, free)], subset_by_index=[0, 11])
    f = np.sqrt(np.abs(w2)) / (2 * np.pi)
    return dict(A=A, E=Ee, FX0=Fx, active=act, u=u, T=T, f=f, V=V)

RES = {n: scenario(n, s) for n, s in SCEN.items()}

def mode_kind(V):
    phi = np.zeros(ndof); phi[free] = V
    deck = [3 * idx[n] for n in range(1001, 1001 + nd + 1)]
    ux = np.abs(phi[deck]).max(); uy = np.abs(phi[[d + 1 for d in deck]]).max()
    tw = np.abs(phi[[3 * idx[n] for n in tow_nodes[0] + tow_nodes[1]]]).max()
    if tw > 1.5 * max(ux, uy): return "thap (uon doc cau)"
    if uy >= ux:
        mid = phi[3 * idx[PT[5]] + 1]; q1 = phi[3 * idx[deck_node(xT1 + 75)] + 1]; q2 = phi[3 * idx[deck_node(xT2 - 75)] + 1]
        return "uon dung doi xung" if q1 * q2 > 0 else "uon dung phan xung"
    return "doc cau (dam + thap)"

# ---------------------------------------------------------------- 3) XUAT TCL
def f6(v): return f"{v:.6g}"

def write_tcl(name, sc, r):
    L = []; a = L.append
    a("# Cau day vang 2 thap 120+300+120 m - mo hinh 2D (X doc cau, Y huong len)")
    a(f"# Kich ban: {name} - {sc['desc']}")
    a("# Sinh tu dong boi gen_cdv.py (so lieu gia dinh - xem THONG_SO_GIA_DINH.md)")
    a("RMJOB BEGIN\n")
    a("RMUNIT BEGIN\n    ANGLE STRUCT DEGREE\n    ANGLE RESULT RAD\n    LENGTH STRUCT M\n    LENGTH CROSS M\n"
      "    REINF LONGITUD CM2\n    REINF SHEAR CM2/M\n    FORCE KN\n    MOMENT KN*M\n    STRESS KN/M2\n"
      "    TEMP CELSIUS\n    TIME SCHEDULE DAY\n    TIME LOAD SECOND\nRMUNIT END\n")
    a("RMSTRUCT BEGIN\n\n# nut")
    for n in sorted(nodes): a(f"    NODE {n} {nodes[n][0]:.3f} {nodes[n][1]:.3f}")
    a("\n# gio tua")
    for n, f in SUP.items():
        v = ["10e9" if f[0] else "0", "10e9" if f[1] else "0", "10e9", "10e9", "10e9", "10e9" if f[2] else "0"]
        a(f"    NOSUP {n} VALUE " + " ".join(v))
    a("\n# phan tu")
    act = r["active"]
    for e in elems:
        if e["id"] in act: a(f"    {e['typ']} {e['id']} {e['n1']} {e['n2']}")
    a("\n# vat lieu (E G AlphaT Gamma)")
    for e in elems:
        if e["id"] not in act: continue
        if e["typ"] == "CABLE": a(f"    CABLE {e['id']} MATVAL {f6(r['E'][e['id']])} {f6(P['G_s'])} 1.17e-5 {P['gam_s']:.3f}")
        else: a(f"    BEAM {e['id']} MATVAL {f6(P['E_c'])} {f6(P['G_c'])} 1.08e-5 {P['gam_c']:.3f}")
    a("\n# mat cat (Ax Ay Az Ix Iy Iz) - Iz: uon trong mat phang")
    for e in elems:
        if e["id"] not in act: continue
        if e["typ"] == "CABLE":
            A = r["A"][e["id"]]; a(f"    CABLE {e['id']} CROSSVAL {f6(A)} 0 0 0 0 0")
        else:
            s = P["deck"] if e["grp"] == "deck" else (P["tower_up"] if e["grp"] == "tup" else P["tower_lo"])
            Iz = props(e, sc, r["A"], r["E"])["I"]
            a(f"    BEAM {e['id']} CROSSVAL {f6(s['A'])} 0 0 {f6(s['Ix'])} {f6(s['Iy'])} {f6(Iz)}")
    a("\nRMSTRUCT END\n\nRMSCHED BEGIN\n")
    a("    RMINFO BEGIN\n        TEXT \"CDV 120+300+120\"\n        TEXT \"" + sc["desc"] + "\"\n"
      "        STRUCTURE Vx Vy Rz\n        ENVDISP\n        ENVFORCE Nx Qy Mz\n        PERMLCTOT \"LC1000\"\n"
      "        G 9.81\n        TOL 1 40 5e-3 5e-3 5e-6 15e-6\n    RMINFO END\n")
    a('    LSET "LSDL"\n        INFO "tinh tai: ban than + phan 2 (QG, phuong -Y)"')
    for e in elems:
        if e["id"] in act: a(f'        ITEM "QG" {e["id"]} {e["id"]} 1 0 0 {-props(e, sc, r["A"], r["E"])["w"]:.4f} 0')
    a("    LSET END\n")
    a('    LSET "LSMAS"\n        INFO "khoi luong (ELMAS = g*m, kN/m) cho phan tich dao dong"')
    for e in elems:
        if e["id"] in act:
            w = props(e, sc, r["A"], r["E"])["w"]; a(f'        ITEM "ELMAS" {e["id"]} {e["id"]} 1 0 {w:.4f} {w:.4f} {w:.4f} 0 0 0')
    a("    LSET END\n")
    a('    LSET "LSFX0"\n        INFO "luc cang ban dau day vang (FX0)"')
    for i in cab_ids:
        if i in act: a(f'        ITEM "FX0" {i} {i} 1 0 {r["FX0"][i]:.3f}')
    a("    LSET END\n")
    a('    LCASE "LCDL" PERMANENT\n        INFO "trang thai tinh tai + cang day"\n'
      '        LSET "LSDL" 1 VAR\n        LSET "LSFX0" 1 VAR\n        LSET "LSMAS" 1 VAR\n    LCASE END\n')
    a('    STAGE "1"\n        INFO "lap dat + tinh tai"')
    for lo, hi in [(1001, 1000 + nd), (2001, 2000 + len(lv) - 1), (3001, 3000 + len(lv) - 1)]:
        a(f"        ELEM ACTIVATE [SERIE {lo} {hi}]")
    for i in cab_ids:
        if i in act: a(f"        ELEM ACTIVATE {i}")
    a('        MODULE Calc "LCDL" "" "" "" "*" 0 "tinh tai + cang day"\n    STAGE END\n')
    a('    STAGE "2"\n        INFO "dao dong rieng"\n'
      '        MODULE Eigen "12" "LCDL" "" "eigen.mod" "eigen.lst" 0 "12 dang dao dong dau"\n    STAGE END\n')
    a("RMSCHED END\n\nRMJOB END")
    open(os.path.join(OUT, f"CDV_{name}.tcl"), "w", encoding="utf-8").write("\n".join(L) + "\n")

for n, s in SCEN.items(): write_tcl(n, s, RES[n])

# ---------------------------------------------------------------- 4) BANG KET QUA
rb = RES["BASE"]
with open(os.path.join(OUT, "day_vang_BASE.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh); w.writerow(["phan_tu", "thap", "phia", "k", "nut_thap", "nut_dam", "L_m", "goc_deg", "n_tao(2 mat)",
                                    "A_m2", "FX0_kN", "T_ly_tuong_kN", "sigma_MPa", "E_Ernst_kNm2", "f1_day_Hz", "T_HL93_IM_kN", "sigDL/fpu", "sig(DL+LL)/fpu", "dat_0.45fpu"])
    for i in cab_ids:
        e = E[i]; Lc, c, s = geom(e); A = rb["A"][i]; T = rb["T"][i]; m = P["gam_s"] * A / G
        side = "bien" if (i - 4001) // 10 in (0, 3) else "chinh"
        w.writerow([i, 1 if i < 4021 else 2, side, (i - 4001) % 10 + 1, e["n1"], e["n2"], f"{Lc:.2f}",
                    f"{math.degrees(math.atan(abs(s / c))):.1f}", round(A / P["A_strand"]), f"{A:.5f}",
                    f"{rb['FX0'][i]:.1f}", f"{T:.1f}", f"{T / A / 1000:.0f}", f"{rb['E'][i]:.4g}",
                    f"{math.sqrt(T / m) / (2 * Lc):.3f}", f"{CHK[i]['T_LL']:.1f}", f"{CHK[i]['sig_DL']:.3f}",
                    f"{CHK[i]['sig_tot']:.3f}", "DAT" if CHK[i]['sig_tot'] <= P['sig_lim'] + 1e-9 else "KHONG"])

with open(os.path.join(OUT, "tan_so_python.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh); w.writerow(["mode"] + list(SCEN) + ["dang_dao_dong(BASE)"])
    for k in range(12):
        w.writerow([k + 1] + [f"{RES[n]['f'][k]:.4f}" for n in SCEN] + [mode_kind(rb["V"][:, k])])

def disp(u, n): return u[3 * idx[n]], u[3 * idx[n] + 1]
summ = dict(
    nut=len(nodes), phan_tu=len(elems), doi_trong_nhip_bien_kN_m=P["CW"], vat_lieu=dict(E_c_MPa=P["E_c"]/1000, G_c_MPa=P["G_c"]/1000, gam_c=P["gam_c"], gc_plain=P["gc_plain"], E_s_MPa=P["E_s"]/1000, gam_s=P["gam_s"]), DC2=P["DC2"], DW=P["DW"], so_lan=P["NL"], he_so_lan_x_so_lan=lanes_factor(), kiem_toan_vong=DEFL, sig_max_DL_LL=max(c["sig_tot"] for c in CHK.values()), sig_max_DL=max(c["sig_DL"] for c in CHK.values()), uy_dam_BASE_mm=[1000*min(U_base[3*idx[n]+1] for n in deck_ids), 1000*max(U_base[3*idx[n]+1] for n in deck_ids)], diem_quan_trac={k: dict(nut=v, x=nodes[v][0], y=nodes[v][1]) for k, v in PT.items()},
    BASE_vong_giua_nhip_mm=1000 * disp(rb["u"], PT[5])[1], BASE_ux_dinh_thap_mm=[1000 * disp(rb["u"], PT[1])[0], 1000 * disp(rb["u"], PT[2])[0]],
    BASE_phan_luc_tong_kN=float(sum(props(e, {}, rb["A"], rb["E"])["w"] * geom(e)[0] for e in elems)),
    T_day_hu_hong={n: (RES[n]["T"].get(DMG_CABLE, 0.0)) for n in SCEN},
    vong_giua_nhip_mm={n: 1000 * disp(RES[n]["u"], PT[5])[1] for n in SCEN},
)
json.dump(summ, open(os.path.join(OUT, "tom_tat_python.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

# in tom tat ngan
print("nut", len(nodes), "phan tu", len(elems), "| tong tinh tai %.0f kN" % summ["BASE_phan_luc_tong_kN"])
print("T day (kN) min/max: %.0f / %.0f | so tao min/max: %d / %d" % (min(T_base.values()), max(T_base.values()),
      min(round(rb['A'][i] / P['A_strand']) for i in cab_ids), max(round(rb['A'][i] / P['A_strand']) for i in cab_ids)))
print("vong giua nhip BASE %.1f mm, ux dinh thap %.1f / %.1f mm" % (summ["BASE_vong_giua_nhip_mm"], *summ["BASE_ux_dinh_thap_mm"]))
print("f (Hz):", "  ".join(n for n in SCEN))
for k in range(6): print(k + 1, "  ".join(f"{RES[n]['f'][k]:.4f}" for n in SCEN), "|", mode_kind(rb["V"][:, k]))

# ---------------------------------------------------------------- 5) DU LIEU CHO BAO CAO (hinh, bieu do)
def full_modes(V):
    Phi = np.zeros((ndof, V.shape[1])); Phi[free, :] = V; return Phi
np.savez_compressed(os.path.join(OUT, "du_lieu_bao_cao.npz"),
    nid=np.array(nid), xy=np.array([nodes[n] for n in nid]),
    el=np.array([[e["id"], idx[e["n1"]], idx[e["n2"]], e["typ"] == "CABLE"] for e in elems]),
    pt=np.array([[k, idx[v]] for k, v in PT.items()]), dmg=DMG_CABLE, scen=np.array(list(SCEN)),
    f=np.array([RES[n]["f"] for n in SCEN]), U=np.array([RES[n]["u"] for n in SCEN]),
    phi_base=full_modes(RES["BASE"]["V"]), phi_cut=full_modes(RES["D3_CUT"]["V"]))
