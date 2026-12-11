# Trust mask for GSOD precipitation, by station and year

`station_year_mask.csv`: one row per scanned GSOD station-year, 37,407 rows, 11,768 stations. Built by
`src/rain/build_mask.py` from `results/rain/step2/scan_station_year.csv` and
`results/rain/step3/scan_station_year_fields.csv`; nothing is downloaded. Counts: `summary.json`.

**Author:** Marcos Elías Gómez Osorio (investigador independiente, Barranquilla, Colombia; Ingeniería de Sistemas)

## What a row says

A station-year is **affected** when 30 % or more of its robust METAR rain days (rain in at least two clock hours, or a
moderate or heavy code, in the station's own hourly reports in ISD) have no wet GSOD value on that UTC day or the
next. The threshold sits near the 98.5th percentile of US automatic-gauge stations (steps 1 and 2). Use
`affected = yes` to exclude a station-year, or treat its zeros as unknown.

| Column | Meaning |
|---|---|
| `station` | GSOD/ISD identifier (USAF + WBAN, 11 characters) |
| `usaf`, `wban` | its two parts |
| `wmo_id` | first five digits of the USAF number when it ends in 0 and does not start with 99 (the usual WMO-to-USAF rule; not checked against the WMO list) |
| `ghcn_id` | GHCN-Daily id matched by WMO or WBAN number within 0.25 degrees (step 2); empty when none |
| `year` | 2019, 2023, 2024 for all stations; 2020-2022 only for the 18 countries scanned in step 3 (five or more affected station-years in 2019, 2023 and 2024; stations tested in any of those years) |
| `scan` | `step2_all_stations` (every GSOD station with 300 or more daily records) or `step3_18_countries` |
| `tested` | 1 if the station-year has a GSOD precipitation record (100 or more days with a wet value or a zero flagged A to G) and 20 or more robust rain days |
| `untested_reason` | `no_precipitation_record`, `fewer_than_20_robust_rain_days`, or for 2020-2022 `approx_no_record_or_few_rain_days` |
| `robust_rain_days` | robust METAR rain days in the year |
| `share_lost` | share of them with no wet GSOD value on the day or the next (tested rows only) |
| `share_lost_ghcn` | same in GHCN-Daily, window of the day before, the day and the day after (2019, 2023, 2024; empty without GHCN-Daily values) |
| `affected` | `yes` (share_lost >= 0.30), `no`, or `untested` |
| `severity` | `30to50`, `50to80`, `ge80` for affected rows |
| `lost_mostly` | `zero` or `missing`: the form most lost days take in GSOD (2019, 2023, 2024) |
| `cause_class` | main cause of the lost days, from the record classes in ISD (rules in `src/rain/fields.py`, `lost_day_cause`): `bufr_records_without_usable_amount`, `no_synop_or_synop_without_amounts`, `zeros_in_alphanumeric_reports`, `zero24_contradicted_by_subdaily`, `amounts_present_not_used`; `not_scanned` for affected US stations outside the 300 scanned in step 3 |
| `cause_raw` | the finer rule behind `cause_class` |
| `bufr_share_of_synop` | share of the station's SYNOP records in ISD that are BUFR-derived (remark `SYN004BUFR`) |
| `us_asos_type_control` | 1 for US stations with a WBAN number and 7,000 or more hourly precipitation groups (the control) |

## Counts

| Year | Rows | Affected | Not affected | Untested | Affected outside the US |
|---|---|---|---|---|---|
| 2019 | 10,843 | 167 | 5,066 | 5,610 | 91 |
| 2020 (18 countries) | 1,996 | 52 | 1,658 | 286 | 52 |
| 2021 (18 countries) | 1,980 | 55 | 1,650 | 275 | 55 |
| 2022 (18 countries) | 1,940 | 85 | 1,529 | 326 | 85 |
| 2023 | 10,286 | 268 | 4,761 | 5,257 | 195 |
| 2024 | 10,362 | 333 | 4,868 | 5,161 | 234 |

## Limits

- Stations that lose their GSOD precipitation record altogether are `untested`, not `yes` (most Swedish stations
  after 2019); check `untested_reason`.
- `no` means the test did not find a loss; the METAR reference undercounts losses (Chile, step 2) and cannot test
  stations with few hourly reports. `untested` is not `no`.
- The test has false alarms where a present-weather sensor reports rain too often (Port Isabel, Syros, Karpathos;
  step 2). The US control rate (1.4 to 1.7 %) bounds the false-alarm rate from above.
- Only liquid precipitation codes are used; snow days are not tested.
- 2020-2022 cover 18 countries, and "tested" there is approximated (step 3, Limits).
- `cause_class` is a rule on the amount groups of the day and the next, not a model of GSOD's code.
