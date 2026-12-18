"""
02_analisis_model.py
Analisis panel: determinan tingkat pengangguran terbuka (TPT) provinsi, 2020-2025
Input : data_olahan/*.csv (hasil 01_build_dataset.py)
Output: arsip_analisis_lengkap/hasil_analisis.xlsx + gambar. Analisis eksplorasi lengkap (TIDAK dipakai di paper utama).
"""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.api as sm
from scipy import stats
from linearmodels.panel import PanelOLS, RandomEffects, PooledOLS
from linearmodels.iv import IV2SLS
from statsmodels.stats.outliers_influence import variance_inflation_factor
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
IN, D = ROOT/"data_olahan", ROOT/"arsip_analisis_lengkap"

df  = pd.read_csv(IN/"panel_tahunan.csv")
sem = pd.read_csv(IN/"panel_semesteran.csv")
age = pd.read_csv(IN/"umur_nasional.csv")
df = df.sort_values(["provinsi","tahun"]).reset_index(drop=True)

# lag
for c in ["ln_ump","inflasi","kaitz"]:
    df[c+"_l1"] = df.groupby("provinsi")[c].shift(1)
df["post_covid"] = (df.tahun >= 2022).astype(int)

def star(p): return "***" if p<.01 else "**" if p<.05 else "*" if p<.1 else ""
def idx(d, t="tahun"): return d.set_index(["provinsi", t])

def fit(d, y, x, kind, t="tahun"):
    d = idx(d.dropna(subset=[y]+x), t)
    Y, X = d[y], d[x]
    if kind == "pooled": r = PooledOLS(Y, sm.add_constant(X)).fit(cov_type="clustered", cluster_entity=True)
    elif kind == "fe":   r = PanelOLS(Y, X, entity_effects=True).fit(cov_type="clustered", cluster_entity=True)
    elif kind == "twfe": r = PanelOLS(Y, X, entity_effects=True, time_effects=True).fit(cov_type="clustered", cluster_entity=True)
    elif kind == "re":   r = RandomEffects(Y, sm.add_constant(X)).fit(cov_type="clustered", cluster_entity=True)
    r._n = int(r.nobs); r._g = d.index.get_level_values(0).nunique()
    r._r2 = r.rsquared
    return r

def table(models, labels, order=None):
    allv = order or sorted({v for m in models for v in m.params.index}, key=lambda s: (s=="const", s))
    out = {}
    for m, lab in zip(models, labels):
        col = []
        for v in allv:
            if v in m.params.index:
                col += [f"{m.params[v]:.4f}{star(m.pvalues[v])}", f"({m.std_errors[v]:.4f})"]
            else: col += ["", ""]
        col += [m._n, m._g, f"{m._r2:.3f}"]
        out[lab] = col
    rows = [x for v in allv for x in (v, "")] + ["Observasi", "Provinsi", "R2 (setelah efek diserap)"]
    return pd.DataFrame(out, index=rows)

res = {}   # kumpulan tabel untuk Excel
print("="*78, "\n1. STATISTIK DESKRIPTIF (panel tahunan, 34 provinsi x 2020-2025)\n", "="*78, sep="")
desc = df[["tpt","inflasi","ump","upah_feb","kaitz"]].describe().T.round(3)
print(desc); res["Deskriptif"] = desc.reset_index()
print("\nKorelasi:\n", df[["tpt","inflasi","ln_ump","ln_upah","kaitz"]].corr().round(3))
res["Korelasi"] = df[["tpt","inflasi","ln_ump","ln_upah","kaitz"]].corr().round(3).reset_index()

# ---------------- Spesifikasi A: tanpa upah (N=204, balanced) ----------------
XA = ["inflasi","ln_ump"]
A = [fit(df,"tpt",XA,k) for k in ("pooled","fe","re","twfe")]
# (5) RE + dummy tahun (sesuai hasil Mundlak)
_d = idx(df.dropna(subset=["tpt"]+XA)); _y = pd.get_dummies(_d.index.get_level_values(1), prefix="y", drop_first=True, dtype=float); _y.index = _d.index
_re = RandomEffects(_d["tpt"], sm.add_constant(pd.concat([_d[XA], _y], axis=1))).fit(cov_type="clustered", cluster_entity=True)
_re._n = int(_re.nobs); _re._g = 34; _re._r2 = _re.rsquared; A.append(_re)
tA = table(A, ["(1) Pooled OLS","(2) FE","(3) RE","(4) Two-way FE","(5) RE + dummy tahun"], order=["inflasi","ln_ump","const"]); res["Tabel1_SpesA"] = tA.reset_index()
print("\n"+"="*78, "\n2. SPESIFIKASI A - TPT ~ inflasi + ln(UMP)   (cluster SE per provinsi)\n", "="*78, sep=""); print(tA.to_string())

