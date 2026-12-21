# -*- coding: utf-8 -*-
"""Chen khoi RMPLOT + action DoPlot vao CDV_*.tcl de RM Bridge tu ve hinh (khong can chuot).
Hinh ra o (DefaultSchedule)\\*.pl -> xuat PDF bang tdvcrt.exe -pdf -sil (xem xuat_hinh_rm.sh).
Chay lai nhieu lan van an toan (idempotent)."""
import glob, os, re
D = os.path.dirname(os.path.abspath(__file__))
MODES = 6

def view(name, bottom):
    return f'''        DVIEW3D "{name}"
            DANGLE   "0" "90" "0"
            DFACTOR  "1.0" "1.0" "0.0"
            DORIGIN  0 0 0
            DSCALE   "1000" "1000"
            DFORMAT  FITOBJ
            DVSIZE   PARTIAL
            DPOS BEGIN
                DLEFT 0.0 RELL
                DRIGHT 0.0 RELR
                DTOP 0.0 RELT
                DBOTTOM {bottom} RELB
            DPOS END
            DMARGIN BEGIN
                DLEFT 0.5 ABSL
                DRIGHT 0.5 ABSR
                DTOP 1.5 ABST
                DBOTTOM 0.5 ABSB
            DMARGIN END
        DVIEW3D END'''

def sysobj(v, pen=9, items="ALL"):
    it = "DITEM ALL" if items == "ALL" else "\n".join(f"            DITEM {a} {b} 1" for a, b in items)
    return f'''        DELEM "{v}"
            DSTATE ACTIVE
            DELTYP ALL
            {it.strip()}
            DSYS BEGIN
                DPEN {pen} 0 0.010
                DSIZE 0.250 ABS
            DSYS END
        DELEM END'''

def title(txt, y=0.6):
    return f'''        DTEXT BEGIN
            DPOINT 0.75 {y} - ABST
            DANGLE 0.0
            DSTRING "{txt}"
            DPEN 1 0 0.010
            DSIZE 0.350 ABS
            DFONT PICA
            DFONTPOS CENTRE TOP
        DTEXT END'''

def plot(name, body, ttl):
    return f'''    DPLOT "{name}"
        DFILE "{name}-<LC>.pl"
        DORIGIN 0.0 0.0
        DPAGE "42.0" "21.0"
        DMARGIN BEGIN
            DLEFT 1.0 ABS
            DRIGHT 1.0 ABS
            DTOP 1.0 ABS
            DBOTTOM 1.0 ABS
        DMARGIN END
{view("V", 0.0)}
{title(ttl)}
        DFRAME "V"
            DPEN 9 0 0.005
        DFRAME END
{body}
    DPLOT END
'''

def elres(res, items, scale, pen=2, val="MINMAX"):
    it = "\n".join(f"            DITEM {a} {b} 1" for a, b in items)
    return f'''        DELRES "V"
            DSTATE ACTIVE
{it}
            DLCASE "<LC>"
            DSCALE <SF>
            DRESULT {res} TOTAL:NORMAL:LOCAL
            DDIAG BEGIN
                DPEN {pen} 0 0.015
                DSIZE 0.250 ABS
            DDIAG END
            DVALUE {val}
                DPEN 1 0 0.005
                DSIZE 0.220 ABS
                DDEC 0
            DVALUE END
        DELRES END'''

shape = '''        DELEM "V"
            DSTATE ACTIVE
            DELTYP ALL
            DITEM ALL
            DSHAPE BEGIN
                DLCASE "<LC>"
                DSCALE <SF>
                DPEN 2 0 0.020
                DSIZE 0.300 ABS
            DSHAPE END
        DELEM END'''

BLOCK = "\n# ---- PLOT (RM tu ve) ----\nRMPLOT \"SHM\"\n    DVAR \"LC\" \"LCDL\"\n    DVAR \"SF\" \"100\"\n" + \
    plot("pl-model", sysobj("V"), "Mo hinh cau day vang 120+300+120 m (<LC>)") + \
    plot("pl-shape", sysobj("V", 9) + "\n" + shape, "Bien dang / dang dao dong - LC <LC>, he so phong dai <SF>") + \
    plot("pl-Mz", sysobj("V", 9) + "\n" + elres("Mz", [(1001, 1180)], "<SF>"), "Mo men Mz dam chu (kNm) - LC <LC>") + \
    plot("pl-Nx", sysobj("V", 9) + "\n" + elres("Nx", [(4001, 4040)], "<SF>"), "Luc doc day vang Nx (kN) - LC <LC>") + \
    "RMPLOT END\n# ---- END PLOT ----\n"

SFDL = {"BASE": 1000, "D1_T10": 300, "D1_T20": 200, "D2_T45": 100, "D2_EI25": 1000, "D3_CUT": 50}

def acts(sc="BASE"):
    L = ['        MODULE DoPlot "SHM:pl-model" "LC=LCDL" "" "RM_mo_hinh.pl" "" 0 "ve mo hinh"',
         '        MODULE DoPlot "SHM:pl-shape" "LC=LCDL" "SF=' + str(SFDL[sc]) + '" "RM_bien_dang_LCDL.pl" "" 0 "bien dang tinh tai"',
         '        MODULE DoPlot "SHM:pl-Mz" "LC=LCDL" "SF=4000" "RM_Mz_LCDL.pl" "" 0 "Mz dam"',
         '        MODULE DoPlot "SHM:pl-Nx" "LC=LCDL" "SF=3000" "RM_Nx_day.pl" "" 0 "Nx day"']
    for k in range(1, MODES + 1):
        L.append(f'        MODULE DoPlot "SHM:pl-shape" "LC=eigen#{k}" "SF=30" "RM_mode{k}.pl" "" 0 "dang dao dong {k}"')
    return "\n".join(L) + "\n"

for f in sorted(glob.glob(os.path.join(D, "CDV_*.tcl"))):
    t = open(f, encoding="latin1").read()
    t = re.sub(r"\n# ---- PLOT \(RM tu ve\) ----.*?# ---- END PLOT ----\n", "\n", t, flags=re.S)
    t = re.sub(r"(?m)^ +MODULE DoPlot .*\n", "", t)
    t = t.replace("RMSCHED BEGIN", BLOCK + "RMSCHED BEGIN", 1)
    t = re.sub(r'(MODULE Eigen [^\n]*\n)', lambda m: m.group(1) + acts(os.path.basename(f)[4:-4]), t, count=1)
    open(f, "w", encoding="latin1").write(t)
    print(os.path.basename(f), "ok")
