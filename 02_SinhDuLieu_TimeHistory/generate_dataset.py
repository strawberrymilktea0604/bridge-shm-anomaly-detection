# -*- coding: utf-8 -*-
"""
Sinh tap du lieu gia toc da kenh (Time-History) cho Giai doan 2 bang tich phan Newmark-beta.

Cau truc dau ra (trong `02_SinhDuLieu_TimeHistory/`):
- `data/train_normal/BASE_001.csv ... BASE_120.csv`     (120 kich ban binh thuong, 90 s)
- `data/test_anomaly/D1_T10_001.csv ... D3_CUT_020.csv` (5 x 20 = 100 kich ban hu hong, 90 s)
- `data/demo_transition/TRANS_BASE_TO_D3_CUT.csv`       (90 s, dut day 4030 tai t = 45.0 s)
- `metadata.csv`                                        (nhan, thong so xe, gio, nhiet do, nhieu MEMS)
- `sensor_layout.json`                                  (toa do & bac tu do 10 kenh cam bien)
- `dataset_summary.json`                                (thong ke tong hop & kiem tra kenh chet)

Chay: python generate_dataset.py
"""
import csv
import json
import math
import os
import time
import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from scipy.signal import butter, filtfilt

from bridge_fem_v2 import BridgeModelV2, DMG_CABLE, REF_CABLE, SCENARIOS, G

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")

# ---------------------------------------------------------------- CAU HINH SINH DU LIEU
CFG = dict(
    fs=100.0,               # Tan so lay mau (Hz)
    duration_s=90.0,        # Thoi luong moi ban ghi thuong (s)
    burn_in_s=10.0,         # Giai doan qua do ban dau bi cat bo (s)
    ramp_in_s=5.0,          # Ramp-in muot (cosine) tai t = 0..ramp_in_s (s)
    trans_duration_s=90.0,  # Thoi luong ban ghi chuyen tiep Demo IoT (s)
    trans_cut_s=45.0,       # Thoi diem dut day dot ngot (s)
    n_normal=120,           # So ban ghi Normal (train/val/test)
    n_per_anomaly=20,       # So ban ghi moi kich ban Anomaly (test) -> 5*20 = 100
    zeta=0.015,             # Ty le can Rayleigh (1.5%)
    rayleigh_f1=0.268,      # Tan so neo can 1 (Hz)
    rayleigh_f2=2.50,       # Tan so neo can 2 (Hz)
    newmark_gamma=0.55,     # Tieu tan so tan so cao (khu hoan toan dao dong gia Nyquist 50 Hz)
    newmark_beta=0.25 * (0.55 + 0.5) ** 2,  # 0.275625 (on dinh vo dieu kien)
    tower_wind_corr=0.70,   # Ty le thanh phan gio tuong quan chung giua 2 thap T1 - T2
    mems_noise_mg=(0.5, 2.0),   # RMS nhieu nen Gaussian MEMS (mg)
    dc_drift_mg=(0.2, 1.2),     # Bien do troi DC cham MEMS (mg)
    temp_C=(-10.0, 40.0),       # Nhiet do moi truong (do C), goc 20 C
    v_range_ms=(10.0, 25.0),    # Van toc xe di dong (m/s)
    master_seed=20261226,
)


def _lowpass_noise(rng, n_steps, fs, cutoff_hz, rms_target):
    """Sinh nhieu ngau nhien loc thong thap (mo phong pho gio Davenport don gian)."""
    raw = rng.standard_normal(n_steps)
    b, a = butter(3, cutoff_hz / (0.5 * fs), btype="low")
    sig = filtfilt(b, a, raw)
    std = np.std(sig)
    if std > 1e-12:
        sig = sig * (rms_target / std)
    return sig


