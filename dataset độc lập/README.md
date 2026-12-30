# WTG3 tower-top vibration and SCADA records (one onshore wind turbine tower, 107 m)

Data used in the study "A Finite Element Digital Twin Study of Tower and Foundation Damage Diagnosis From One
Tower-Top Accelerometer" (Hanoi University of Civil Engineering). The code that reads these files is released
separately.

**License: Creative Commons Attribution 4.0 International (CC BY 4.0).** You may share and adapt the data, also
commercially, if you give appropriate credit (cite this record and the paper), link to the license
(https://creativecommons.org/licenses/by/4.0/) and indicate changes.

## Files

| File | Content |
|---|---|
| `wtg3_accelerometer_raw.zip` | 14 recordings `accel_YYYYMMDD_HHMMSS.csv` of a tower-top MEMS accelerometer (ADXL355). Columns `x,y,z` in g, about 889 Hz. The file name is the start time (local time, UTC+7). |
| `wtg3_scada.xlsx` | SCADA export, sheet `wtg3`: column A time (Excel serial number), B rotor speed (rpm), C wind speed (m/s). |
| `recording_times.json` | End time of each recording; together with the start time in the file name it gives the sampling rate of each file. Do not rely on file modification times. |
| `wtg3_10min_features.csv` | 125 ten-minute bins derived from the recordings and SCADA. |
| `field_features.csv` | 99 ten-minute intervals with 9 vibration features (frequencies, amplitudes, ellipse parameters, tilt), the wind speed, the rotor speed and the split (calibration or holdout) used in the study. |
| `field_direction.csv` | 44 heading-dependent features for the same intervals (the 88 turning-rotor intervals). |
| `simulated_healthy_test.csv` | 2000 simulated records of the intact tower (one random seed), for comparison with the measured features. Replaced in version 2. |
| `SHA256SUMS.txt` | SHA-256 checksums of all files of this record. |

## Versions

- Version 2 (2026-12-27): `simulated_healthy_test.csv` was simulated again after the calibration of the simulated tilt was
  corrected; it is the table used in the study. This README and `SHA256SUMS.txt` were updated. All measured data and the
  features derived from them are identical to version 1.
- Version 1 (2026-12-10): first release.

## Notes on the time stamps

Before archiving, the recording file names had already been coarsely aligned to the SCADA clock (a 170-minute offset reported in the study); the original logger timestamps are not included in this record. In addition,
every recording name and end time was moved a further 5 minutes earlier: the gearbox-mesh tone then matches the SCADA
rotor speed (correlation 0.998), taking each SCADA time as the start of its 10-minute interval. File contents are
unchanged. To get the name before this step, add 5 minutes. The derived files were written after this shift.

## Limits of the data

One turbine, one day, no known damage. The sensor is on the inner tower wall near the nacelle; no wind direction or
nacelle yaw is recorded. The data therefore cannot show how a damaged tower behaves; the damage in the study is
simulated.

## Citation

Please cite this record (https://doi.org/10.5281/zenodo.25674869) and the accompanying paper.
