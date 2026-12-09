# ALP-ttbar Toy MC v3.7 — Post-Registration

**Fine Loss-Budget Scan Between 3% and 5% and Held-Out Threshold Calibration of the Two-Stage Discriminator — Results**

- DOI: [10.5281/zenodo.24999100](https://doi.org/10.5281/zenodo.24999100)
- Pre-registration: [10.5281/zenodo.24975644](https://doi.org/10.5281/zenodo.24975644)
- Predecessor: v3.6 post-registration, [10.5281/zenodo.24964324](https://doi.org/10.5281/zenodo.24964324)
- Date: 2026-12-09
- Author: W. S. Paik (Independent Researcher, Auckland, New Zealand)

A toy Monte Carlo study (displaced ALP → e⁺e⁻ in tt̄), not a detector simulation.

## Result

**Registered verdict: SUPPORTED.** Gates G0–G2 passed; all twelve predictions (C1–C4, S1–S6, D1–D2) confirmed. Arm M, means over evaluation seeds 150–199, x = 0 (D1 also compares x = 400 with x = 0); ρ = UL_2s/UL_full:

| ε* (stage-1 loss) | f_fit | sensitivity cost | in-band share of lost signal |
|---|---|---|---|
| 0.980 (2%) | 0.338 | -0.0100% | 0.988 |
| 0.970 (3%) | 0.110 | +0.0001% | 0.769 |
| 0.965 (3.5%) | 0.062 | +0.1529% | 0.711 |
| 0.960 (4%) | 0.050 | +0.5575% | 0.503 |
| 0.955 (4.5%) | 0.039 | +0.9577% | 0.442 |
| 0.950 (5%) | 0.029 | +1.3482% | 0.405 |

**Held-out threshold** (stage-1 t1 fixed on calibration seed j = i + 50; stage 2 and the full-tag reference optimised on the evaluation seed): at ε* = 0.97 the cost is +0.0035%, the mean achieved signal retention 96.999% and f_fit 0.110.

At x = 0, the mean toy UL proxy increased from +0.0001% at the 3% budget to +0.1529% at 3.5%; where exactly between these two measured points the increase begins is open. From 3.5% to 5% the cost grows by about 0.4 percentage points per further 0.5 pp of budget. The in-band share of the lost signal drops fastest between 3.5% and 4%; at 4% it is 0.503, above the S2 margin of 0.5 (CONFIRMED) but in effect about one half (post hoc seed bootstrap, 95% interval 49.4–51.2%). The scan does not establish that the out-of-band loss causes the cost. f_fit is a toy cost proxy, not a CPU time.

## Execution

The registered runner (`run_v37_prereg.py`, MD5 `14e4c89c0f2462ee1c916f0f1a5d2f15`, identical to the copy in the published pre-registration archive) was started once, at 01:40:49 UTC on 2026-12-09, after the pre-registration record page was seen published, and completed in 1820 s. There was no other attempt. A check run from a fresh copy of the published archive is in `repro_check.json`.

## Files

| File | Content |
|---|---|
| `ALP-ttbar_Toy-MC_v3.7_Post-Registration_..._Results_2026-12-09.pdf` | Post-registration document |
| `v37_prereg_results.json`, `v37_prereg_per_seed.csv`, `v37_prereg_prediction_scorecard.csv` | Registered outputs |
| `registered_run.log`, `registered_run_start_utc.txt` | Run log and start time |
| `repro_check.json`, `repro_run.log` | Check run from a fresh copy (not a second registered run) |
| `generate_v37_postreg.py` | PDF generator |
| `run_v37_prereg.py`, `analytic_expectations_v37.json` | Registered runner and pre-run analytic expectation (unchanged) |
| `run_v36_prereg.py`, `v36_prereg_per_seed.csv`, `run_v35_prereg.py`, `v35_prereg_per_seed.csv`, `run_v34_prereg.py`, `run_v33_prereg.py`, `fitterm_v33.py`, `run_v32_prereg.py`, `pileup_v32.py`, `v34_prereg_per_seed.csv`, `v32_prereg_per_seed.csv` | Unchanged earlier modules and reference data |
| `frozen/` | `endcap_sim.py`, `mtag_v24.py`, `mtag_v22.py` (unchanged since v3.0) |

## Reproduce

```
pip install numpy scipy matplotlib reportlab
python run_v37_prereg.py        # registered run (G0 on seeds 100–149, then seeds 150–199 with calibration seeds 200–249)
python generate_v37_postreg.py
```

## MD5

```
9d6edab4d0bd9814c8c8518664e5a9d7  v37_prereg_results.json
8ea9aca085146275d1033adb7ab83bb9  v37_prereg_per_seed.csv
e1fb9b0719cc39b2c38da1e267f16373  v37_prereg_prediction_scorecard.csv
14e4c89c0f2462ee1c916f0f1a5d2f15  run_v37_prereg.py
895a95d97171ca22901b1b0e47508a7b  run_v36_prereg.py
1091143a097c1998b06cc7f01820cebb  v36_prereg_per_seed.csv
7daa81b2723a1c13df68ee69b428c2d0  frozen/endcap_sim.py
39451a2189d71ec4a9d5990eacb54c6e  frozen/mtag_v24.py
a687701efe4476a999e27b32341c8c39  frozen/mtag_v22.py
```

PDF SHA-256: `9d65d191e32bf0034138cc24a87a1621c843caf780c6406130117fdca99eb515`

## License

Text and figures: CC BY 4.0. Code: MIT.
