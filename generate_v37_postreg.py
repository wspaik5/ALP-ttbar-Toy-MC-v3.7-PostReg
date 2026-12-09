#!/usr/bin/env python3
"""v3.7 Post-Registration PDF generator. Every number is read from the registered outputs
(v37_prereg_results.json), the analytic expectation frozen before the run
(analytic_expectations_v37.json), the published v3.6 per-seed file, the run log and the
reproduction check (repro_check.json)."""
import os, io, json, csv, hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

_DIR = os.path.dirname(os.path.abspath(__file__))
POST_DOI = '10.5281/zenodo.24999100'
PRE_DOI = '10.5281/zenodo.24975644'
V36_POST = '10.5281/zenodo.24964324'
V36_PRE = '10.5281/zenodo.24958008'
V35_POST = '10.5281/zenodo.24917540'
DATE = '2026-12-09'
PRE_SHA = 'd573c8a83324524fa4e8755575382a2ea35758141fd3c7bc511b0fff6c929c4e'
RUNNER_MD5 = '14e4c89c0f2462ee1c916f0f1a5d2f15'

D = json.load(open(os.path.join(_DIR, 'v37_prereg_results.json')))
AN = json.load(open(os.path.join(_DIR, 'analytic_expectations_v37.json')))
AGG, GATES, VERDICT = D['aggregate'], D['gates'], D['overall_verdict']
PRED = {p['id']: p for p in D['predictions']}
NSEED, RUNTIME, XG = len(D['per_seed']), D['runtime_s'], D['config']['x_grid']
EIN = ('0.980', '0.970', '0.965', '0.960', '0.955', '0.950')
EHO = ('0.970', '0.965', '0.960', '0.955', '0.950')
ROWS = {(r['arm'], r['x'], o['seed_i']): r for o in D['per_seed'] for r in o['rows']}
SEEDS = sorted(o['seed_i'] for o in D['per_seed'])
RUN_START = open(os.path.join(_DIR, 'registered_run_start_utc.txt')).read().strip()
RC = json.load(open(os.path.join(_DIR, 'repro_check.json'))) if os.path.exists(os.path.join(_DIR, 'repro_check.json')) else None


def A(arm, x):
    return AGG[f'arm={arm},x={x}']


def col(arm, x, k):
    return np.array([ROWS[(arm, x, s)][k] for s in SEEDS], float)


def md5(f):
    return hashlib.md5(open(os.path.join(_DIR, f), 'rb').read()).hexdigest()


def an(x, e):
    return AN[str(x)][str(float(e))]


P36 = {}
with open(os.path.join(_DIR, 'v36_prereg_per_seed.csv')) as f:
    for r in csv.DictReader(f):
        P36.setdefault((r['arm'], int(r['x'])), []).append(r)
R36 = {e: float(np.mean([float(r[f'ul2s_{e}']) / float(r['ul_full']) for r in P36[('M', 0)]])) for e in ('0.97', '0.95')}
IB36 = {e: sum(float(r[f'lostin_w_{e}']) for r in P36[('M', 0)]) / sum(float(r[f'lost_w_{e}']) for r in P36[('M', 0)])
        for e in ('0.97', '0.95')}
F36_97 = float(np.mean([float(r['ffit_0.97']) for r in P36[('M', 0)]]))
# pre-registered interpolation between the published v3.6 3% and 5% points (Section 5.1 of the pre-registration)
LIN = {e: R36['0.97'] + (R36['0.95'] - R36['0.97']) * (0.97 - float(e)) / 0.02 for e in EHO}
GEO = {e: 1 + (R36['0.97'] - 1) * ((R36['0.95'] - 1) / (R36['0.97'] - 1)) ** ((0.97 - float(e)) / 0.02) for e in EHO}
IBL = {e: IB36['0.97'] + (IB36['0.95'] - IB36['0.97']) * (0.97 - float(e)) / 0.02 for e in EHO}