def build_excitation(model, act_free, t, rng, cfg_run):
    """
    Xay dung ma tran luc F (n_steps x n_free) gom:
    1. Tai xe di dong ngau nhien (2-5 xe, nhieu truc, co nhip dong nhe do mat duong go ghe).
    2. Tai gio nen phan bo tren dam & thap (pho thong thap 3.5 Hz).
    3. Kich dong gio cuc bo nhe tren 4 day vang da chia nut (de day luon dao dong nen).
    """
    n_steps = len(t)
    fs = 1.0 / (t[1] - t[0])
    n_free = len(act_free)
    pos = {int(d): i for i, d in enumerate(act_free)}
    F = np.zeros((n_steps, n_free), dtype=np.float64)

    # --- 1) Tai xe di dong
    n_veh = cfg_run["n_vehicles"]
    deck_x = model.deck_x
    dx = model.P["dx"]
    Ltot = model.Ltot
    total_load_kN = 0.0
    speeds = []

    for _ in range(n_veh):
        v = float(rng.uniform(*CFG["v_range_ms"]))
        speeds.append(v)
        direction = int(rng.choice([-1, 1]))
        # 2-axle hoac 3-axle truck
        if rng.random() < 0.7:
            # 3 truc (scale tu HL-93: 35, 145, 145 kN)
            scale = float(rng.uniform(0.65, 1.35))
            axles = [(35.0 * scale, 0.0), (145.0 * scale, 4.3), (145.0 * scale, 8.6)]
        else:
            # 2 truc (scale tu xe 2 truc 110, 110 kN)
            scale = float(rng.uniform(0.75, 1.45))
            axles = [(110.0 * scale, 0.0), (110.0 * scale, 1.2 + float(rng.uniform(0.0, 2.5)))]

        span = max(o for _, o in axles)
        total_load_kN += sum(w for w, _ in axles)
        # Khoi hanh sao cho xe di qua cau trong khoang thoi gian ghi nhan
        t_start = float(rng.uniform(-span / v, max(1.0, t[-1] - 0.3 * Ltot / v)))
        # Hieu ung go ghe mat duong (ripple dong nhe 1.5 - 4.5 Hz)
        f_rip = float(rng.uniform(1.5, 4.5))
        phi_rip = float(rng.uniform(0, 2 * math.pi))
        amp_rip = float(rng.uniform(0.04, 0.12))
        dyn = 1.0 + amp_rip * np.sin(2.0 * math.pi * f_rip * t + phi_rip)

        for w_base, off in axles:
            if direction > 0:
                x_pos = v * (t - t_start) - off
            else:
                x_pos = Ltot - (v * (t - t_start) - off)
            valid = (x_pos >= 0.0) & (x_pos < Ltot)
            if not np.any(valid):
                continue
            idx_t = np.where(valid)[0]
            xv = x_pos[idx_t]
            seg = np.clip((xv / dx).astype(int), 0, model.nd - 1)
            xi = (xv - deck_x[seg]) / dx
            n1 = 1.0 - xi
            n2 = xi
            pv = -w_base * dyn[idx_t]
            # Chuyen luc truc den 2 nut dam ke can (uy)
            for k_arr, node_idx, shp in [(idx_t, seg, n1), (idx_t, seg + 1, n2)]:
                for s_val in np.unique(node_idx):
                    dof_uy = int(model.deck_uy_dofs[s_val])
                    if dof_uy in pos:
                        mask = node_idx == s_val
                        F[k_arr[mask], pos[dof_uy]] += pv[mask] * shp[mask]

    # --- 2) Tai gio nen tren dam & thap
    wind_rms = float(cfg_run["wind_rms_kN_m"])
    # 12 thanh phan doc lap -> phan bo ngau nhien len dam va thap de kich thich ca mode doi xung & phan xung
    deck_mid_dofs = [pos[int(model.deck_uy_dofs[i])] for i in range(0, len(model.deck_ids), 3) if int(model.deck_uy_dofs[i]) in pos]
    n_modes_w = 6
    w_signals = [_lowpass_noise(rng, n_steps, fs, cutoff_hz=3.5, rms_target=wind_rms * dx * 3.0) for _ in range(n_modes_w)]
    for j, d_col in enumerate(deck_mid_dofs):
        xj = (j * 3) / max(1, len(model.deck_ids) - 1)
        # To hop khong gian de kich thich ca mode 1..6
        w_vec = (
            0.55 * w_signals[0] * math.sin(math.pi * xj)
            + 0.45 * w_signals[1] * math.sin(2 * math.pi * xj)
            + 0.35 * w_signals[2] * math.sin(3 * math.pi * xj)
            + 0.25 * w_signals[3] * math.sin(4 * math.pi * xj)
            + 0.20 * w_signals[4] * math.sin(5 * math.pi * xj)
            + 0.15 * w_signals[5] * math.sin(6 * math.pi * xj)
        )
        F[:, d_col] += w_vec

    # Gio ngang tren dinh/than thap (ux) - co tuong quan khong gian giua T1 va T2
    # giup ty so khong gian (ax_T1_top / ax_T2_top) on dinh o trang thai BASE
    w_corr = float(CFG["tower_wind_corr"])
    w_loc = math.sqrt(max(0.0, 1.0 - w_corr * w_corr))
    tw_common = _lowpass_noise(rng, n_steps, fs, cutoff_hz=2.2, rms_target=wind_rms * 0.9)
    for t_idx in (0, 1):
        tw_local = _lowpass_noise(rng, n_steps, fs, cutoff_hz=2.2, rms_target=wind_rms * 0.9)
        tw_sig = w_corr * tw_common + w_loc * tw_local
        for nid in model.tow_nodes[t_idx][5:]:
            dof_ux = 3 * model.idx[nid]
            if dof_ux in pos:
                h_fac = max(0.0, model.nodes[nid][1] / model.P["y_top"])
                F[:, pos[dof_ux]] += tw_sig * h_fac

    # --- 3) Gio nen nhe tac dung truc tiep vuong goc len 4 day vang (kich thich mode cuc bo day)
    for cab_id, internal_nodes in model.cab_sub_nodes.items():
        c, s = model.cab_angles[cab_id]
        # Luc vuong goc tong ~ 0.08 - 0.22 kN/nut (tao rung ~ 10 - 30 mg thuc te tren day vang)
        cab_rms = float(rng.uniform(0.08, 0.22)) * (0.6 + 0.4 * wind_rms / 1.5)
        sig_sym = _lowpass_noise(rng, n_steps, fs, cutoff_hz=4.0, rms_target=cab_rms)
        sig_asym = _lowpass_noise(rng, n_steps, fs, cutoff_hz=4.0, rms_target=0.5 * cab_rms)
        n_int = len(internal_nodes)
        for jj, nid in enumerate(internal_nodes):
            frac = (jj + 1) / (n_int + 1)
            f_perp = sig_sym * math.sin(math.pi * frac) + sig_asym * math.sin(2 * math.pi * frac)
            dx_dof = 3 * model.idx[nid]
            dy_dof = dx_dof + 1
            if dx_dof in pos:
                F[:, pos[dx_dof]] += -s * f_perp
            if dy_dof in pos:
                F[:, pos[dy_dof]] += c * f_perp

    meta_exc = dict(
        n_vehicles=n_veh,
        v_min_ms=round(min(speeds), 2) if speeds else 0.0,
        v_max_ms=round(max(speeds), 2) if speeds else 0.0,
        total_load_kN=round(total_load_kN, 1),
        wind_rms_kN_m=round(wind_rms, 3),
    )
    return F, meta_exc