# ---------------- Uji pemilihan model ----------------
print("\n"+"="*78, "\n3. UJI PEMILIHAN MODEL & DIAGNOSTIK (Spesifikasi A)\n", "="*78, sep="")
d = idx(df.dropna(subset=["tpt"]+XA))
yrs = pd.get_dummies(d.index.get_level_values(1), prefix="y", drop_first=True, dtype=float); yrs.index = d.index
Xt = pd.concat([d[XA], yrs], axis=1)
fe0 = PanelOLS(d["tpt"], d[XA], entity_effects=True).fit()
re0 = RandomEffects(d["tpt"], sm.add_constant(d[XA])).fit()
chow = fe0.f_pooled
b = fe0.params - re0.params[XA]
V = fe0.cov - re0.cov.loc[XA, XA]
H = float(b.values @ np.linalg.pinv(V.values) @ b.values); dfH = len(b); pH = 1 - stats.chi2.cdf(H, dfH)
# Mundlak / Hausman robust (cluster) dengan dummy tahun
dm = d.reset_index()
for c in XA: dm[c+"_bar"] = dm.groupby("provinsi")[c].transform("mean")
Xm = pd.concat([dm[XA+[c+"_bar" for c in XA]], pd.get_dummies(dm["tahun"], prefix="y", drop_first=True, dtype=float)], axis=1)
mk = sm.OLS(dm["tpt"], sm.add_constant(Xm)).fit(cov_type="cluster", cov_kwds={"groups": dm["provinsi"]})
wt = mk.wald_test("inflasi_bar = 0, ln_ump_bar = 0", use_f=False, scalar=True)
M_stat, pM = float(wt.statistic), float(wt.pvalue)
# Breusch-Pagan LM (random effects)
po = PooledOLS(d["tpt"], sm.add_constant(Xt)).fit()
e = po.resids; g = e.groupby(level=0)
Ti = g.size(); S = g.sum()
LM = (Ti.sum()**2 / (2*(Ti*(Ti-1)).sum())) * ((S**2).sum()/(e**2).sum() - 1)**2
pLM = 1 - stats.chi2.cdf(LM, 1)
# Wooldridge (2002) serial correlation test
dd = df.copy()
for c in ["tpt"]+XA: dd["d_"+c] = dd.groupby("provinsi")[c].diff()
dd = dd.dropna(subset=["d_tpt"]+["d_"+c for c in XA])
ols = sm.OLS(dd["d_tpt"], dd[["d_"+c for c in XA]]).fit()
dd["u"] = ols.resid; dd["u_l"] = dd.groupby("provinsi")["u"].shift(1); z = dd.dropna(subset=["u_l"])
w2 = sm.OLS(z["u"], z[["u_l"]]).fit(cov_type="cluster", cov_kwds={"groups": z["provinsi"]})
tW = (w2.params["u_l"] + 0.5) / w2.bse["u_l"]; pW = 2*(1 - stats.t.cdf(abs(tW), z.provinsi.nunique()-1))
# VIF
Xv = sm.add_constant(df[XA].dropna()); vif = {c: variance_inflation_factor(Xv.values, i) for i, c in enumerate(Xv.columns) if c != "const"}
diag = pd.DataFrame([
 ["Chow/F (FE vs Pooled)", f"F={chow.stat:.3f}", chow.pval, "FE lebih baik dari Pooled" if chow.pval<.05 else "Pooled cukup"],
 ["Breusch-Pagan LM (RE vs Pooled)", f"chi2={LM:.3f}", pLM, "RE lebih baik dari Pooled" if pLM<.05 else "Pooled cukup"],
 [f"Hausman klasik (FE vs RE, df={dfH})", f"chi2={H:.3f}", pH, "Pilih FE" if pH<.05 else "RE konsisten"],
 ["Mundlak/Hausman robust-cluster (df=2)", f"chi2={M_stat:.3f}", pM, "Pilih FE (efek individu berkorelasi dg X)" if pM<.05 else "RE konsisten"],
 ["Wooldridge autokorelasi (H0: tidak ada)", f"t={tW:.3f}", pW, "Ada autokorelasi -> cluster SE" if pW<.05 else "Tidak ada autokorelasi"],
 ["VIF inflasi / ln_UMP", f"{vif['inflasi']:.2f} / {vif['ln_ump']:.2f}", np.nan, "<10: tidak ada multikolinearitas serius"]],
 columns=["Uji","Statistik","p-value","Kesimpulan"])
