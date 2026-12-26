# -*- coding: utf-8 -*-
"""
Mo hinh FEM 2D nang cap cho Giai doan 2 (Time-History Analysis).

Ke thua nguyen ven thong so vat lieu, hinh hoc, tiet dien va trang thai can bang
tu `01_MoHinh_RMBridge/gen_cdv.py` (da doi chung voi RM Bridge Enterprise 2025,
sai lech <= 0.34%), KHONG ghi de bat ky file nao trong thu muc Giai doan 1.

Hai nang cap chinh so voi Giai doan 1:
1. Chia nho 4 day vang chu chot (4030 - T2 nhip chinh ngoai cung bi hu hong,
   4020 - day doi xung phia T1, va 2 day ke can 4029, 4019) thanh `n_seg = 8`
   phan tu con co ke ma tran do cung hinh hoc Kg(T) do luc cang day -> sinh
   duoc dao dong ngang cuc bo cua day (f1_4030 ~ 0.895 Hz).
2. Thiet ke 10 kenh cam bien deu co bac tu do hoat dong (khong bi khoa uy=0):
   - ax dinh thap T1, T2
   - ay giua nhip, 1/4 nhip chinh, 3/4 nhip chinh
   - ax goi dam T1, T2 va mo A2
   - a_perp (dao dong ngang cuc bo) tai giua day 4030 (T2) va day 4020 (T1)

Don vi: m, kN, kN/m2, t (khoi luong), s.
"""
import math
import json
import os
import numpy as np
from scipy.linalg import eigh, solve
from scipy.sparse import csc_matrix

G = 9.81
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- THONG SO (dong bo 100% voi gen_cdv.py)
def make_params():
    P = dict(
        L_side=120.0, L_main=300.0,
        dx=3.0,
        y_base=-40.0, y_top=80.0,
        n_cab=10,
        y_anc0=55.0, dy_anc=2.5,
        a_main0=30.0, da_main=12.0,
        a_side0=30.0, da_side=9.0,
        fc=50.0, K1=1.0, nu_c=0.2,
        deck=dict(A=12.0, Ix=14.0, Iy=440.0, Iz=8.0),
        w_road=22.5,
        t_DW=0.075, gam_DW=2250 * G / 1000.0,
        DC2=25.0,
        tower_up=dict(A=26.9, Ix=150.0, Iy=200.0, Iz=110.0),
        tower_lo=dict(A=30.1, Ix=200.0, Iy=300.0, Iz=166.0),
        E_s=1.97e8, G_s=7.6e7,
        gam_s=7850 * G / 1000.0 * 1.15,
        A_strand=1.40e-4, fpu=1.86e6, n_plane=2, sig_lim=0.45,
        truck=[(35.0, 0.0), (145.0, 4.3), (145.0, 8.6)],
        tandem=[(110.0, 0.0), (110.0, 1.2)],
        q_lane=9.3, IM=0.33,
        m_pres={1: 1.2, 2: 1.0, 3: 0.85},
    )
    P["gc_plain"] = 2240 + 2.29 * P["fc"]
    P["gam_c"] = (P["gc_plain"] + 80.0) * G / 1000.0
    P["E_c"] = 0.043 * P["K1"] * P["gc_plain"] ** 1.5 * math.sqrt(P["fc"]) * 1000.0
    P["G_c"] = P["E_c"] / (2.0 * (1.0 + P["nu_c"]))
    P["DW"] = P["t_DW"] * P["w_road"] * P["gam_DW"]
    P["SDL"] = P["DC2"] + P["DW"]
    P["NL"] = int(P["w_road"] // 3.5)
    return P


DMG_CABLE = 4030
REF_CABLE = 4020
SUBDIV_CABLES = (4019, 4020, 4029, 4030)   # cap day doi xung T1/T2 nhip chinh ngoai cung
N_CAB_SEG = 8                              # 8 phan tu con/day (sai so f1 < 0.6%)

SCENARIOS = {
    "BASE":    dict(desc="Ly tuong (baseline)"),
    "D1_T10":  dict(desc="Nhe: giam 10% luc cang day 4030 (thap 2)", T=0.90),
    "D1_T20":  dict(desc="Nhe: giam 20% luc cang day 4030 (thap 2)", T=0.80),
    "D2_T45":  dict(desc="Trung binh: giam 45% luc cang day 4030 (thap 2)", T=0.55),
    "D2_EI25": dict(desc="Trung binh: giam 25% EI dam giua nhip (270 +/- 6 m)", EI=0.75),
    "D3_CUT":  dict(desc="Nang: dut hoan toan day 4030 (thap 2)", cut=True),
}


def _t_mat(c, s):
    R = np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])
    T = np.zeros((6, 6))
    T[:3, :3] = R
    T[3:, 3:] = R
    return T