def newmark_beta_solve(K_ff, M_ff, C_ff, F, dt, u0=None, v0=None, a0_init=None, gamma=0.5, beta=0.25):
    """Tich phan Newmark-beta (gia toc trung binh) voi phan tich thưa Sparse LU (splu) rat nhanh & chinh xac."""
    n_steps, n_dof = F.shape
    a0 = 1.0 / (beta * dt * dt)
    a1 = gamma / (beta * dt)
    a2 = 1.0 / (beta * dt)
    a3 = 1.0 / (2.0 * beta) - 1.0
    a4 = gamma / beta - 1.0
    a5 = (dt / 2.0) * (gamma / beta - 2.0)

    M_sp = csc_matrix(M_ff)
    C_sp = csc_matrix(C_ff)
    K_sp = csc_matrix(K_ff)
    K_eff = csc_matrix(K_ff + a0 * M_ff + a1 * C_ff)
    lu = splu(K_eff)

    u = np.zeros(n_dof) if u0 is None else u0.copy()
    v = np.zeros(n_dof) if v0 is None else v0.copy()
    if a0_init is None:
        m_lu = splu(M_sp)
        a = m_lu.solve(F[0] - C_sp @ v - K_sp @ u)
    else:
        a = a0_init.copy()

    A_hist = np.zeros((n_steps, n_dof), dtype=np.float64)
    A_hist[0] = a

    for k in range(1, n_steps):
        rhs = F[k] + M_sp @ (a0 * u + a2 * v + a3 * a) + C_sp @ (a1 * u + a4 * v + a5 * a)
        u_new = lu.solve(rhs)
        a_new = a0 * (u_new - u) - a2 * v - a3 * a
        v_new = v + dt * ((1.0 - gamma) * a + gamma * a_new)
        u, v, a = u_new, v_new, a_new
        A_hist[k] = a

    return A_hist, (u, v, a)