print(diag.to_string(index=False)); res["Uji_Diagnostik"] = diag

# ---------------- Spesifikasi B: dengan upah / Kaitz (Feb) ----------------
B = [fit(df,"tpt",["inflasi","kaitz"],"pooled"), fit(df,"tpt",["inflasi","kaitz"],"fe"),
     fit(df,"tpt",["inflasi","kaitz"],"twfe"), fit(df,"tpt",["inflasi","ln_ump","ln_upah"],"twfe"),
     fit(df[df.tahun!=2020],"tpt",["inflasi","kaitz"],"twfe")]
tB = table(B, ["(1) Pooled","(2) FE","(3) TWFE Kaitz","(4) TWFE UMP+upah","(5) TWFE Kaitz tanpa 2020"]); res["Tabel2_SpesB"] = tB.reset_index()
print("\n"+"="*78, "\n4. SPESIFIKASI B - dengan Kaitz Index (UMP/upah rata-rata)\n", "="*78, sep=""); print(tB.to_string())

# ---------------- Robustness (TWFE, cluster) ----------------
R = [fit(df,"tpt",["inflasi","ln_ump_riil"],"twfe"),
     fit(df[df.tahun!=2020],"tpt",XA,"twfe"),
     fit(df[~df.provinsi.isin(["PAPUA","PAPUA BARAT"])],"tpt",XA,"twfe"),
     fit(df[df.provinsi!="DKI JAKARTA"],"tpt",XA,"twfe"),
     fit(df,"tpt",["inflasi_l1","ln_ump_l1"],"twfe")]
tR = table(R, ["(1) UMP riil","(2) Tanpa 2020","(3) Tanpa Papua","(4) Tanpa DKI","(5) Lag 1 thn"]); res["Tabel3_Robustness"] = tR.reset_index()
print("\n"+"="*78, "\n5. ROBUSTNESS CHECK (Two-way FE)\n", "="*78, sep=""); print(tR.to_string())

# ---------------- Semesteran ----------------
sem["t"] = (sem.tahun*2 + (sem.semester=="Agu")).astype(int)
S = [fit(sem,"tpt",["infl","ln_ump"],"fe","t"), fit(sem,"tpt",["infl","ln_ump"],"twfe","t")]
tS = table(S, ["(1) FE","(2) Two-way FE (periode)"]); res["Tabel4_Semesteran"] = tS.reset_index()
print("\n"+"="*78, "\n6. PANEL SEMESTERAN (Agu 2020 - Agu 2025; inflasi = kumulatif 6 bln terakhir)\n", "="*78, sep=""); print(tS.to_string())

# ---------------- Interaksi pasca-pandemi ----------------
df["ump_x_post"] = df.ln_ump*df.post_covid; df["kaitz_x_post"] = df.kaitz*df.post_covid; df["infl_x_post"] = df.inflasi*df.post_covid
I = [fit(df,"tpt",["inflasi","ln_ump","ump_x_post"],"twfe"), fit(df,"tpt",["inflasi","kaitz","kaitz_x_post"],"twfe"),
     fit(df,"tpt",["inflasi","infl_x_post","ln_ump"],"twfe")]