class BridgeModelV2:
    """Mo hinh cau day vang 2D da nang cap cho phan tich Time-History."""

    def __init__(self, n_cab_seg=N_CAB_SEG, subdiv_cables=SUBDIV_CABLES):
        self.P = make_params()
        self.n_cab_seg = n_cab_seg
        self.subdiv_cables = tuple(subdiv_cables)
        self._build_coarse_geometry()
        self._solve_baseline_equilibrium()
        self._build_fine_geometry()
        self._define_sensors()

    # ------------------------------------------------------------ 1) Hinh hoc goc (y het Giai doan 1)
    def _build_coarse_geometry(self):
        P = self.P
        self.xT1 = P["L_side"]
        self.xT2 = P["L_side"] + P["L_main"]
        self.Ltot = 2.0 * P["L_side"] + P["L_main"]
        self.nd = int(round(self.Ltot / P["dx"]))

        self.nodes_c = {}
        for i in range(self.nd + 1):
            self.nodes_c[1001 + i] = (i * P["dx"], 0.0)
        self.deck_node = lambda x: 1001 + int(round(x / P["dx"]))
        self.deck_ids = list(range(1001, 1001 + self.nd + 1))

        anc_y = [P["y_anc0"] + k * P["dy_anc"] for k in range(P["n_cab"])]
        lv = [-40, -30, -20, -10, 0, 10, 20, 30, 40, 50] + anc_y + [P["y_top"]]
        self.lv = lv
        self.tow_nodes = {}
        for t, (base, xT) in enumerate([(2001, self.xT1), (3001, self.xT2)]):
            ids = []
            for j, y in enumerate(lv):
                self.nodes_c[base + j] = (xT, float(y))
                ids.append(base + j)
            self.tow_nodes[t] = ids

        self.elems_c = []
        for i in range(self.nd):
            self.elems_c.append(dict(id=1001 + i, typ="BEAM", n1=1001 + i, n2=1002 + i, grp="deck"))
        for t, base in [(0, 2001), (1, 3001)]:
            ids = self.tow_nodes[t]
            for j in range(len(ids) - 1):
                grp = "tlo" if lv[j + 1] <= 0 else "tup"
                self.elems_c.append(dict(id=base + j, typ="BEAM", n1=ids[j], n2=ids[j + 1], grp=grp))
        for k in range(P["n_cab"]):
            a_m = P["a_main0"] + k * P["da_main"]
            a_s = P["a_side0"] + k * P["da_side"]
            for eid, t, xd in [
                (4001 + k, 0, self.xT1 - a_s),
                (4011 + k, 0, self.xT1 + a_m),
                (4021 + k, 1, self.xT2 - a_m),
                (4031 + k, 1, self.xT2 + a_s),
            ]:
                n_tow = self.tow_nodes[t][lv.index(anc_y[k])]
                self.elems_c.append(dict(id=eid, typ="CABLE", n1=n_tow, n2=self.deck_node(xd), grp="cab"))
        self.elems_c.sort(key=lambda e: e["id"])
        self.E_c_map = {e["id"]: e for e in self.elems_c}
        self.cab_ids = sorted(e["id"] for e in self.elems_c if e["typ"] == "CABLE")

        self.PT = {
            1: self.tow_nodes[0][-1],
            2: self.tow_nodes[1][-1],
            3: self.deck_node(self.xT1),
            4: self.deck_node(self.xT2),
            5: self.deck_node(self.Ltot / 2.0),
            6: self.deck_node(0.0),
            7: self.deck_node(self.Ltot),
        }
        self.SUP = {
            self.tow_nodes[0][0]: (1, 1, 1),
            self.tow_nodes[1][0]: (1, 1, 1),
            self.PT[6]: (1, 1, 0),
            self.PT[7]: (0, 1, 0),
            self.PT[3]: (0, 1, 0),
            self.PT[4]: (0, 1, 0),
        }
        self.nid_c = sorted(self.nodes_c)
        self.idx_c = {n: i for i, n in enumerate(self.nid_c)}
        self.ndof_c = 3 * len(self.nid_c)
        self.fixed_c = [3 * self.idx_c[n] + d for n, f in self.SUP.items() for d in range(3) if f[d]]
        self.free_c = np.setdiff1d(np.arange(self.ndof_c), self.fixed_c)

    def _geom_c(self, e):
        (x1, y1), (x2, y2) = self.nodes_c[e["n1"]], self.nodes_c[e["n2"]]
        L = math.hypot(x2 - x1, y2 - y1)
        return L, (x2 - x1) / L, (y2 - y1) / L

    def _dofs_c(self, e):
        a, b = 3 * self.idx_c[e["n1"]], 3 * self.idx_c[e["n2"]]
        return [a, a + 1, a + 2, b, b + 1, b + 2]

    def _ernst(self, e, T, A):
        L, c, _ = self._geom_c(e)
        Lh = L * abs(c)
        w = self.P["gam_s"] * A
        return self.P["E_s"] / (1.0 + (w * Lh) ** 2 * self.P["E_s"] * A / (12.0 * T ** 3))

    def _props_c(self, e, sc, A_cab, Eeq):
        P = self.P
        if e["typ"] == "CABLE":
            return dict(E=Eeq[e["id"]], A=A_cab[e["id"]], I=0.0, w=P["gam_s"] * A_cab[e["id"]])
        s = P["deck"] if e["grp"] == "deck" else (P["tower_up"] if e["grp"] == "tup" else P["tower_lo"])
        I = s["Iz"]
        if e["grp"] == "deck" and sc.get("EI") and abs(self.nodes_c[e["n1"]][0] + P["dx"] / 2.0 - self.Ltot / 2.0) <= 6.0:
            I *= sc["EI"]
        w = P["gam_c"] * s["A"] + (P["SDL"] if e["grp"] == "deck" else 0.0)
        xm = 0.5 * (self.nodes_c[e["n1"]][0] + self.nodes_c[e["n2"]][0])
        if e["grp"] == "deck" and (xm < self.xT1 - P["a_side0"] + P["da_side"] / 2.0 or xm > self.xT2 + P["a_side0"] - P["da_side"] / 2.0):
            w += P.get("CW", 0.0)
        return dict(E=P["E_c"], A=s["A"], I=I, w=w)

    def _assemble_c(self, sc, A_cab, Eeq, active):
        K = np.zeros((self.ndof_c, self.ndof_c))
        M = np.zeros((self.ndof_c, self.ndof_c))
        F = np.zeros(self.ndof_c)
        for e in self.elems_c:
            if e["id"] not in active:
                continue
            L, c, s = self._geom_c(e)
            p = self._props_c(e, sc, A_cab, Eeq)
            d = self._dofs_c(e)
            T = _t_mat(c, s)
            EA, EI = p["E"] * p["A"] / L, p["E"] * p["I"]
            k = np.zeros((6, 6))
            k[0, 0] = k[3, 3] = EA
            k[0, 3] = k[3, 0] = -EA
            if e["typ"] == "BEAM":
                a, b, cc = 12 * EI / L ** 3, 6 * EI / L ** 2, EI / L
                k[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = [
                    [a, b, -a, b],
                    [b, 4 * cc, -b, 2 * cc],
                    [-a, -b, a, -b],
                    [b, 2 * cc, -b, 4 * cc],
                ]
            K[np.ix_(d, d)] += T.T @ k @ T
            m = p["w"] / G * L
            if e["typ"] == "BEAM":
                ml = m / 420.0 * np.array([
                    [140, 0, 0, 70, 0, 0],
                    [0, 156, 22 * L, 0, 54, -13 * L],
                    [0, 22 * L, 4 * L * L, 0, 13 * L, -3 * L * L],
                    [70, 0, 0, 140, 0, 0],
                    [0, 54, 13 * L, 0, 156, -22 * L],
                    [0, -13 * L, -3 * L * L, 0, -22 * L, 4 * L * L],
                ])
                M[np.ix_(d, d)] += T.T @ ml @ T
            else:
                for q in (0, 1, 3, 4):
                    M[d[q], d[q]] += m / 2.0
            W = p["w"] * L
            F[d[1]] -= W / 2.0
            F[d[4]] -= W / 2.0
            if e["typ"] == "BEAM" and abs(s) < 1e-9:
                F[d[2]] -= p["w"] * L * L / 12.0
                F[d[5]] += p["w"] * L * L / 12.0
        return K, M, F

    def _fx0_vec_c(self, e, F0=1.0):
        _, c, s = self._geom_c(e)
        d = self._dofs_c(e)
        f = np.zeros(self.ndof_c)
        f[d[0]] += F0 * c
        f[d[1]] += F0 * s
        f[d[3]] -= F0 * c
        f[d[4]] -= F0 * s
        return f

    def _solve_static_c(self, K, F):
        u = np.zeros(self.ndof_c)
        u[self.free_c] = solve(K[np.ix_(self.free_c, self.free_c)], F[self.free_c], assume_a="sym")
        return u

    def _cab_force_c(self, e, u, F0, A, Ecab):
        L, c, s = self._geom_c(e)
        d = self._dofs_c(e)
        return F0 + Ecab * A / L * (c * (u[d[3]] - u[d[0]]) + s * (u[d[4]] - u[d[1]]))

    def _ll_max(self, y):
        P = self.P
        xd = np.array([self.nodes_c[n][0] for n in self.deck_ids])
        lane = P["q_lane"] * np.trapezoid(np.clip(y, 0, None), xd)
        best = 0.0
        for veh in (P["truck"], P["tandem"]):
            span = max(o for _, o in veh)
            for p in np.arange(0, xd[-1] - span + 1e-9, 0.25):
                for sg in (1, -1):
                    xs = [p + (o if sg > 0 else span - o) for _, o in veh]
                    best = max(best, sum(w * np.interp(x, xd, y) for (w, _), x in zip(veh, xs)))
        return best * (1.0 + P["IM"]), lane

    def _lanes_factor(self):
        return max(n * self.P["m_pres"].get(n, 0.65) for n in range(1, self.P["NL"] + 1))

    def _solve_baseline_equilibrium(self):
        P = self.P
        w_deck = P["gam_c"] * P["deck"]["A"] + P["SDL"]
        trib = [P["a_main0"] / 2 + P["da_main"] / 2] + [P["da_main"]] * (P["n_cab"] - 2) + [
            P["da_main"] / 2 + (P["L_main"] / 2 - P["a_main0"] - (P["n_cab"] - 1) * P["da_main"])
        ]
        Rm = {self.E_c_map[i0 + k]["n2"]: w_deck * trib[k] for i0 in (4011, 4021) for k in range(P["n_cab"])}
        T_tar = {}
        for im, is_ in [(4011, 4001), (4021, 4031)]:
            for k in range(P["n_cab"]):
                em, es = self.E_c_map[im + k], self.E_c_map[is_ + k]
                _, cm, sm = self._geom_c(em)
                _, cs, ss = self._geom_c(es)
                Tm = Rm[em["n2"]] / abs(sm)
                T_tar[em["id"]] = Tm
                T_tar[es["id"]] = Tm * abs(cm) / abs(cs)
        V_side = sum(T_tar[i] * abs(self._geom_c(self.E_c_map[i])[2]) for i in range(4001, 4011))
        P["CW"] = max(0.0, (V_side - w_deck * (P["L_side"] - P["a_side0"] + P["da_side"] / 2)) / (P["L_side"] - P["a_side0"] + P["da_side"] / 2))

        A_cab = {
            i: P["n_plane"] * max(19, math.ceil(T_tar[i] / (0.40 * P["fpu"]) / P["A_strand"] / P["n_plane"])) * P["A_strand"]
            for i in self.cab_ids
        }
        Eeq = {i: self._ernst(self.E_c_map[i], T_tar[i], A_cab[i]) for i in self.cab_ids}
        active = set(self.E_c_map)
        anc_y = [P["y_anc0"] + k * P["dy_anc"] for k in range(P["n_cab"])]
        sel = [3 * self.idx_c[n] + 1 for n in self.deck_ids] + [
            3 * self.idx_c[self.tow_nodes[t][self.lv.index(anc_y[k])]]
            for t in (0, 1)
            for k in range(P["n_cab"])
        ]

        for _ in range(4):
            K, _, Fg = self._assemble_c({}, A_cab, Eeq, active)
            u0 = self._solve_static_c(K, Fg)
            N0 = np.array([self._cab_force_c(self.E_c_map[i], u0, 0.0, A_cab[i], Eeq[i]) for i in self.cab_ids])
            Ui = [self._solve_static_c(K, self._fx0_vec_c(self.E_c_map[j])) for j in self.cab_ids]
            Ub = np.column_stack(Ui)
            Bm = np.array([
                [self._cab_force_c(self.E_c_map[i], Ui[jj], 1.0 if i == j else 0.0, A_cab[i], Eeq[i]) for jj, j in enumerate(self.cab_ids)]
                for i in self.cab_ids
            ])
            wu, wf = 1.0 / 0.010, 1.0 / 1000.0
            Aa = np.vstack([wu * Ub[sel], wf * Bm])
            bb = np.concatenate([-wu * u0[sel], wf * (np.array([T_tar[i] for i in self.cab_ids]) - N0)])
            Fsol = np.linalg.lstsq(Aa, bb, rcond=None)[0]
            F0 = dict(zip(self.cab_ids, Fsol))
            U_base = u0 + Ub @ Fsol
            T_base = {i: self._cab_force_c(self.E_c_map[i], U_base, F0[i], A_cab[i], Eeq[i]) for i in self.cab_ids}

            Fu = np.zeros((self.ndof_c, len(self.deck_ids)))
            for j, n in enumerate(self.deck_ids):
                Fu[3 * self.idx_c[n] + 1, j] = -1.0
            Uu = np.zeros((self.ndof_c, len(self.deck_ids)))
            Uu[self.free_c] = solve(K[np.ix_(self.free_c, self.free_c)], Fu[self.free_c], assume_a="sym")
            Ic = {i: np.array([self._cab_force_c(self.E_c_map[i], Uu[:, j], 0.0, A_cab[i], Eeq[i]) for j in range(len(self.deck_ids))]) for i in self.cab_ids}
            T_LL = {i: self._lanes_factor() * sum(self._ll_max(Ic[i])) for i in self.cab_ids}
            newA = {
                i: P["n_plane"] * max(19, math.ceil((T_base[i] + T_LL[i]) / (P["sig_lim"] * P["fpu"]) / P["A_strand"] / P["n_plane"])) * P["A_strand"]
                for i in self.cab_ids
            }
            if all(abs(newA[i] - A_cab[i]) < 1e-12 for i in self.cab_ids):
                break
            A_cab = newA
            Eeq = {i: self._ernst(self.E_c_map[i], T_base[i], A_cab[i]) for i in self.cab_ids}

        self.A_cab = A_cab
        self.Eeq_base = Eeq
        self.F0_base = F0
        self.T_base = T_base
        self.U_base_c = U_base

        # Tinh truoc luc cang tinh cho tung kich ban de cap nhat Kg(T) chinh xac
        self.scen_state = {}
        for name, sc in SCENARIOS.items():
            A = dict(A_cab)
            Ee = dict(Eeq)
            Fx = dict(F0)
            act = set(self.E_c_map)
            if sc.get("cut"):
                act.discard(DMG_CABLE)
                Fx.pop(DMG_CABLE)
            if sc.get("T"):
                Tt = sc["T"] * T_base[DMG_CABLE]
                Fx[DMG_CABLE] = F0[DMG_CABLE] - (T_base[DMG_CABLE] - Tt)
                Ee[DMG_CABLE] = self._ernst(self.E_c_map[DMG_CABLE], Tt, A[DMG_CABLE])
            K, M, Fg = self._assemble_c(sc, A, Ee, act)
            u = self._solve_static_c(K, Fg + sum(Fx[i] * self._fx0_vec_c(self.E_c_map[i]) for i in Fx))
            T = {i: self._cab_force_c(self.E_c_map[i], u, Fx[i], A[i], Ee[i]) for i in Fx}
            if sc.get("T"):
                Ee[DMG_CABLE] = self._ernst(self.E_c_map[DMG_CABLE], T[DMG_CABLE], A[DMG_CABLE])
            self.scen_state[name] = dict(A=A, E=Ee, FX0=Fx, active=act, T=T, u_static=u)

    # ------------------------------------------------------------ 2) Hinh hoc nang cap (co nut giua day)
    def _build_fine_geometry(self):
        self.nodes = dict(self.nodes_c)
        self.elems = []
        self.cab_mid_node = {}      # cab_id -> node_id tai giua day
        self.cab_angles = {}        # cab_id -> (cos, sin) huong doc day (thap -> dam)
        self.cab_total_L = {}
        self.cab_sub_nodes = {}     # cab_id -> list cac nut noi bo

        next_nid = 50001
        for e in self.elems_c:
            if e["typ"] == "CABLE":
                L, c, s = self._geom_c(e)
                self.cab_angles[e["id"]] = (c, s)
                self.cab_total_L[e["id"]] = L
            if e["id"] in self.subdiv_cables:
                (x1, y1), (x2, y2) = self.nodes_c[e["n1"]], self.nodes_c[e["n2"]]
                chain = [e["n1"]]
                internal = []
                for j in range(1, self.n_cab_seg):
                    t = j / self.n_cab_seg
                    nid = next_nid
                    next_nid += 1
                    self.nodes[nid] = (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
                    chain.append(nid)
                    internal.append(nid)
                chain.append(e["n2"])
                self.cab_sub_nodes[e["id"]] = internal
                # nut giua day (n_cab_seg chan -> chinh giua)
                self.cab_mid_node[e["id"]] = chain[self.n_cab_seg // 2]
                for j in range(self.n_cab_seg):
                    self.elems.append(dict(
                        id=e["id"] * 100 + j + 1,
                        parent=e["id"],
                        typ="CABLE_SEG",
                        n1=chain[j],
                        n2=chain[j + 1],
                        grp="cab_sub",
                    ))
            else:
                ec = dict(e)
                ec["parent"] = e["id"]
                self.elems.append(ec)

        self.nid = sorted(self.nodes)
        self.idx = {n: i for i, n in enumerate(self.nid)}
        self.ndof = 3 * len(self.nid)

        fixed = set()
        for n, f in self.SUP.items():
            for d in range(3):
                if f[d]:
                    fixed.add(3 * self.idx[n] + d)
        # Khoa bac tu do xoay rz cua nut noi bo tren day (tranh ma tran suy bien)
        for internal in self.cab_sub_nodes.values():
            for n in internal:
                fixed.add(3 * self.idx[n] + 2)
        self.fixed = np.array(sorted(fixed), dtype=int)
        self.free = np.setdiff1d(np.arange(self.ndof), self.fixed)
        self.free_pos = {d: i for i, d in enumerate(self.free)}

        # Chi so cac nut dam de dat tai xe di dong
        self.deck_x = np.array([self.nodes[n][0] for n in self.deck_ids])
        self.deck_uy_dofs = np.array([3 * self.idx[n] + 1 for n in self.deck_ids], dtype=int)
        self.deck_rz_dofs = np.array([3 * self.idx[n] + 2 for n in self.deck_ids], dtype=int)

    def _geom(self, e):
        (x1, y1), (x2, y2) = self.nodes[e["n1"]], self.nodes[e["n2"]]
        L = math.hypot(x2 - x1, y2 - y1)
        return L, (x2 - x1) / L, (y2 - y1) / L

    def _dofs(self, e):
        a, b = 3 * self.idx[e["n1"]], 3 * self.idx[e["n2"]]
        return [a, a + 1, a + 2, b, b + 1, b + 2]

    def assemble_system(self, scen_name, Ec_scale=1.0, T_delta_frac=0.0, include_cut_internal_dofs=False):
        """
        Lap ghep ma tran K, M (full ndof x ndof) cho kich ban va bien thien nhiet do.
        - Ec_scale: he so dieu chinh mo dun be tong E_c do nhiet do (vd 0.985 .. 1.015).
        - T_delta_frac: bien thien tuong doi luc cang day do nhiet do (vd -0.008 .. +0.008).
        Tra ve (K_ff, M_ff, active_free, info).
        """
        sc = SCENARIOS[scen_name]
        st = self.scen_state[scen_name]
        A_cab = st["A"]
        Eeq = st["E"]
        T_map = st["T"]
        act_parents = st["active"]
        P = self.P
        Ec = P["E_c"] * Ec_scale

        K = np.zeros((self.ndof, self.ndof))
        M = np.zeros((self.ndof, self.ndof))
        T_eff_map = {}

        for e in self.elems:
            pid = e["parent"]
            if pid not in act_parents:
                continue
            L, c, s = self._geom(e)
            d = self._dofs(e)
            Trot = _t_mat(c, s)

            if e["typ"] in ("CABLE", "CABLE_SEG"):
                A = A_cab[pid]
                Ecable = Eeq[pid]
                Tc = max(1.0, T_map[pid] * (1.0 + T_delta_frac))
                T_eff_map[pid] = Tc
                EA = Ecable * A / L
                k = np.zeros((6, 6))
                k[0, 0] = k[3, 3] = EA
                k[0, 3] = k[3, 0] = -EA

                m = P["gam_s"] * A / G * L
                if e["typ"] == "CABLE_SEG":
                    # Do cung hinh hoc ngang do luc cang day (taut string): Kg = (T/L)*[[1,-1],[-1,1]]
                    kg = Tc / L
                    k[1, 1] = k[4, 4] = kg
                    k[1, 4] = k[4, 1] = -kg
                    # Ma tran khoi luong nhat quan cho chuyen vi doc va ngang day
                    ml = np.zeros((6, 6))
                    m1, m2 = m / 3.0, m / 6.0
                    ml[0, 0] = ml[3, 3] = m1
                    ml[0, 3] = ml[3, 0] = m2
                    ml[1, 1] = ml[4, 4] = m1
                    ml[1, 4] = ml[4, 1] = m2
                    K[np.ix_(d, d)] += Trot.T @ k @ Trot
                    M[np.ix_(d, d)] += Trot.T @ ml @ Trot
                else:
                    K[np.ix_(d, d)] += Trot.T @ k @ Trot
                    for q in (0, 1, 3, 4):
                        M[d[q], d[q]] += m / 2.0
            else:
                sec = P["deck"] if e["grp"] == "deck" else (P["tower_up"] if e["grp"] == "tup" else P["tower_lo"])
                I = sec["Iz"]
                if e["grp"] == "deck" and sc.get("EI") and abs(self.nodes[e["n1"]][0] + P["dx"] / 2.0 - self.Ltot / 2.0) <= 6.0:
                    I *= sc["EI"]
                w = P["gam_c"] * sec["A"] + (P["SDL"] if e["grp"] == "deck" else 0.0)
                xm = 0.5 * (self.nodes[e["n1"]][0] + self.nodes[e["n2"]][0])
                if e["grp"] == "deck" and (xm < self.xT1 - P["a_side0"] + P["da_side"] / 2.0 or xm > self.xT2 + P["a_side0"] - P["da_side"] / 2.0):
                    w += P.get("CW", 0.0)
                EA, EI = Ec * sec["A"] / L, Ec * I
                k = np.zeros((6, 6))
                k[0, 0] = k[3, 3] = EA
                k[0, 3] = k[3, 0] = -EA
                a, b, cc = 12 * EI / L ** 3, 6 * EI / L ** 2, EI / L
                k[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = [
                    [a, b, -a, b],
                    [b, 4 * cc, -b, 2 * cc],
                    [-a, -b, a, -b],
                    [b, 2 * cc, -b, 4 * cc],
                ]
                K[np.ix_(d, d)] += Trot.T @ k @ Trot
                m = w / G * L
                ml = m / 420.0 * np.array([
                    [140, 0, 0, 70, 0, 0],
                    [0, 156, 22 * L, 0, 54, -13 * L],
                    [0, 22 * L, 4 * L * L, 0, 13 * L, -3 * L * L],
                    [70, 0, 0, 140, 0, 0],
                    [0, 54, 13 * L, 0, 156, -22 * L],
                    [0, -13 * L, -3 * L * L, 0, -22 * L, 4 * L * L],
                ])
                M[np.ix_(d, d)] += Trot.T @ ml @ Trot

        # Neu day 4030 bi cat (D3_CUT), cac nut noi bo cua 4030 khong con noi vao he -> loai khoi free DOFs
        cut_internal = set()
        if sc.get("cut") and not include_cut_internal_dofs and DMG_CABLE in self.cab_sub_nodes:
            for n in self.cab_sub_nodes[DMG_CABLE]:
                cut_internal.add(3 * self.idx[n])
                cut_internal.add(3 * self.idx[n] + 1)

        if cut_internal:
            act_free = np.array([d for d in self.free if d not in cut_internal], dtype=int)
        else:
            act_free = self.free

        K_ff = K[np.ix_(act_free, act_free)]
        M_ff = M[np.ix_(act_free, act_free)]
        info = dict(scen=scen_name, Ec_scale=Ec_scale, T_delta_frac=T_delta_frac, T_map=T_eff_map, cut_internal=sorted(cut_internal))
        return K_ff, M_ff, act_free, info

    def rayleigh_damping(self, K_ff, M_ff, zeta=0.015, f1=0.268, f2=2.50):
        """Can Rayleigh C = alpha*M + beta*K dat ty le can zeta tai f1 va f2."""
        w1 = 2.0 * math.pi * f1
        w2 = 2.0 * math.pi * f2
        alpha = 2.0 * zeta * w1 * w2 / (w1 + w2)
        beta = 2.0 * zeta / (w1 + w2)
        C_ff = alpha * M_ff + beta * K_ff
        return C_ff, alpha, beta

    def cable_f1_analytical(self, scen_name, cab_id=DMG_CABLE, T_delta_frac=0.0):
        st = self.scen_state[scen_name]
        if cab_id not in st["T"]:
            return 0.0
        T = st["T"][cab_id] * (1.0 + T_delta_frac)
        A = st["A"][cab_id]
        m = self.P["gam_s"] * A / G
        L = self.cab_total_L[cab_id]
        return math.sqrt(T / m) / (2.0 * L)

    # ------------------------------------------------------------ 3) Bo 10 kenh cam bien hoat dong
    def _define_sensors(self):
        self.sensors = [
            dict(name="ax_T1_top",   node=self.PT[1],                     dof="ux",   desc="Gia toc doc cau dinh thap T1 (x=120, y=80 m)"),
            dict(name="ax_T2_top",   node=self.PT[2],                     dof="ux",   desc="Gia toc doc cau dinh thap T2 (x=420, y=80 m)"),
            dict(name="ay_main_1q",  node=self.deck_node(self.xT1 + 75),  dof="uy",   desc="Gia toc dung 1/4 nhip chinh (x=195 m, nut 1066)"),
            dict(name="ay_main_mid", node=self.PT[5],                     dof="uy",   desc="Gia toc dung giua nhip chinh (x=270 m, nut 1091)"),
            dict(name="ay_main_3q",  node=self.deck_node(self.xT2 - 75),  dof="uy",   desc="Gia toc dung 3/4 nhip chinh (x=345 m, nut 1116)"),
            dict(name="ax_T1_bear",  node=self.PT[3],                     dof="ux",   desc="Gia toc doc cau goi dam T1 (x=120 m, nut 1041)"),
            dict(name="ax_T2_bear",  node=self.PT[4],                     dof="ux",   desc="Gia toc doc cau goi dam T2 (x=420 m, nut 1141)"),
            dict(name="ax_A2_bear",  node=self.PT[7],                     dof="ux",   desc="Gia toc doc cau goi mo A2 (x=540 m, nut 1181)"),
            dict(name="at_cab_4030", node=self.cab_mid_node[DMG_CABLE],   dof="perp", cab_id=DMG_CABLE, desc="Gia toc ngang cuc bo giua day 4030 (T2 - hu hong)"),
            dict(name="at_cab_4020", node=self.cab_mid_node[REF_CABLE],   dof="perp", cab_id=REF_CABLE, desc="Gia toc ngang cuc bo giua day 4020 (T1 - doi xung)"),
        ]
        self.sensor_names = [s["name"] for s in self.sensors]

    def build_sensor_matrix(self, act_free):
        """Ma tran S (n_sensors x len(act_free)) chieu vector gia toc full a_free -> a_sensors (m/s2)."""
        pos = {int(d): i for i, d in enumerate(act_free)}
        S = np.zeros((len(self.sensors), len(act_free)))
        for r, sen in enumerate(self.sensors):
            base = 3 * self.idx[sen["node"]]
            if sen["dof"] == "ux":
                if base in pos:
                    S[r, pos[base]] = 1.0
            elif sen["dof"] == "uy":
                if base + 1 in pos:
                    S[r, pos[base + 1]] = 1.0
            elif sen["dof"] == "perp":
                c, s = self.cab_angles[sen["cab_id"]]
                # Phuong vuong goc truc day: (-sin, cos)
                if base in pos:
                    S[r, pos[base]] = -s
                if base + 1 in pos:
                    S[r, pos[base + 1]] = c
        return S

    def export_sensor_layout(self, path=None):
        out = []
        for s in self.sensors:
            x, y = self.nodes[s["node"]]
            out.append(dict(name=s["name"], node=int(s["node"]), x_m=round(x, 3), y_m=round(y, 3), dof=s["dof"], desc=s["desc"]))
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(out, fh, ensure_ascii=False, indent=2)
        return out

    def modal_check(self, n_modes=24):
        """Kiem tra tan so rieng toan cuc + tan so rieng cuc bo cua day 4030 & 4020."""
        results = {}
        for name in SCENARIOS:
            K_ff, M_ff, act_free, _ = self.assemble_system(name)
            w2, V = eigh(K_ff, M_ff, subset_by_index=[0, n_modes - 1])
            freqs = np.sqrt(np.maximum(w2, 0.0)) / (2.0 * np.pi)
            S = self.build_sensor_matrix(act_free)
            # Xac dinh mode co nang luong lon nhat tren kenh at_cab_4030 va at_cab_4020
            amp = np.abs(S @ V)
            row_4030 = self.sensor_names.index("at_cab_4030")
            row_4020 = self.sensor_names.index("at_cab_4020")
            # Tinh ty le dong nang cua rieng cac nut noi bo day (chi > 0.25 voi mode cuc bo cua day)
            pos_map = {int(d): i for i, d in enumerate(act_free)}
            diag_M = np.diag(M_ff)

            def _find_local_cable_mode(cab_id):
                if name == "D3_CUT" and cab_id == DMG_CABLE:
                    return -1
                d_int = []
                for n in self.cab_sub_nodes[cab_id]:
                    for off in (0, 1):
                        d = 3 * self.idx[n] + off
                        if d in pos_map:
                            d_int.append(pos_map[d])
                if not d_int:
                    return -1
                d_int = np.array(d_int, dtype=int)
                # eigh voi M_ff tra ve V da chuan hoa M (V^T M V = I)
                ke_frac = (V[d_int, :] ** 2 * diag_M[d_int, None]).sum(axis=0)
                cand = np.where(ke_frac > 0.25)[0]
                return int(cand[0]) if len(cand) > 0 else int(np.argmax(ke_frac))

            idx_4030 = _find_local_cable_mode(DMG_CABLE)
            idx_4020 = _find_local_cable_mode(REF_CABLE)
            f_cab_4030_fem = float(freqs[idx_4030]) if idx_4030 >= 0 else 0.0
            f_cab_4020_fem = float(freqs[idx_4020])
            f_cab_4030_ana = self.cable_f1_analytical(name, DMG_CABLE)
            f_cab_4020_ana = self.cable_f1_analytical(name, REF_CABLE)
            results[name] = dict(
                freqs=freqs.tolist(),
                T_4030_kN=float(self.scen_state[name]["T"].get(DMG_CABLE, 0.0)),
                T_4020_kN=float(self.scen_state[name]["T"].get(REF_CABLE, 0.0)),
                f1_4030_ana=f_cab_4030_ana,
                f1_4030_fem=f_cab_4030_fem,
                err_4030_pct=(100.0 * (f_cab_4030_fem - f_cab_4030_ana) / f_cab_4030_ana) if f_cab_4030_ana > 0 else 0.0,
                f1_4020_ana=f_cab_4020_ana,
                f1_4020_fem=f_cab_4020_fem,
                err_4020_pct=100.0 * (f_cab_4020_fem - f_cab_4020_ana) / f_cab_4020_ana,
            )
        return results


if __name__ == "__main__":
    m = BridgeModelV2()
    print(f"Nodes: {len(m.nodes)} (coarse {len(m.nodes_c)}), Elements: {len(m.elems)}, Free DOFs: {len(m.free)}")
    res = m.modal_check(24)
    print("\n--- Kiem tra tan so cuc bo day 4030 (da chia 8 phan tu + Kg(T)) ---")
    print(f"{'Kich ban':<10} {'T_4030(kN)':>11} {'f1_ana(Hz)':>11} {'f1_fem(Hz)':>11} {'Sai lech':>10} {'f1_4020_fem':>12}")
    for name, r in res.items():
        print(f"{name:<10} {r['T_4030_kN']:>11.1f} {r['f1_4030_ana']:>11.4f} {r['f1_4030_fem']:>11.4f} {r['err_4030_pct']:>9.2f}% {r['f1_4020_fem']:>12.4f}")
    print("\n--- 8 tan so rieng dau tien cua BASE (so voi RM: 0.268, 0.387, 0.652, 0.741, 0.879, 1.120, 1.187) ---")
    print([round(x, 4) for x in res["BASE"]["freqs"][:10]])
    print("\n--- Kich ban D3_CUT (6 mode dau) ---")
    print([round(x, 4) for x in res["D3_CUT"]["freqs"][:8]])