def apply_mems_noise(a_sens, t, rng, noise_mg, drift_mg):
    """Cong nhieu trang Gaussian (MEMS) + troi DC cham cho tung kenh cam bien."""
    n_steps, n_ch = a_sens.shape
    noise_std = noise_mg * 1e-3 * G
    drift_amp = drift_mg * 1e-3 * G
    noisy = a_sens + rng.normal(0.0, noise_std, size=(n_steps, n_ch))
    for ch in range(n_ch):
        f_dr = float(rng.uniform(0.005, 0.02))
        ph_dr = float(rng.uniform(0.0, 2.0 * math.pi))
        slope = float(rng.uniform(-0.3, 0.3)) * drift_amp / max(t[-1], 1.0)
        offset = float(rng.uniform(-0.5, 0.5)) * drift_amp
        drift = offset + slope * t + 0.5 * drift_amp * np.sin(2.0 * math.pi * f_dr * t + ph_dr)
        noisy[:, ch] += drift
    return noisy


def save_csv(path, t, data, sensor_names):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    header = ["t_s"] + list(sensor_names)
    mat = np.column_stack([t, data])
    np.savetxt(path, mat, delimiter=",", header=",".join(header), comments="", fmt="%.6f")


def _apply_ramp_in(F, dt, ramp_in_s):
    """Nhan he so ramp-in cosine trong khoang [0, ramp_in_s] de F[0] = 0, tranh soc so hoc."""
    nr = int(round(ramp_in_s / dt))
    if nr <= 0:
        return F
    ramp = np.ones(F.shape[0], dtype=np.float64)
    ramp[:nr] = 0.5 * (1.0 - np.cos(math.pi * np.arange(nr) / nr))
    return F * ramp[:, None]


def simulate_one(model, scen_name, t, rng):
    """Mo phong 1 kich ban hoan chinh voi nhiet do, xe, gio, va nhieu MEMS ngau nhien."""
    temp_C = float(rng.uniform(*CFG["temp_C"]))
    Ec_scale = 1.0 - 0.0006 * (temp_C - 20.0)
    T_delta_frac = -0.00025 * (temp_C - 20.0)
    noise_mg = float(rng.uniform(*CFG["mems_noise_mg"]))
    drift_mg = float(rng.uniform(*CFG["dc_drift_mg"]))
    cfg_run = dict(
        n_vehicles=int(rng.integers(2, 7)),
        wind_rms_kN_m=float(rng.uniform(0.6, 2.2)),
    )

    dt = t[1] - t[0]
    n_burn = int(round(CFG["burn_in_s"] / dt))
    t_all = np.arange(0.0, CFG["burn_in_s"] + CFG["duration_s"], dt)

    K_ff, M_ff, act_free, info = model.assemble_system(scen_name, Ec_scale=Ec_scale, T_delta_frac=T_delta_frac)
    C_ff, _, _ = model.rayleigh_damping(K_ff, M_ff, zeta=CFG["zeta"], f1=CFG["rayleigh_f1"], f2=CFG["rayleigh_f2"])
    F_all, meta_exc = build_excitation(model, act_free, t_all, rng, cfg_run)
    F_all = _apply_ramp_in(F_all, dt, CFG["ramp_in_s"])
    A_free, _ = newmark_beta_solve(
        K_ff, M_ff, C_ff, F_all, dt,
        gamma=CFG["newmark_gamma"], beta=CFG["newmark_beta"],
    )
    S = model.build_sensor_matrix(act_free)
    a_clean = (A_free @ S.T)[n_burn:n_burn + len(t)]
    a_noisy = apply_mems_noise(a_clean, t, rng, noise_mg, drift_mg)

    meta = dict(
        temp_C=round(temp_C, 2),
        Ec_scale=round(Ec_scale, 5),
        T_delta_frac=round(T_delta_frac, 5),
        T_4030_kN=round(info["T_map"].get(DMG_CABLE, 0.0), 1),
        f1_4030_Hz=round(model.cable_f1_analytical(scen_name, DMG_CABLE, T_delta_frac), 4),
        mems_noise_mg=round(noise_mg, 3),
        dc_drift_mg=round(drift_mg, 3),
        **meta_exc,
    )
    return a_noisy, a_clean, meta