tI = table(I, ["(1) UMP x pasca-2021","(2) Kaitz x pasca-2021","(3) Inflasi x pasca-2021"]); res["Tabel5_Interaksi"] = tI.reset_index()
print("\n"+"="*78, "\n7. INTERAKSI: apakah efek berubah pasca-pandemi (2022-2025)?\n", "="*78, sep=""); print(tI.to_string())

def lincom(m, names):
    c = np.array([1.0 if v in names else 0.0 for v in m.params.index]); est = c @ m.params.values
    se = float(np.sqrt(c @ m.cov.values @ c)); p = 2*(1 - stats.t.cdf(abs(est/se), m._g-1)); return est, se, p
lc = []
for m, lab, nm in [(I[0],"Efek ln_UMP pasca-2021",["ln_ump","ump_x_post"]), (I[1],"Efek Kaitz pasca-2021",["kaitz","kaitz_x_post"]),
                   (I[2],"Efek inflasi pasca-2021",["inflasi","infl_x_post"])]:
    e_, s_, p_ = lincom(m, nm); lc.append([lab, round(e_,4), round(s_,4), round(p_,4)])
lc = pd.DataFrame(lc, columns=["Kombinasi linear","Koef","SE","p-value"]); print("\nUji kombinasi linear (efek total pasca-pandemi):\n", lc.to_string(index=False))
res["Tabel5b_Lincom"] = lc

# ---------------- Dinamis: Anderson-Hsiao (first-difference IV) ----------------
dy = df.copy()
dy["d_tpt"] = dy.groupby("provinsi")["tpt"].diff(); dy["d_tpt_l1"] = dy.groupby("provinsi")["d_tpt"].shift(1)
dy["tpt_l2"] = dy.groupby("provinsi")["tpt"].shift(2)
for c in XA: dy["d_"+c] = dy.groupby("provinsi")[c].diff()
dy = dy.dropna(subset=["d_tpt","d_tpt_l1","tpt_l2","d_inflasi","d_ln_ump"])
Dm = pd.get_dummies(dy["tahun"], prefix="y", drop_first=True, dtype=float)
ex = pd.concat([dy[["d_inflasi","d_ln_ump"]], Dm], axis=1)
ah = IV2SLS(dy["d_tpt"], ex, dy[["d_tpt_l1"]], dy[["tpt_l2"]]).fit(cov_type="clustered", clusters=dy["provinsi"])
fs = ah.first_stage.diagnostics
print("\n"+"="*78, "\n8. MODEL DINAMIS - Anderson-Hsiao (Delta TPT; instrumen = TPT t-2), N=%d\n"%ah.nobs, "="*78, sep="")
ahT = pd.DataFrame({"koef": ah.params, "SE": ah.std_errors, "p": ah.pvalues}).round(4); print(ahT)
print("F first-stage (instrumen kuat jika >10): %.2f" % fs.loc["d_tpt_l1","f.stat"])
res["Tabel6_Dinamis_AH"] = ahT.reset_index()

# ---------------- Dinamis semesteran (Anderson-Hsiao, instrumen TPT t-2 & t-3) ----------------
sm_ = sem.sort_values(["provinsi","t"]).copy()
sm_["d_tpt"] = sm_.groupby("provinsi")["tpt"].diff(); sm_["d_tpt_l1"] = sm_.groupby("provinsi")["d_tpt"].shift(1)
sm_["z2"] = sm_.groupby("provinsi")["tpt"].shift(2); sm_["z3"] = sm_.groupby("provinsi")["tpt"].shift(3)
for c in ["infl","ln_ump"]: sm_["d_"+c] = sm_.groupby("provinsi")[c].diff()
sm_ = sm_.dropna(subset=["d_tpt","d_tpt_l1","z2","z3","d_infl","d_ln_ump"])
Pm = pd.get_dummies(sm_["t"], prefix="p", drop_first=True, dtype=float)
ahs = IV2SLS(sm_["d_tpt"], pd.concat([sm_[["d_infl","d_ln_ump"]], Pm], axis=1), sm_[["d_tpt_l1"]], sm_[["z2","z3"]]).fit(cov_type="clustered", clusters=sm_["provinsi"])
print("\n"+"="*78, "\n8b. DINAMIS SEMESTERAN - Anderson-Hsiao (instrumen TPT t-2, t-3), N=%d\n"%ahs.nobs, "="*78, sep="")
ahsT = pd.DataFrame({"koef": ahs.params, "SE": ahs.std_errors, "p": ahs.pvalues}).round(4)
print(ahsT.loc[["d_tpt_l1","d_infl","d_ln_ump"]])
print("F first-stage: %.2f | Uji over-id (Wooldridge robust): stat=%.3f, p=%.3f" % (ahs.first_stage.diagnostics.loc["d_tpt_l1","f.stat"], ahs.wooldridge_overid.stat, ahs.wooldridge_overid.pval))
res["Tabel6b_Dinamis_Sem"] = ahsT.reset_index()

