# -*- coding: utf-8 -*-
"""Doc RM_ketqua/*_eigen.lst + tan_so_python.csv -> ket_qua_so_sanh.csv (RM vs Python, % thay doi so voi BASE)."""
import os, re, csv, json
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, "RM_ketqua")
SC = ["BASE", "D1_T10", "D1_T20", "D2_T45", "D2_EI25", "D3_CUT"]
PT = {"uy_giua_nhip(5)": (1091, 2), "ux_dinh_thap1(1)": (2021, 1), "ux_dinh_thap2(2)": (3021, 1)}

def read_lst(fn):
    t = open(fn, encoding="latin1").read().splitlines()
    f = []; on = False
    for l in t:
        if "MASS PARTICIPATION FACTORS [Internal" in l: on = True; continue
        if on and re.match(r"^\s+\d+\s+[0-9.]+E[+-]\d+", l):
            s = l.split(); f.append((float(s[-1]), float(s[2]), float(s[3])))
            if len(f) == 12: break
    disp = {}; i = next(k for k, l in enumerate(t) if "NODE DISPLACEMENT - GLOBAL" in l)
    for l in t[i:i + 400]:
        m = re.match(r"^\s+(\d+)((?:\s*-?\d+\.\d+){6})\s*$", l)   # cot co dinh, so co the dinh nhau
        if m: disp.setdefault(int(m.group(1)), [float(x) for x in re.findall(r"-?\d+\.\d+", m.group(2))])
    return f, disp

py = {r["mode"]: r for r in csv.DictReader(open(os.path.join(D, "tan_so_python.csv"), encoding="utf-8-sig"))}
RM = {s: read_lst(os.path.join(R, f"{s}_eigen.lst")) for s in SC if os.path.exists(os.path.join(R, f"{s}_eigen.lst"))}
rows = []
for k in range(12):
    r = {"mode": k + 1, "dang": py[str(k + 1)]["dang_dao_dong(BASE)"],
         "tham_gia_X%": RM["BASE"][0][k][1], "tham_gia_Y%": RM["BASE"][0][k][2]}
    for s in SC:
        fr = RM[s][0][k][0]; fp = float(py[str(k + 1)][s])
        r[f"{s}_RM"] = fr; r[f"{s}_Py"] = round(fp, 4)
        if s != "BASE": r[f"{s}_dF%"] = round(100 * (fp - float(py[str(k + 1)]["BASE"])) / float(py[str(k + 1)]["BASE"]), 2)
    rows.append(r)
with open(os.path.join(D, "ket_qua_so_sanh.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
st = []
for s in SC:
    d = RM[s][1]; st.append({"kich_ban": s, **{k: round(d[n][c - 1], 2) for k, (n, c) in PT.items()}})
with open(os.path.join(D, "chuyen_vi_tinh_RM.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(st[0])); w.writeheader(); w.writerows(st)
err = max(abs(r["BASE_RM"] - r["BASE_Py"]) / r["BASE_Py"] * 100 for r in rows)
print("sai lech RM-Python BASE max %.2f%%" % err)
for x in st: print(x)
for r in rows[:6]: print(r["mode"], r["dang"], {s: r.get(f"{s}_dF%") for s in SC[1:]})