def simulate_transition(model, rng):
    """
    Mo phong chuyen tiep dot ngot tu BASE sang D3_CUT tai t = 45.0 s (tong 90 s).
    Co burn-in 10 s + ramp-in 5 s va tieu tan so tan so cao. Dung cho Demo IoT Giai doan 6.
    """
    fs = CFG["fs"]
    dt = 1.0 / fs
    n_burn = int(round(CFG["burn_in_s"] / dt))
    t = np.arange(0.0, CFG["trans_duration_s"], dt)
    t_all = np.arange(0.0, CFG["burn_in_s"] + CFG["trans_duration_s"], dt)
    cut_idx_saved = int(round(CFG["trans_cut_s"] * fs))
    cut_idx_all = n_burn + cut_idx_saved

    temp_C = 25.0
    Ec_scale = 1.0 - 0.0006 * (temp_C - 20.0)
    T_delta_frac = -0.00025 * (temp_C - 20.0)
    noise_mg = 1.0
    drift_mg = 0.5
    cfg_run = dict(n_vehicles=5, wind_rms_kN_m=1.2)

    # He BASE (burn-in + doan truoc khi dut day)
    Kb, Mb, act_b, info_b = model.assemble_system("BASE", Ec_scale=Ec_scale, T_delta_frac=T_delta_frac)
    Cb, _, _ = model.rayleigh_damping(Kb, Mb, zeta=CFG["zeta"], f1=CFG["rayleigh_f1"], f2=CFG["rayleigh_f2"])
    F_all, meta_exc = build_excitation(model, act_b, t_all, rng, cfg_run)
    F_all = _apply_ramp_in(F_all, dt, CFG["ramp_in_s"])
    S_b = model.build_sensor_matrix(act_b)

    A_pre_all, (u_cut, v_cut, a_cut) = newmark_beta_solve(
        Kb, Mb, Cb, F_all[:cut_idx_all], dt,
        gamma=CFG["newmark_gamma"], beta=CFG["newmark_beta"],
    )
    a_pre = (A_pre_all @ S_b.T)[n_burn:]

    # Chuyen sang D3_CUT: loai cac nut noi bo cua day 4030, them luc giai phong dot ngot = -T_base tai 2 dau neo
    Kc, Mc, act_c, _ = model.assemble_system("D3_CUT", Ec_scale=Ec_scale, T_delta_frac=T_delta_frac)
    Cc, _, _ = model.rayleigh_damping(Kc, Mc, zeta=CFG["zeta"], f1=CFG["rayleigh_f1"], f2=CFG["rayleigh_f2"])
    S_c = model.build_sensor_matrix(act_c)

    pos_b = {int(d): i for i, d in enumerate(act_b)}
    keep = np.array([pos_b[int(d)] for d in act_c], dtype=int)
    u0_c = u_cut[keep]
    v0_c = v_cut[keep]
    a0_c = a_cut[keep]

    F_post = F_all[cut_idx_all:, keep].copy()
    # Them xung buoc luc giai phong khi day 4030 bi dut (ramp 0.03 s tranh gai Dirac so hoc)
    T_release = info_b["T_map"][DMG_CABLE]
    cab_e = model.E_c_map[DMG_CABLE]
    c_ang, s_ang = model.cab_angles[DMG_CABLE]
    pos_c = {int(d): i for i, d in enumerate(act_c)}
    n_tow, n_deck = cab_e["n1"], cab_e["n2"]
    ramp = np.minimum(1.0, np.arange(1, len(F_post) + 1) / max(1, int(0.03 * fs)))
    # fx0 keo 2 dau lai gan nhau -> dut day giai phong luc nguoc chieu (-fx0)
    for nid, sign in [(n_tow, -1.0), (n_deck, +1.0)]:
        dx_d, dy_d = 3 * model.idx[nid], 3 * model.idx[nid] + 1
        if dx_d in pos_c:
            F_post[:, pos_c[dx_d]] = F_all[cut_idx_all:, pos_b[dx_d]] + ramp * (sign * T_release * c_ang)
        if dy_d in pos_c:
            F_post[:, pos_c[dy_d]] = F_all[cut_idx_all:, pos_b[dy_d]] + ramp * (sign * T_release * s_ang)

    A_post, _ = newmark_beta_solve(
        Kc, Mc, Cc, F_post, dt, u0=u0_c, v0=v0_c, a0_init=a0_c,
        gamma=CFG["newmark_gamma"], beta=CFG["newmark_beta"],
    )
    a_post = A_post @ S_c.T

    a_clean = np.vstack([a_pre, a_post])
    a_noisy = apply_mems_noise(a_clean, t, rng, noise_mg, drift_mg)
    meta = dict(
        temp_C=temp_C,
        Ec_scale=round(Ec_scale, 5),
        T_delta_frac=round(T_delta_frac, 5),
        T_4030_kN=round(T_release, 1),
        f1_4030_Hz=round(model.cable_f1_analytical("BASE", DMG_CABLE, T_delta_frac), 4),
        mems_noise_mg=noise_mg,
        dc_drift_mg=drift_mg,
        **meta_exc,
    )
    return t, a_noisy, meta