# ---------------- Umur (nasional, deskriptif) ----------------
a = age[age.umur!="Total"].copy(); a["periode"] = a.tahun.astype(str)+" "+a.semester
tot = age[age.umur=="Total"].set_index(["tahun","semester"])["jumlah"]
a["total"] = a.apply(lambda r: tot[(r.tahun, r.semester)], axis=1)
a["pangsa_total"] = a.jumlah/a.total*100
a["pct_tidak_pernah_kerja"] = a.tidak_pernah_bekerja/a.jumlah*100
muda = a[a.umur.isin(["15-19","20-24"])].groupby(["tahun","semester"])["jumlah"].sum()
agt = pd.DataFrame({"jumlah_pengangguran": tot, "usia_15_24": muda}); agt["pangsa_15_24_%"] = (agt.usia_15_24/agt.jumlah_pengangguran*100).round(1)
nv = a[a.umur.isin(["15-19","20-24"])].groupby(["tahun","semester"])["tidak_pernah_bekerja"].sum()
agt["15_24_tidak_pernah_kerja_%"] = (nv/muda*100).round(1)
agt = agt.reset_index(); print("\n"+"="*78, "\n9. PENGANGGURAN MENURUT UMUR (NASIONAL, deskriptif)\n", "="*78, sep=""); print(agt.to_string(index=False))
res["Umur_Nasional"] = agt
chg = a[a.semester=="Agu"].pivot(index="umur", columns="tahun", values="jumlah"); chg["perubahan_2021_2025_%"] = ((chg[2025]/chg[2021]-1)*100).round(1)
print("\nPerubahan jumlah pengangguran per kelompok umur (Agustus 2021 -> Agustus 2025):\n", chg.to_string())
res["Umur_Perubahan"] = chg.reset_index()

# ---------------- Gambar ----------------
yr = df.groupby("tahun")[["tpt","inflasi","kaitz"]].mean()
fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
ax[0].plot(yr.index, yr.tpt, marker="o"); ax[0].set_title("Rata-rata TPT provinsi (%)")
ax[1].plot(yr.index, yr.inflasi, marker="o", color="tab:red"); ax[1].set_title("Rata-rata inflasi provinsi, Des-Des (%)")
k = yr.kaitz.dropna(); ax[2].plot(k.index, k.values, marker="o", color="tab:green"); ax[2].set_title("Rata-rata Kaitz Index (2023 n/a)")
for x in ax: x.grid(alpha=.3)
plt.tight_layout(); plt.savefig(D/"fig1_tren.png", dpi=150); plt.close()
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
pv = a[a.semester=="Agu"].pivot(index="umur", columns="tahun", values="jumlah")/1e6
pv.plot(kind="bar", ax=ax[0]); ax[0].set_title("Pengangguran per kelompok umur, Agustus (juta orang)"); ax[0].set_xlabel("")
ax[1].plot(range(len(agt)), agt["pangsa_15_24_%"], marker="o"); ax[1].set_xticks(range(len(agt)))
ax[1].set_xticklabels([f"{t}\n{s}" for t, s in zip(agt.tahun, agt.semester)], fontsize=8); ax[1].set_title("Pangsa usia 15-24 thd total pengangguran (%)"); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig(D/"fig2_umur.png", dpi=150); plt.close()

with pd.ExcelWriter(D/"hasil_analisis.xlsx") as xw:
    for k_, v in res.items(): v.to_excel(xw, sheet_name=k_[:31], index=False)
print("\nSelesai. File: hasil_analisis.xlsx, fig1_tren.png, fig2_umur.png")