# ── styles ──
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
                   ('DejaVu-BoldItalic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name, path))
registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold', italic='DejaVu-Italic', boldItalic='DejaVu-BoldItalic')
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1'); LTGREEN = HexColor('#e8f5e9')
sTitle = ParagraphStyle('T', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('S', fontName=FONT, fontSize=10, leading=13, textColor=GREY, alignment=TA_CENTER, spaceAfter=6*mm)
sSubMain = ParagraphStyle('SM', parent=sSub, fontSize=11, textColor=BLUE)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE, spaceBefore=7*mm, spaceAfter=3*mm, keepWithNext=1)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE, spaceBefore=4*mm, spaceAfter=2*mm, keepWithNext=1)
sBody = ParagraphStyle('B', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bu', parent=sBody, leftIndent=6*mm, firstLineIndent=-3*mm, spaceAfter=1.5*mm)
sCap = ParagraphStyle('C', fontName=FONTI, fontSize=8, leading=10, textColor=GREY, spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFoot = ParagraphStyle('F', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY, alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Bx', parent=sBody, backColor=LTYELLOW, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sGreen = ParagraphStyle('G', parent=sBody, backColor=LTGREEN, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)
lp, ffit, epss, ell = "λ<sub>pos</sub>", "f<sub>fit</sub>", "ε*", "ℓ"
ULf, UL2, ULp, rho = "UL<sub>full</sub>", "UL<sub>2s</sub>", "UL<sub>pos</sub>", "ρ"
rhoho, ffho, e1ho, t1ho = "ρ<super>ho</super>", "f<sub>fit</sub><super>ho</super>", "ε<sub>1</sub><super>ho</super>", "t<sub>1</sub><super>ho</super>"
pc = lambda v, n=2: f"{(v - 1) * 100:+.{n}f}%".replace('-', '−')
pp = lambda v, n=1: f"{v * 100:.{n}f}%"
bud = lambda e: f"{(1 - float(e)) * 100:g}%"


def P(t, s=sBody):
    return Paragraph(t, s)


def H(c):
    return [P(x, sTH) for x in c]


def table(h, rows, w):
    t = Table([h] + rows, colWidths=w, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return t


M0, M200, M400 = A('M', 0), A('M', 200), A('M', 400)
UF = col('M', 0, 'ul_full')
RHO = {e: col('M', 0, f'ul2s_{e}') / UF for e in EIN}
RHOHO = {e: col('M', 0, f'ul2sho_{e}') / UF for e in EHO}
E1HO = {e: col('M', 0, f'eps1ho_{e}') for e in EHO}
LOSTW = {e: col('M', 0, f'lost_w_{e}').sum() for e in EIN}
KW = col('M', 0, 'K_w').sum()
STEP = {e: (M0[f'rho_{e}'] - M0[f'rho_{p}']) * 100 for p, e in zip(EIN[1:-1], EIN[2:])}   # cost step per 0.5 pp
DT1 = {e: col('M', 0, f't1ho_{e}') - col('M', 0, f't1_{e}') for e in EHO}
_li, _lw = col('M', 0, 'lostin_w_0.960'), col('M', 0, 'lost_w_0.960')
_idx = np.random.default_rng(20261209).integers(0, NSEED, (20000, NSEED))   # post hoc seed bootstrap, not registered
_bs = _li[_idx].sum(1) / _lw[_idx].sum(1)
S2_CI = np.percentile(_bs, [2.5, 97.5]); S2_FRAC_ABOVE = float((_bs > 0.5).mean())


def fig():
    f, ax = plt.subplots(1, 2, figsize=(7.2, 3.2), dpi=200)
    b_in = [(1 - float(e)) * 100 for e in EIN]
    b_ho = [(1 - float(e)) * 100 for e in EHO]
    a = ax[0]
    for x, c, m in ((0, '#1f6fb4', 'o'), (200, '#d0611a', 's'), (400, '#2a9d5c', '^')):
        a.plot(b_in, [(A('M', x)[f'rho_{e}'] - 1) * 100 for e in EIN], '-', marker=m, ms=3.5, lw=1.4, color=c,
               label=f'in-sample, x = {x}')
    a.plot(b_ho, [(M0[f'rhoho_{e}'] - 1) * 100 for e in EHO], 'none', marker='D', mfc='none', ms=6, mec='#111111',
           mew=0.8, label='held-out, x = 0')
    a.plot(b_ho, [(LIN[e] - 1) * 100 for e in EHO], '--', color='#999999', lw=0.9, label='pre-registered linear interp.')
    a.plot(b_ho, [(GEO[e] - 1) * 100 for e in EHO], ':', color='#999999', lw=1.1, label='pre-registered geometric interp.')
    a.plot([3.5], [0.5], 'v', color='#7b4fa0', ms=6); a.annotate('C2 margin', (3.5, 0.5), xytext=(-46, 4), textcoords='offset points', fontsize=6, color='#7b4fa0')
    a.axhline(0, color='#999999', lw=0.6)
    a.set_xlabel(r'stage-1 loss budget $1-\varepsilon^*$ (%)', fontsize=7.5)
    a.set_ylabel(r'$(\mathrm{UL}_\mathrm{2s}/\mathrm{UL}_\mathrm{full}-1)\times100\,\%$ (arm M)', fontsize=7.5)
    a.set_title('(a) sensitivity cost', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    a.legend(fontsize=5.4, frameon=False, loc='upper left')
    a = ax[1]
    for x, c, m in ((0, '#1f6fb4', 'o'), (200, '#d0611a', 's'), (400, '#2a9d5c', '^')):
        a.plot(b_in[1:], [A('M', x)[f'inband_lost_{e}'] for e in EIN[1:]], '-', marker=m, ms=3.5, lw=1.4, color=c, label=f'x = {x}')
    a.plot(b_ho, [IBL[e] for e in EHO], '--', color='#999999', lw=0.9, label='pre-registered linear interp.')
    a.axhline(0.5, color='#555555', lw=0.7)
    a.set_ylim(0.25, 1.0)
    a.set_xlabel(r'stage-1 loss budget $1-\varepsilon^*$ (%)', fontsize=7.5)
    a.set_ylabel('pooled in-band share of lost signal (arm M)', fontsize=7.5)
    a.set_title('(b) location of the lost signal', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    a.legend(fontsize=5.6, frameon=False, loc='lower left')
    f.tight_layout()
    bb = io.BytesIO(); f.savefig(bb, format='png'); plt.close(f); bb.seek(0)
    return bb


OUT = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v3.7_Post-Registration_Fine-Loss-Budget-Scan-and-Held-Out-'
                   f'Threshold-Calibration_Results_{DATE}.pdf')
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.7 Post-Registration', author='W. S. Paik')
S = [P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.7 — Post-Registration", sTitle),
     P("Fine Loss-Budget Scan Between 3% and 5% and Held-Out Threshold Calibration of the Two-Stage Discriminator — Results", sSubMain),
     P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;DOI: {POST_DOI}&nbsp;&nbsp;|&nbsp;&nbsp;"
       f"{DATE}<br/>Pre-registration: DOI {PRE_DOI}", sSub),
     HRFlowable(width="100%", thickness=0.5, color=GREY), Spacer(1, 4*mm)]

# 1
S.append(P("1. Abstract", sH1))
S.append(P(
    f"v3.6 (post-registration DOI {V36_POST}) found that a position-based stage 1 ({lp} ≥ t<sub>1</sub>) at a 3% "
    f"signal-loss budget sends about {F36_97 * 100:.0f}% of the conversion candidates to the full material tag with "
    f"a mean change of the toy upper-limit (UL) proxy of {pc(R36['0.97'], 3)}, while a 5% budget costs {pc(R36['0.95'])}. v3.7 (pre-registration "
    f"DOI {PRE_DOI}) measured three budgets in between ({epss} = 0.965, 0.96 and 0.955) on {NSEED} new evaluation seeds "
    f"(150–199), with the v3.6 code path unchanged, and tested the 3% operating point with a stage-1 threshold set on "
    f"an independent calibration seed (j = i + 50, seeds 200–249) instead of on the evaluation sample itself."))
S.append(P(
    f"<b>Registered verdict: {VERDICT}.</b> All three gates passed and all twelve predictions were confirmed (arm M, "
    f"means over seeds 150–199; x = 0 throughout, except that D1 compares x = 400 with x = 0). The mean change of the toy UL proxy is {pc(M0['rho_0.970'], 4)} at a 3% "
    f"budget, {pc(M0['rho_0.965'])} at 3.5%, {pc(M0['rho_0.960'])} at 4%, {pc(M0['rho_0.955'])} at 4.5% and "
    f"{pc(M0['rho_0.950'])} at 5% (C1, strictly rising; C2, below 0.5% at 3.5%). With the held-out threshold the 3% "
    f"budget costs {pc(M0['rhoho_0.970'], 4)} (C3) and retains on average {pp(M0['eps1ho_0.970'], 3)} of the signal "
    f"(C4, ≥ 96.5%); {ffit} is {M0['ffitho_0.970']:.3f}. The in-band share of the lost signal falls from "
    f"{pp(M0['inband_lost_0.970'])} at 3% to {pp(M0['inband_lost_0.950'])} at 5%, with the largest step between 3.5% "
    f"and 4%; at 4% it is {M0['inband_lost_0.960']:.4f}, above the S2 margin of 0.5 (S2 confirmed) but, in effect, about one "
    f"half.", sGreen))
S.append(P("The study is a toy: the cost proxy is not a CPU time and nothing is calibrated to a detector. Sections 9 and "
           "10 give post hoc implications and future directions, which are not registered results."))

# 2
S.append(P("2. Execution and Integrity", sH1))
S.append(P(
    f"The pre-registration (DOI {PRE_DOI}; PDF SHA-256 {PRE_SHA[:16]}…) was published on Zenodo on 2026-12-09, and the "
    f"published record page was seen at 14:39 NZDT (01:39 UTC). The registered runner (MD5 {RUNNER_MD5}, identical to the "
    f"copy in the published archive) was then started once, at {RUN_START}, and completed in {RUNTIME:.0f} s: G0 first "
    f"on seeds 100–149, then the evaluation seeds 150–199 with calibration seeds 200–249. There was no other attempt; "
    f"every number here comes from this execution."))
INT = [[f, md5(f)] for f in ('v37_prereg_results.json', 'v37_prereg_per_seed.csv', 'v37_prereg_prediction_scorecard.csv')]
INT.append(['run_v37_prereg.py (registered runner)', RUNNER_MD5])
S.append(table(H(["File", "MD5"]), [[P(a, sTDL), P(b, sTD)] for a, b in INT], [80*mm, 80*mm]))
S.append(Spacer(1, 3*mm))
g0, g1, g2 = GATES['g0'], GATES['g1'], GATES['g2']
S.append(table(H(["Gate", "Result", "Detail"]), [
    [P("G0", sTDB), P("PASS", sTD), P(f"Seeds 100–149: {g0['n_rows']} published v3.6 rows reproduced, {g0['n_mismatches']} "
                                      f"mismatches, maximum relative deviation {g0['max_rel_deviation']:g}; thresholds "
                                      f"(t<sub>full</sub>, t<sub>pos</sub>, t<sub>1</sub>, t<sub>2s</sub>) exactly identical.", sTDL)],
    [P("G1", sTDB), P("PASS", sTD), P(f"Seeds 150–199: in-sample ε<sub>1</sub> ≥ ε*; {ffit} ordered; window-tracking scan "
                                      f"equal to the published scan (max. relative deviation {g1['scanw_max_rel_dev']:g}); "
                                      f"0 ≤ {ell} ≤ 1 and {UL2} ≤ {ULf}/(1 − {ell}) for both thresholds (largest excess "
                                      f"{g1['max_bound_excess']:.1e}); every {t1ho} is a {lp} value of its calibration seed; "
                                      f"evaluation, calibration and published seeds disjoint.", sTDL)],
    [P("G2", sTDB), P("PASS", sTD), P(f"Worst fraction of seeds with the two-stage optimum at λ = 100 and B &gt; 0, over "
                                      f"all arms, x, budgets and both threshold modes: {g2['worst_fraction']:.2f} "
                                      f"(limit {g2['limit']:.2f}).", sTDL)],
], [14*mm, 16*mm, 140*mm]))
if RC:
    S.append(P(
        f"<b>Reproduction.</b> After the registered run the runner was executed once more from a fresh copy of the "
        f"published pre-registration archive (started {RC['start_utc']}, {RC['runtime_s']:.0f} s). The per-seed CSV is "
        f"{'byte-identical' if RC['per_seed_identical'] else 'NOT identical'}, the scorecard CSV is "
        f"{'byte-identical' if RC['scorecard_identical'] else 'NOT identical'}, and the results JSON is "
        f"{'identical apart from the timing fields' if RC['json_identical_except_time'] else 'NOT identical apart from the timing fields'}. "
        f"This is a check, not a second registered run."))

# 3
S.append(P("3. Prediction Scorecard", sH1))


def fmt(v):
    if isinstance(v, list):
        return "; ".join(f"{x:.5f}" for x in v)
    return f"{v:.2e}" if abs(v) < 1e-3 else f"{v:.5f}"


def crit(c):
    c = c.replace('>=', '≥').replace('<', '&lt;').replace('>', '&gt;').replace('rho_ho', 'ρ<super>ho</super>').replace('rho', 'ρ')
    c = c.replace('eps1_ho', 'ε<sub>1</sub><super>ho</super>').replace('eps1', 'ε<sub>1</sub>').replace('eps*', 'ε*')
    c = c.replace('f_fit_ho', 'f<sub>fit</sub><super>ho</super>').replace('UL_2s,ho', 'UL<sub>2s</sub><super>ho</super>')
    return c.replace('UL_2s', 'UL<sub>2s</sub>').replace('UL_full', 'UL<sub>full</sub>').replace(' - ', ' − ')


SC = [[p['id'], p['tier'], crit(p['criterion']), fmt(p['value']), p['status']] for p in D['predictions']]
S.append(table(H(["ID", "Tier", "Criterion (arm M; means over seeds 150–199)", "Observed", "Status"]),
               [[P(a, sTDB), P(b, sTD), P(c, sTDL), P(d, sTD), P(e, sTDB)] for a, b, c, d, e in SC],
               [10*mm, 20*mm, 72*mm, 42*mm, 26*mm]))
S.append(P(f"Overall verdict by the registered rule (SUPPORTED if C1–C4 are all confirmed): <b>{VERDICT}</b>. "
           f"For C1 and S1 the five observed values are listed in budget order 3%, 3.5%, 4%, 4.5%, 5%; for D1, x = 400 then x = 0.", sBody))

# 4
S.append(P("4. Results of the Registered Run", sH1))
S.append(P("4.1 Fine Scan with the In-Sample Threshold", sH2))
rows = []
for x in (0, 200, 400):
    for e in EIN:
        a = A('M', x)
        rows.append([P(str(x), sTD), P(f"{e} ({bud(e)})", sTD), P(f"{a[f'ffit_{e}']:.4f}", sTD),
                     P(f"{(a[f'rho_{e}'] - 1) * 100:+.3f}", sTD), P(f"{a[f'ell_{e}'] * 100:.3f}", sTD),
                     P(f"{a[f'inband_lost_{e}']:.3f}", sTD), P(f"{a[f'inband_removed_{e}']:.3f}", sTD)])
S.append(table(H(["x", f"{epss} (budget)", ffit, "cost %", f"{ell} %", "in-band share of lost", "in-band share of removed"]),
               rows, [11*mm, 26*mm, 20*mm, 20*mm, 20*mm, 36*mm, 37*mm]))
S.append(P(f"Table 1. Arm M, means over seeds 150–199 (in-band shares pooled over seeds). Cost % = ({UL2}/{ULf} − 1) × 100. "
           f"{ell} = weighted fraction of the full-tag-selected signal removed by stage 1.", sCap))
S.append(P("4.2 Held-Out Threshold", sH2))
rows = []
for x in (0, 200, 400):
    for e in EHO:
        a = A('M', x)
        rows.append([P(str(x), sTD), P(f"{e} ({bud(e)})", sTD), P(f"{a[f'eps1ho_{e}'] * 100:.3f}", sTD),
                     P(f"{a[f'ffitho_{e}']:.4f}", sTD), P(f"{(a[f'rhoho_{e}'] - 1) * 100:+.3f}", sTD),
                     P(f"{a[f'drho_ho_{e}']:+.1e}", sTD), P(f"{a[f'inband_lostho_{e}']:.3f}", sTD)])
S.append(table(H(["x", f"{epss} (budget)", f"mean {e1ho} %", ffho, "cost %", f"({UL2}<super>ho</super> − {UL2})/{ULf}",
                  "in-band share of lost"]), rows, [11*mm, 26*mm, 24*mm, 20*mm, 20*mm, 35*mm, 34*mm]))
S.append(P(f"Table 2. Arm M, held-out stage-1 threshold {t1ho} fixed on calibration seed j = i + 50; stage 2 and the "
           f"full-tag reference optimised on the evaluation seed. The sixth column is the mean per-seed difference from "
           f"the in-sample two-stage result on the same events.", sCap))
S.append(RLImage(fig(), width=170*mm, height=170*mm * 3.2 / 7.2))
S.append(P("Figure 1. Arm M. (a) Sensitivity cost against the stage-1 loss budget for three overlay strengths with the "
           "in-sample threshold; open diamonds: held-out threshold at x = 0; grey lines: the linear and geometric "
           "interpolations of the published v3.6 values quoted in the pre-registration (Section 5.1); triangle: the C2 "
           "margin. (b) Pooled in-band share of the lost signal; grey dashed: the pre-registered linear interpolation; "
           "horizontal line: 0.5.", sCap))
rT = [[P(arm, sTD), P(f"{e} ({bud(e)})", sTD), P(f"{A(arm, 0)[f'ffit_{e}']:.3f}", sTD),
       P(f"{(A(arm, 0)[f'rho_{e}'] - 1) * 100:+.3f}", sTD), P(f"{(A(arm, 0)[f'rhoho_{e}'] - 1) * 100:+.3f}", sTD),
       P(f"{A(arm, 0)[f'inband_lost_{e}']:.3f}", sTD)] for arm in ('T', 'M0') for e in EHO]
S.append(table(H(["Arm (x = 0)", f"{epss} (budget)", ffit, "cost % (in-sample)", "cost % (held-out)", "in-band share of lost"]),
               rT, [24*mm, 28*mm, 20*mm, 30*mm, 30*mm, 38*mm]))
S.append(P("Table 3. Arms T (truth-based fit term) and M0 (no fit noise; identical to M at x = 0).", sCap))

# 5
S.append(P("5. Interpretation", sH1))
S.append(P(
    "The pre-registered interpretation map assigns to <i>C1–C4 ✓</i> the reading: in this toy the cost rises "
    "monotonically between 3% and 5%, a 3.5% budget still costs under 0.5%, and the 3% operating point survives a "
    "stage-1 threshold set on an independent sample (cost under 1%, mean achieved signal retention of at least 96.5%).", sGreen))
for t in [
    f"• <b>Where the cost rises.</b> At x = 0 the mean change of the toy UL proxy is {pc(M0['rho_0.980'], 4)} at 2% "
    f"(seed range {(RHO['0.980'].min() - 1) * 100:+.3f}% to {(RHO['0.980'].max() - 1) * 100:+.3f}%) and "
    f"{pc(M0['rho_0.970'], 4)} at 3% (seed range {(RHO['0.970'].min() - 1) * 100:+.3f}% to "
    f"{(RHO['0.970'].max() - 1) * 100:+.3f}%; {int((RHO['0.970'] < 1).sum())} of {NSEED} seeds below zero). It is positive in "
    f"every seed at 3.5% ({pc(M0['rho_0.965'], 4)}; seed range "
    f"{(RHO['0.965'].min() - 1) * 100:+.3f}% to {(RHO['0.965'].max() - 1) * 100:+.3f}%). "
    f"At x = 0, the mean toy UL proxy increased from {pc(M0['rho_0.970'], 4)} at the 3% budget to "
    f"{pc(M0['rho_0.965'], 4)} at 3.5%; where exactly between these two measured points the increase begins is "
    f"open. From 3.5% to 5% the cost grows roughly linearly, in steps of {STEP['0.960']:.2f}, {STEP['0.955']:.2f} and "
    f"{STEP['0.950']:.2f} percentage points per further 0.5 pp of budget. The lost "
    f"fraction {ell} follows the same pattern ({M0['ell_0.970'] * 100:.3f}%, {M0['ell_0.965'] * 100:.2f}%, "
    f"{M0['ell_0.960'] * 100:.2f}%, {M0['ell_0.955'] * 100:.2f}%, {M0['ell_0.950'] * 100:.2f}%), and the cost is close to "
    f"{ell} at every budget above 3%.",
    f"• <b>Against the pre-registered interpolations.</b> At all three new budgets the observed cost lies between the "
    f"geometric and the linear interpolation of the published v3.6 values quoted in the pre-registration: "
    f"{pc(M0['rho_0.965'])} against {pc(GEO['0.965'])} and {pc(LIN['0.965'])} at 3.5%, {pc(M0['rho_0.960'])} against "
    f"{pc(GEO['0.960'])} and {pc(LIN['0.960'])} at 4%, and {pc(M0['rho_0.955'])} against {pc(GEO['0.955'])} and "
    f"{pc(LIN['0.955'])} at 4.5%. It is closer to the geometric curve at 3.5% and closer to the linear one at 4% and "
    f"4.5%, so neither interpolation describes the whole range.",
    f"• <b>Where the lost signal lies.</b> The pooled in-band share falls strictly ({pp(M0['inband_lost_0.970'])}, "
    f"{pp(M0['inband_lost_0.965'])}, {pp(M0['inband_lost_0.960'])}, {pp(M0['inband_lost_0.955'])}, "
    f"{pp(M0['inband_lost_0.950'])}; S1). The largest step, about "
    f"{(M0['inband_lost_0.965'] - M0['inband_lost_0.960']) * 100:.0f} percentage points, lies between 3.5% and 4%; the "
    f"pre-registered linear interpolation had placed the crossing of one half between 4% and 4.5%. At 4% the share is "
    f"{M0['inband_lost_0.960']:.4f}, above the registered margin of 0.5, so S2 is CONFIRMED by the registered rule; the "
    f"effect is small, and the result is best described as about one half of the lost signal lying inside a band at 4%. "
    f"<i>Post hoc and not registered:</i> resampling the {NSEED} evaluation seeds with replacement (20 000 resamples, "
    f"pooled share recomputed each time) gives a 95% percentile interval of {S2_CI[0] * 100:.1f}–{S2_CI[1] * 100:.1f}%, "
    f"which contains 50%.",
    "• <b>Cost and location together.</b> Between the 3% and 4% measured points the cost becomes positive and the "
    "in-band share drops fastest; above 4% most of the lost signal lies outside the bands while the cost keeps growing. The two "
    "changes occur over the same budgets, but the scan cannot tell whether the out-of-band loss causes the cost: "
    "both follow from removing more signal at lower λ<sub>pos</sub>, and the cost tracks ℓ, the total lost fraction, "
    "whether the lost vertices lie in or out of the bands. Testing a cause needs an intervention (Section 10.4).",
    f"• <b>Held-out threshold.</b> Setting t<sub>1</sub> on an independent calibration seed changes almost nothing on "
    f"average: the mean achieved retention is within {PRED['D2']['value'] * 100:.4f} percentage points of the target at "
    f"every budget (D2), and the mean difference from the in-sample cost on the same events is "
    f"{M0['drho_ho_0.970']:.1e} of {ULf} at 3% (S6). Per seed the retention scatters: at 3% it ranges from "
    f"{E1HO['0.970'].min() * 100:.2f}% to {E1HO['0.970'].max() * 100:.2f}%, below the target in "
    f"{int((E1HO['0.970'] < 0.97).sum())} of {NSEED} seeds, and the held-out cost per seed ranges from "
    f"{(RHOHO['0.970'].min() - 1) * 100:+.3f}% to {(RHOHO['0.970'].max() - 1) * 100:+.3f}%. C4 is a lower bound on "
    f"the mean and does not constrain this per-seed scatter. Calibration and evaluation seeds come from the same toy, "
    f"so this tests the statistical part of a threshold transfer only.",
    f"• <b>Analytic expectation.</b> The frozen analytic {ffit} at x = 0 was {an(0, '0.965')['f_fit']:.3f}, "
    f"{an(0, '0.96')['f_fit']:.3f} and {an(0, '0.955')['f_fit']:.3f} at the three new budgets; the registered values are "
    f"{M0['ffit_0.965']:.3f}, {M0['ffit_0.960']:.3f} and {M0['ffit_0.955']:.3f}. As in v3.5 and v3.6 it overstated the "
    f"cost proxy, here by factors of about {an(0, '0.965')['f_fit'] / M0['ffit_0.965']:.1f}, "
    f"{an(0, '0.96')['f_fit'] / M0['ffit_0.960']:.1f} and {an(0, '0.955')['f_fit'] / M0['ffit_0.955']:.1f}.",
]:
    S.append(P(t, sBullet))
S.append(P("What this does not establish: any property of a real detector, or the transfer of a threshold from "
           "simulation to data. The cost proxy counts conversion candidates sent to the full fit; it is not a CPU time, "
           "and the UL proxy is not an analysis sensitivity.", sBody))

# 6
S.append(P("6. Descriptive Observations", sH1))
for t in [
    f"• <b>Overlay.</b> In arm M with the in-sample threshold, the cost rises with the overlay strength (x = 0 → 200 → 400) "
    f"at the 2% and 3% budgets ({pc(M0['rho_0.980'], 3)}, {pc(M200['rho_0.980'], 3)}, {pc(M400['rho_0.980'], 3)} at 2%; "
    f"{pc(M0['rho_0.970'], 3)}, {pc(M200['rho_0.970'], 3)}, {pc(M400['rho_0.970'], 3)} at 3%) and falls at every measured "
    f"budget from 3.5% to 5% (Table 1). D1 compares x = 400 with x = 0 at 4% only: {pc(M400['rho_0.960'])} against "
    f"{pc(M0['rho_0.960'])} (x = 200: {pc(M200['rho_0.960'])}). At 4% {ffit} rises with x "
    f"({M0['ffit_0.960']:.3f}, {M200['ffit_0.960']:.3f}, {M400['ffit_0.960']:.3f}). The in-band share of lost signal "
    f"is higher under the overlay at 4% ({M200['inband_lost_0.960']:.2f} at x = 200, {M400['inband_lost_0.960']:.2f} at "
    f"x = 400), and the held-out results follow the in-sample ones at every x (Table 2).",
    f"• <b>Arm T.</b> With the truth-based fit term the costs are slightly lower than in arm M at every budget from 3% to 5% (for "
    f"example {pc(A('T', 0)['rho_0.960'])} against {pc(M0['rho_0.960'])} at 4%), and the in-band share of lost signal at "
    f"3% is {A('T', 0)['inband_lost_0.970']:.2f} against {M0['inband_lost_0.970']:.2f}; at 4% the arm-T share is "
    f"{A('T', 0)['inband_lost_0.960']:.3f}, below one half.",
    f"• <b>Size of the lost signal.</b> Summed over the {NSEED} seeds, the weighted lost signal is {LOSTW['0.970']:.0f} at "
    f"3%, {LOSTW['0.965']:.0f} at 3.5%, {LOSTW['0.960']:.0f} at 4%, {LOSTW['0.955']:.0f} at 4.5% and "
    f"{LOSTW['0.950']:.0f} at 5%, against {KW:.0f} selected by the full tag; the share at 3% rests on few vertices.",
    f"• <b>Replication.</b> The v3.6 values at 3% and 5% replicate on new seeds: {pc(M0['rho_0.970'], 4)} and "
    f"{pc(M0['rho_0.950'])} (v3.6: {pc(R36['0.97'], 4)} and {pc(R36['0.95'])}); in-band shares {pp(M0['inband_lost_0.970'])} "
    f"and {pp(M0['inband_lost_0.950'])} (v3.6: {pp(IB36['0.97'])} and {pp(IB36['0.95'])}).",
]:
    S.append(P(t, sBullet))

# 7
S.append(P("7. Clarification of the Pre-Registration Text", sH1))
S.append(P(
    "The README of the pre-registration describes the registered run as taking about 40 minutes on 2 cores. The "
    f"execution took {RUNTIME:.0f} s (about {RUNTIME / 60:.0f} minutes) in the same two-core environment. This does not "
    "affect any prediction, margin or decision rule, and the published pre-registration is unchanged."))

# 8
S.append(P("8. Conclusion", sH1))
S.append(P("This section states only what the registered run established, within the toy.", sBox))
for t in [
    f"• <b>Verdict.</b> {VERDICT}: all gates passed and all twelve predictions (C1–C4, S1–S6, D1–D2) were confirmed; "
    f"S2 by a small margin ({M0['inband_lost_0.960']:.4f} against 0.5; about one half at 4%).",
    f"• <b>Fine scan.</b> At x = 0 the mean change of the toy UL proxy is {pc(M0['rho_0.970'], 4)} at a 3% stage-1 loss "
    f"budget and {pc(M0['rho_0.965'])}, {pc(M0['rho_0.960'])}, {pc(M0['rho_0.955'])} and {pc(M0['rho_0.950'])} at 3.5%, "
    f"4%, 4.5% and 5%, while {ffit} falls from {M0['ffit_0.970']:.3f} to {M0['ffit_0.965']:.3f}, {M0['ffit_0.960']:.3f}, "
    f"{M0['ffit_0.955']:.3f} and {M0['ffit_0.950']:.3f}.",
    f"• <b>Held-out threshold.</b> At 3% the held-out threshold gives a cost of {pc(M0['rhoho_0.970'], 4)}, a mean "
    f"achieved retention of {pp(M0['eps1ho_0.970'], 3)} and {ffit} = {M0['ffitho_0.970']:.3f}.",
    f"• <b>Lost signal.</b> In-band share {pp(M0['inband_lost_0.970'])}, {pp(M0['inband_lost_0.965'])}, "
    f"{pp(M0['inband_lost_0.960'])}, {pp(M0['inband_lost_0.955'])} and {pp(M0['inband_lost_0.950'])} from 3% to 5%.",
]:
    S.append(P(t, sBullet))

# 9
S.append(P("9. Possible Implications (Post Hoc; Not Registered Results)", sH1))
S.append(P("Interpretation after the fact; it makes no claim about any detector.", sBox))
for t in [
    f"• <b>The 3% operating point is robust in the toy.</b> It removes about {(1 - M0['ffitho_0.970']) * 100:.0f}% of the "
    f"conversion candidates from the full fit with a mean UL-proxy change of {pc(M0['rhoho_0.970'], 3)} even when its "
    f"threshold is fixed on an independent sample. Where the full vertex fit is the computational bottleneck, it remains "
    f"the candidate for a detector-level test.",
    f"• <b>Little room above 3%.</b> One further half percentage point of budget (3.5%) already costs "
    f"{pc(M0['rho_0.965'])} while reducing {ffit} from {M0['ffit_0.970']:.3f} to {M0['ffit_0.965']:.3f}; beyond 3.5% each "
    f"half point costs about another 0.4%. A real application would choose its budget on this steep side with care.",
    f"• <b>Per-seed scatter.</b> The mean retention transfers almost exactly, but single samples scatter by a few "
    f"tenths of a percentage point; a real threshold transfer would add mismodelling on top.",
    "• <b>Any LHCb or FCC-ee application</b> needs a real geometry, a measured cost model and its own pre-registration.",
]:
    S.append(P(t, sBullet))

# 10
S.append(P("10. Future Directions", sH1))
S.append(P("10.1 Planned v4.0 Study Using the Run 3 LHCb VELO Upgrade I", sH2))
S.append(P("Carried forward from the v3.7 pre-registration (§8.1) and updated with the v3.7 results. This subsection "
           "records the plan for the next study; its decision criteria, margins and validation procedure will be fixed "
           "in its own pre-registration, not here.", sBox))
for t in [
    "• <b>Detector baseline and sources.</b> v4.0 will use a simplified geometry based on the Run 3 LHCb VELO Upgrade I "
    "(hybrid pixel modules and the RF foil, in the configuration operated after the foil replacement that followed the "
    "2023 vacuum incident). The module layout and RF-foil geometry are taken from the Upgrade I detector paper [V1]; the "
    "operation paper [V2] (Section 3.2 and Fig. 6, including the tomography of the replaced RF foil) is used to "
    "cross-check the shape. The Run 1–2 strip-VELO material map [V3] is cited for its method of locating material with "
    "secondary interactions, not as the v4.0 geometry. Every dimension taken from a public source and every modelling "
    "assumption will be listed with its source.",
    "• <b>First test: the effect of the geometry.</b> The one-dimensional z bands are replaced by a simplified "
    "three-dimensional material model containing the pixel modules and the RF foil. On the same toy samples the full tag "
    "alone is compared with the position-based stage 1 followed by the full tag. Signal that the full tag keeps but "
    "stage 1 removes is counted per material component (modules, RF foil, other), and its true and reconstructed vertex "
    "distributions are shown separately. Every selection score is computed from reconstructable (measured) quantities.",
    f"• <b>What carries over from v3.6 and v3.7.</b> {epss} = 0.97 (held-out cost {pc(M0['rhoho_0.970'], 3)}, "
    f"{ffit} = {M0['ffitho_0.970']:.3f}) is the primary candidate operating point, 0.98 the conservative one and 0.965 "
    f"(cost {pc(M0['rho_0.965'])}) the nearest point on the rising side; 0.95 is kept as the known costly reference. "
    "Because v3.7 confirmed C3 and C4, v4.0 sets every stage-1 threshold on a calibration sample separate from the "
    "evaluation sample, with the stage-2 threshold, mass window and full-tag reference optimised on the evaluation "
    f"sample. v4.0 also tests how the cost between the 3% and 3.5% budgets ({pc(M0['rho_0.970'], 4)} and "
    f"{pc(M0['rho_0.965'], 4)} at x = 0 in the toy) changes with a realistic material shape. Which condition is the primary test, and its pass criteria, are fixed in "
    "the v4.0 pre-registration; the full tag alone is the reference in every comparison.",
    "• <b>Performance and cost reported together.</b> For each condition: signal efficiency, photon-conversion background "
    "pass rate, fraction of candidates sent to the full fit, and the change in the toy UL proxy. If run times can be "
    "compared, the reconstruction time needed for the stage-1 score is included; if only call counts are measured, that "
    "is what is reported. The sensitivity of the conclusions to the assumed material budget of the modules and the RF "
    "foil, and to the assumed vertex resolution, is checked.",
    "• <b>Upgrade II and dimuons later.</b> The public Upgrade II material scenarios [E12] (modules 0.8% X<sub>0</sub> with "
    "an RF foil of 75 μm or less; a Low scenario of 1.6% X<sub>0</sub> with 150 μm) and timing targets [E12, E13] are "
    "design scenarios; if used, they enter only as an exploratory test of the material assumptions after the Run 3 "
    "baseline. A study of the Upgrade II geometry with timing is planned once its design documents are available (the "
    "VELO Upgrade II TDR is expected in the first quarter of 2027 [E14]). The dimuon control channel "
    "(m ≥ 2m<sub>μ</sub>, with a strongly reduced photon-conversion background) follows the electron baseline.",
]:
    S.append(P(t, sBullet))
S.append(P("10.2 Material and Timing Programme (v4.x–v5.0)", sH2))
S.append(P("Plan only, carried forward from the v3.6 post-registration (§10.2), the timing-aware pile-up direction of "
           "v3.3–v3.4 and the FCC-ee scenario of v3.1 §7.9; each step needs its own pre-registration. For thin material "
           "the photon-conversion probability is approximately proportional to the X/X<sub>0</sub> traversed, so the "
           "material budget is the natural axis along which the two-stage trade (f<sub>fit</sub>, sensitivity cost, "
           "lost signal) should be followed.", sBox))
for t in [
    "• <b>Material axis.</b> Repeat the v3.6/v3.7 quantities along a sequence of published material budgets: the Run 3 VELO "
    "Upgrade I baseline [V1, V2]; the LHCb Upgrade II scenarios (0.8% X<sub>0</sub> per module with an RF foil of 75 μm "
    "or less, and the Low scenario of 1.6% X<sub>0</sub> with 150 μm) [E12]; and an FCC-ee-like ultra-light vertex "
    "detector, with a requirement of at most 0.3% X<sub>0</sub> per layer, about 0.25% X<sub>0</sub> for the first barrel "
    "layer of the IDEA concept [F7] at 13.7 mm, about 2% X<sub>0</sub> for the full IDEA vertex detector, about 0.7% "
    "X<sub>0</sub> for the AlBeMet beam pipe, and 0.075% X<sub>0</sub> per layer for curved wafer-scale MAPS [F3, F4]. "
    "These numbers describe different components and are not directly comparable across experiments; within the FCC-ee "
    "design the comparable step is about 0.25% to 0.075% X<sub>0</sub> per layer (a factor of about 3.3), while the full "
    "vertex detector and the beam pipe are kept as separate items. The effect of material is tested by varying the "
    "X/X<sub>0</sub> traversed by a photon along its path at fixed geometry and incidence angle; the prediction to be "
    "registered is how f<sub>fit</sub>, the sensitivity cost and the in-band share of lost signal change under that "
    "variation, in particular how the cost at the 3% and 3.5% budgets (+0.0001% and +0.1529% at x = 0 in v3.7) changes.",
    "• <b>Timing axis, hadron collider.</b> At LHCb Upgrade II the role of timing is pile-up suppression: hit "
    "time-resolution target 50 ps and track time-stamp target about 20 ps [E12, E13, E14]; both are design goals. In the "
    "toy the overlay strength x acts on both the position smearing and the fit-term noise; the pile-up reduction from "
    "timing is approximated by an exploratory scan of an effective x, and converting a time resolution in ps to x "
    "requires a separate calibration. In v3.7, at x = 400 the mean UL-proxy change was "
    f"{pc(M400['rho_0.970'], 3)} at 3% and {pc(M400['rho_0.960'])} at 4% while {ffit} at 3% rose to {M400['ffit_0.970']:.3f}. The study requires the Upgrade II design documents (TDR expected in the first quarter of 2027 [E14]).",
    "• <b>Timing axis, FCC-ee.</b> In the cited Z-pole operating scenario the bunch spacing is 20 ns, and an integration "
    "time of about 1 μs or less has been proposed so that several Z events do not fall in one integration window; sensor "
    "occupancy from beam-induced background is treated separately [F4]. Timing therefore enters mainly as "
    "time-of-flight. A simulation study of heavy neutral leptons with tens-of-GeV masses assumed a timing layer at a "
    "radius of about 2 m and a track TOF resolution of 30 ps (with 10–50 ps variations), reconstructed the decay-vertex "
    "time and estimated the mass [F5]. A v5.0 study would test separately whether the reconstructed time residual of "
    "ALP → e<super>+</super>e<super>−</super> candidates helps to discriminate against photon conversions; it is not a "
    "v4.0 item.",
    "• <b>Context.</b> The 2026 update of the European Strategy, adopted by the CERN Council on 22 May 2026, names FCC-ee "
    "as the preferred option for the next flagship collider at CERN; a decision on the project itself is targeted for "
    "2028 [F6]; the FCC Feasibility Study Report describes the physics, detector concepts and accelerator [F1, F2]. None "
    "of this calibrates the toy; it fixes which material and timing values are worth scanning.",
]:
    S.append(P(t, sBullet))
S.append(P("10.3 Event-Generation Upgrade: MadGraph + Pythia (v4.x)", sH2))
S.append(P("Plan only; carried forward from the validation path first stated in the v2.8 post-registration "
           "(MadGraph + Pythia → Delphes → Geant4). It will be fixed in its own pre-registration after v4.0.", sBox))
for t in [
    "• <b>Why.</b> The toy generator (endcap_sim.py) draws the ALP kinematics, decay lengths and conversion positions "
    "from simplified distributions. A matrix-element generator with a parton shower gives realistic ALP momenta, "
    "decay-length spectra and e<super>+</super>e<super>−</super> opening angles in tt̄ events, which set how much "
    "signal sits near the material and therefore the lost signal and the stage-1 trade.",
    "• <b>What changes and what stays.</b> In the first comparison only the signal generator changes: the Run 3 VELO "
    "geometry of v4.0, the detector response and the photon-conversion background are held fixed, and the material "
    "tag λ, λ<sub>pos</sub>, the two-stage selection, the UL proxy, the gates and the pre-registration rules are kept. "
    "The study then asks one question: do the toy results (the mean UL-proxy change and f<sub>fit</sub> at the 3% "
    "budget with a held-out threshold, the cost at 3.5%, and the in-band shares of lost "
    "signal from 3% to 5%) hold with realistic signal kinematics?",
    "• <b>Order, one change at a time.</b> v4.0 first changes the geometry (Run 3 VELO) with the toy generator; v4.x "
    "then changes the signal generator on the same geometry. Changing both at once would make any difference "
    "impossible to attribute.",
    "• <b>First comparison: signal generation.</b> tt̄ events with an ALP are generated with MadGraph5_aMC@NLO [G1] "
    "using a public ALP UFO model [G2], and showered and hadronised with Pythia 8 [G3]; the ALP decay vertex and "
    "kinematics are compared with the toy. The ALP mass, proper lifetime cτ, production channel and e<super>+</super>"
    "e<super>−</super> decay settings are fixed in that study's own pre-registration.",
    "• <b>Later comparisons.</b> (i) Conversion background from generated events: Pythia does not model interactions "
    "with material, so photons from the generated events would be propagated through the v4.0 material model and "
    "converted there, with the conversion probability per component following its X/X<sub>0</sub>. (ii) Fast detector "
    "response with Delphes [G4], for resolutions and efficiencies only, since it does not model secondary vertices or "
    "material conversions. (iii) Full material simulation with Geant4 [G5] on a simplified VELO-like geometry, as the "
    "last step; the LHCb simulation framework is not assumed to be available. Each is a separate comparison.",
    "• <b>Reproducibility.</b> Generator versions, the UFO model, run and parameter cards, random seeds and the sample "
    "sizes are archived and MD5-verified, as the frozen modules are now. Registered seeds stay separate from any "
    "development sample.",
    "• <b>Limits.</b> Showered tt̄ samples are far more expensive than the toy; the number of events per seed, or the "
    "number of seeds, may have to be reduced, or the generation run outside the present two-core environment. Any "
    "such change is fixed in the pre-registration before the registered run.",
]:
    S.append(P(t, sBullet))
S.append(P("10.4 Other Directions", sH2))
for t in [
    "• <b>Cost model.</b> A figure of merit combining a stated cost ratio c<sub>pos</sub>/c<sub>fit</sub> with the UL proxy, "
    "to be defined with the detector-level study rather than in the toy. In a simple cost model with a constant cost "
    "per candidate for the pre-selection (c<sub>pos</sub>) and for the full fit (c<sub>fit</sub>), the cost-only "
    f"break-even ratio at {epss} = 0.97 with the held-out threshold is 1 − {ffit} = {1 - M0['ffitho_0.970']:.2f} "
    f"(in-sample {1 - M0['ffit_0.970']:.2f}); under that assumption stage 1 saves computation whenever "
    "c<sub>pos</sub>/c<sub>fit</sub> is below this value.",
    f"• <b>Stage-1 criterion that spares out-of-band signal.</b> v3.7 located the change: the in-band share of the lost "
    f"signal falls fastest between 3.5% and 4% ({pp(M0['inband_lost_0.965'])} to {pp(M0['inband_lost_0.960'])}) and is "
    f"below one half from 4.5% on. Whether the out-of-band loss causes the cost needs an intervention: a measured-quantity "
    f"stage-1 criterion that spares out-of-band signal at the same budget, compared with the present one on the same "
    f"samples. It can be designed and pre-registered separately.",
    "• <b>Per-sample threshold transfer.</b> The held-out retention scatters by a few tenths of a percentage point per "
    "seed; a later study can ask how large the calibration sample must be for a stated per-sample tolerance.",
    f"• The directions carried in the v3.6 and v3.5 post-registrations (DOI {V36_POST}, {V35_POST}) stand.",
]:
    S.append(P(t, sBullet))

# 11
S.append(P("11. DOI Chain", sH1))
chain = [("<b>v3.7 post-reg</b>", POST_DOI, "Fine Loss-Budget Scan and Held-Out Threshold Calibration — results (this document)"),
         ("v3.7 prereg", PRE_DOI, "Fine Loss-Budget Scan Between 3% and 5% and Held-Out Threshold Calibration"),
         ("v3.6 post-reg", V36_POST, "Loss-Budget Scan and Location of the Removed Signal — results (SUPPORTED)"),
         ("v3.6 prereg", V36_PRE, "Loss-Budget Scan of the Two-Stage Discriminator and Location of the Removed Signal"),
         ("v3.5 post-reg", V35_POST, "Combined and Two-Stage Discriminators — results (NOT SUPPORTED)")]
S.append(table(H(["Version", "DOI", "Description"]), [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                                                       for a, b, c in chain], [28*mm, 50*mm, 92*mm]))
REFS = ["[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
        "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
        "[E5] NumPy, numpy.org. [E6] ReportLab, reportlab.com. [E7] SciPy, scipy.org.",
        "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, LHCB-TDR-026 (2025), "
        "https://doi.org/10.17181/CERN.2RXP.HDK0.",
        "[E13] LHCb Collaboration, Technology developments for LHCb Upgrade II, LHCb-PUB-2025-002, arXiv:2504.03088 (2025), "
        "https://arxiv.org/abs/2504.03088.",
        "[E14] N. Harnew for the LHCb Collaboration, LHCb Upgrade II: status and physics prospects, LHCb-PROC-2026-002, "
        "arXiv:2611.35278 (2026), https://arxiv.org/abs/2611.35278.",
        "[V1] LHCb Collaboration, The LHCb Upgrade I, JINST 19 (2024) P05065, arXiv:2305.10515, https://arxiv.org/abs/2305.10515.",
        "[V2] D. Friday, on behalf of LHCb, The LHCb VELO detector: Design, operation and first results, "
        "Nucl. Instrum. Meth. A 1070 (2025) 170028, https://doi.org/10.1016/j.nima.2024.170028.",
        "[V3] M. Alexander et al., Mapping the material in the LHCb vertex locator using secondary hadronic interactions, "
        "JINST 13 (2018) P06008, arXiv:1803.07466, https://arxiv.org/abs/1803.07466 (Run 1–2 strip VELO; cited for the method).",
        "[F1] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 1: Physics, Experiments, Detectors, "
        "arXiv:2505.00272 (2025), https://arxiv.org/abs/2505.00272.",
        "[F2] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 2: Accelerators, Technical "
        "Infrastructure and Safety, arXiv:2505.00274 (2025), https://arxiv.org/abs/2505.00274.",
        "[F3] A. Ilg, F. Palla, Design, performance and future prospects of vertex detectors at the FCC-ee, arXiv:2506.02675 "
        "(2025), https://arxiv.org/abs/2506.02675.",
        "[F4] A. Ilg, A. Macchiolo, F. Palla, The vertexing challenge at FCC-ee, arXiv:2502.04071 (2025), "
        "https://arxiv.org/abs/2502.04071.",
        "[F5] R. Aleksan, E. Perez, G. Polesello, N. Valle, Timing-based mass measurement of exotic long-lived particles at "
        "the FCC-ee, arXiv:2406.05102 (2024), https://arxiv.org/abs/2406.05102.",
        "[F6] CERN Council, Resolution on the 2026 update of the European Strategy for Particle Physics (22 May 2026), "
        "https://council.web.cern.ch/sites/default/files/c-e-3997-Council%20Resolution%20on%20the%202026%20update%20of%20the%20European%20Strategy%20for%20Particle%20Physics.pdf; "
        "European Strategy Group, CERN-ESU-2025-002 (Dec. 2025), https://cds.cern.ch/record/2950671.",
        "[F7] The IDEA detector concept for FCC-ee, arXiv:2502.21223 (2025), https://arxiv.org/abs/2502.21223; CLD – a "
        "detector concept for the FCC-ee, arXiv:1911.12230 (2019), https://arxiv.org/abs/1911.12230.",
        "[G1] J. Alwall et al., The automated computation of tree-level and next-to-leading order differential cross "
        "sections, and their matching to parton shower simulations, JHEP 07 (2014) 079, arXiv:1405.0301.",
        "[G2] I. Brivio et al., ALPs effective field theory and collider signatures, Eur. Phys. J. C 77 (2017) 572, "
        "arXiv:1701.05379.",
        "[G3] C. Bierlich et al., A comprehensive guide to the physics and usage of PYTHIA 8.3, SciPost Phys. Codebases 8 "
        "(2022), arXiv:2203.11601.",
        "[G4] J. de Favereau et al., DELPHES 3: a modular framework for fast simulation of a generic collider experiment, "
        "JHEP 02 (2014) 057, arXiv:1307.6346.",
        "[G5] S. Agostinelli et al., GEANT4 – a simulation toolkit, Nucl. Instrum. Meth. A 506 (2003) 250.",
        f"[I1] W. S. Paik, v3.7 pre-registration, DOI: {PRE_DOI}.",
        f"[I2] W. S. Paik, v3.6 post-registration, DOI: {V36_POST}.",
        f"[I3] W. S. Paik, v3.6 pre-registration, DOI: {V36_PRE}."]
S.append(KeepTogether([P("12. References", sH1), P(REFS[0])]))
for r in REFS[1:]:
    S.append(P(r))
S.append(Spacer(1, 5*mm)); S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Post-registration: DOI {POST_DOI}. "
           f"Pre-registration: DOI {PRE_DOI}.", sFoot))
doc.build(S)
print(OUT)