def main():
    t0 = time.time()
    os.makedirs(DATA_DIR, exist_ok=True)
    rng_master = np.random.default_rng(CFG["master_seed"])
    model = BridgeModelV2()
    model.export_sensor_layout(os.path.join(HERE, "sensor_layout.json"))

    t = np.arange(0.0, CFG["duration_s"], 1.0 / CFG["fs"])
    rows = []
    ch_rms_normal = np.zeros(len(model.sensor_names))
    ch_rms_cut = np.zeros(len(model.sensor_names))
    n_cut_count = 0

    print(f"=== SINH DU LIEU TIME-HISTORY GIAI DOAN 2 ===")
    print(f"Model: {len(model.nodes)} nodes, {len(model.elems)} elems, {len(model.free)} free DOFs")
    print(f"Sensors ({len(model.sensor_names)}): {', '.join(model.sensor_names)}")
    print(f"Sampling: fs={CFG['fs']} Hz, T={CFG['duration_s']} s ({len(t)} samples/file)")

    # 1) Tap Normal (train)
    for k in range(1, CFG["n_normal"] + 1):
        seed = int(rng_master.integers(1, 2**31 - 1))
        rng = np.random.default_rng(seed)
        a_noisy, _, meta = simulate_one(model, "BASE", t, rng)
        fname = f"BASE_{k:03d}.csv"
        rel = os.path.join("data", "train_normal", fname).replace("\\", "/")
        save_csv(os.path.join(HERE, rel), t, a_noisy, model.sensor_names)
        ch_rms_normal += np.std(a_noisy, axis=0)
        rows.append(dict(filename=rel, split="train_normal", label=0, scenario="BASE",
                         duration_s=CFG["duration_s"], fs_hz=CFG["fs"], seed=seed, **meta))
        if k % 20 == 0:
            print(f"  [train_normal] {k}/{CFG['n_normal']} ({time.time() - t0:.1f} s)")

    # 2) Tap Anomaly (test)
    anom_scens = [s for s in SCENARIOS if s != "BASE"]
    for sc in anom_scens:
        for k in range(1, CFG["n_per_anomaly"] + 1):
            seed = int(rng_master.integers(1, 2**31 - 1))
            rng = np.random.default_rng(seed)
            a_noisy, _, meta = simulate_one(model, sc, t, rng)
            fname = f"{sc}_{k:03d}.csv"
            rel = os.path.join("data", "test_anomaly", fname).replace("\\", "/")
            save_csv(os.path.join(HERE, rel), t, a_noisy, model.sensor_names)
            if sc == "D3_CUT":
                ch_rms_cut += np.std(a_noisy, axis=0)
                n_cut_count += 1
            rows.append(dict(filename=rel, split="test_anomaly", label=1, scenario=sc,
                             duration_s=CFG["duration_s"], fs_hz=CFG["fs"], seed=seed, **meta))
        print(f"  [test_anomaly] {sc}: {CFG['n_per_anomaly']} files done ({time.time() - t0:.1f} s)")

    # 3) Kich ban chuyen tiep BASE -> D3_CUT (Demo IoT GD6)
    seed_tr = int(rng_master.integers(1, 2**31 - 1))
    rng_tr = np.random.default_rng(seed_tr)
    t_tr, a_tr, meta_tr = simulate_transition(model, rng_tr)
    rel_tr = "data/demo_transition/TRANS_BASE_TO_D3_CUT.csv"
    save_csv(os.path.join(HERE, rel_tr), t_tr, a_tr, model.sensor_names)
    rows.append(dict(filename=rel_tr, split="demo_transition", label=1, scenario="BASE_TO_D3_CUT",
                     duration_s=CFG["trans_duration_s"], fs_hz=CFG["fs"], seed=seed_tr, **meta_tr))
    print(f"  [demo_transition] {rel_tr} done ({time.time() - t0:.1f} s)")

    # 4) Ghi metadata.csv
    fieldnames = [
        "filename", "split", "label", "scenario", "duration_s", "fs_hz",
        "n_vehicles", "v_min_ms", "v_max_ms", "total_load_kN", "wind_rms_kN_m",
        "temp_C", "Ec_scale", "T_delta_frac", "T_4030_kN", "f1_4030_Hz",
        "mems_noise_mg", "dc_drift_mg", "seed",
    ]
    meta_path = os.path.join(HERE, "metadata.csv")
    with open(meta_path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    # 5) Tong ket & kiem tra khong co kenh chet
    ch_rms_normal = (ch_rms_normal / CFG["n_normal"]).tolist()
    ch_rms_cut = (ch_rms_cut / max(1, n_cut_count)).tolist()
    modal_res = model.modal_check(24)
    summary = dict(
        config=CFG,
        total_files=len(rows),
        n_train_normal=CFG["n_normal"],
        n_test_anomaly=CFG["n_per_anomaly"] * len(anom_scens),
        n_demo_transition=1,
        sensor_names=model.sensor_names,
        avg_std_m_s2_BASE={n: round(v, 5) for n, v in zip(model.sensor_names, ch_rms_normal)},
        avg_std_m_s2_D3_CUT={n: round(v, 5) for n, v in zip(model.sensor_names, ch_rms_cut)},
        modal_cable_check={k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items() if kk != "freqs"} for k, v in modal_res.items()},
        elapsed_s=round(time.time() - t0, 1),
    )
    with open(os.path.join(HERE, "dataset_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    print(f"\nHOAN TAT sau {time.time() - t0:.1f} s! Tong so file: {len(rows)}")
    print("STD trung binh moi kenh (BASE, m/s2):")
    for n, v in zip(model.sensor_names, ch_rms_normal):
        print(f"  {n:<14}: {v:.5f} m/s2 ({v / G * 1000:.2f} mg)")


if __name__ == "__main__":
    main()
