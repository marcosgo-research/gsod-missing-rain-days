# Step 1: are the false zeros real and widespread?

Run on 2026-12-09. Plan and continue rule: `docs/plan_lluvia_gsod.md`. Code: `src/rain/`.

## Verdict

**Continue, with the claim narrowed.** The rule asks for at least 30 % of METAR rain days recorded as 0 or
missing in about 20 stations outside Barranquilla, with a clean negative control. In 2023:

- **97 stations** outside Barranquilla pass it on the stricter of the two day-level tests (84 of the 103
  flagged stations and 13 of the 103 matched controls with 20 or more robust rain days, of 104 controls); 67 of them are outside the United States, 48 lose
  half or more of their rain days and 14 lose 80 % or more.
- **0 of 20** large US airports pass it (median 4.9 %, maximum 16.8 %).
- In GHCN-Daily the same test is passed by 70 of the 79 confirmed stations that have a GHCN-Daily record.

Two results narrow the claim:

1. **For about half of the stations, 2023 is an episode.** Of the 84 confirmed flagged stations followed
   over 2016-2024, 29 were already above 30 % in every year from 2021 or earlier, 16 from 2022, and 39 only
   from 2023; 54 are still above 30 % in 2024. The sample was chosen on a 2023 indicator, so 2023 looks worse
   than any other year by construction.
2. **"The gauge reads zero" is one of three forms.** Among the 97: the station sends zeros or nothing while
   reporting rain (14); the station sends amounts in its hourly reports and GSOD still shows 0 or missing on
   30 % or more of those days (22); the rest (61) lose rain days although most of the amounts they report are
   kept. In 65 the lost days are mostly zeros and in 32 mostly missing values.

The strict same-day version of the rule (no tolerance for the day the total is credited to) cannot be used:
15 of the 20 US airports exceed 30 % on it.

## Mechanism, from the documentation

GSOD readme (<https://www.ncei.noaa.gov/data/global-summary-of-the-day/doc/readme.txt>):

> PRCP - Total precipitation (rain and/or melted snow) reported during the day in inches and hundredths; will
> usually not end with the midnight observation (i.e. may include latter part of previous day). "0" indicates
> no measurable precipitation (includes a trace). Missing = 99.99

> Note: Many stations do not report "0" on days with no precipitation, therefore "99.99" will often appear on
> these days. Also, for example, a station may only report a 6-hour amount for the period during which rain
> fell.

> G = 1 report of 24-hour precipitation amount.
> H = Station reported '0' as the amount for the day (eg, from 6-hour reports), but also reported at least one
> occurrence of precipitation in hourly observations. This could indicate a trace occurred, but should be
> considered as incomplete data for the day.
> I = Station did not report any precipitation data for the day and did not report any occurrences of
> precipitation in its hourly observations. It's still possible that precipitation occurred but was not
> reported.

> The data are reported and summarized based on Greenwich Mean Time (GMT, 0000Z - 2359Z)

GHCN-Daily readme (<https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt>), source flag:

> S = Global Summary of the Day (NCDC DSI-9618) NOTE: "S" values are derived from hourly synoptic reports
> exchanged on the Global Telecommunications System (GTS). Daily values derived in this fashion may differ
> significantly from "true" daily data, particularly for precipitation (i.e., use with caution).

Source priority, lowest last: `Z,R,W,D,d,1,0,6,C,X,K,7,F,B,M,f,m,r,E,z,u,b,s,a,G,Q,I,A,N,T,U,H,2,S`.
Measurement flags A to G carry the same meanings as in GSOD, and:

> H = ... for PRCP Station reported '0' as the amount for the day (eg, from hourly, 6-hourly reports, etc.) or
> the amount could not be calculated, but at least one occurrence of precipitation was noted in the present
> weather observations. This could indicate that a trace occurred (or more if the value is missing).

Menne et al. (2012, J. Atmos. Oceanic Technol. 29, 897-910), section 2:

> The global summary of the day contains 24-h summaries encoded in the special "climatological code" group
> transmitted with SYNOP reports on the GTS. [...] daily precipitation totals are used if they can be summed
> from two 12-h or four 6-h subtotals (as provided in standard SYNOP code groups). [...] Daily summaries from
> the global summary of the day may differ significantly from climate summaries with 24-h periods ending at
> local midnight [...], particularly in the case of precipitation.

and section 5: "values from this source tend to be incomplete and have the timing issues mentioned in
section 2."

What the data show about the hand-over (73 sampled stations whose 2023 GHCN-Daily values all come from source
S; `summary.json`, key `ghcn_outcome_by_gsod_value_2023_source_S_stations`):

| GSOD value and flag | Days | In GHCN-Daily |
|---|---|---|
| 0.00, flag G (one 24-h report) | 11,926 | 11,924 as a valid 0 with no flag, 2 quality-flagged |
| 0.00, flag D or F (four 6-h or two 12-h) | 870 | all as a valid 0 |
| 0.00, flag A, B, C, E (partial coverage) | 2,928 | all absent |
| 0.00, flag H | 551 | all absent |
| 0.00, flag I | 3,576 | all absent |
| wet | 4,929 | 4,168 wet, 743 absent, 18 quality-flagged |

So GHCN-Daily drops the H and I days and keeps G, D and F zeros as ordinary zeros. Flag H does not protect
the user: GSOD assigns G, not H, when a 24-hour group of 0 exists, even on days with many rain reports. Samos
on 2023-01-11 has rain in 13 different hours, GSOD `0.00 G`, GHCN-Daily `0` with source S and no flag.
On METAR rain days in the flagged group, 42 % are G zeros, 4 % H zeros and 23 % missing.

## Method

- `sample.py`: sample from the 2023 scan (`gsod_2023_station_summary.csv` in this folder, built by
  `src/rain/gsod_scan_2023.py` from the GSOD 2023 yearly archive read on 2026-12-08). Flag as in
  the report: at least 300 days, rain reported on at least 30 days, at least 100 valid-looking days, wet days
  fewer than half of rain-reported days. This gives 104 stations; Barranquilla is one of them and is kept as
  the positive control, leaving 103. Controls: one unflagged station per flagged station, same country and
  nearest latitude (98), or the same 10-degree latitude band when the country has none left (6). Negative
  control: 20 large US ASOS airports. GHCN-Daily ids come from the WMO number in `ghcnd-stations.txt` (or the
  WBAN number), accepted only within 0.25 degrees; 183 of the 228 stations have one.
- `stationyear.py`: joins, per UTC day, GSOD PRCP and flag, GHCN-Daily PRCP, and ISD hourly reports.
  **METAR rain day**: at least one report with liquid precipitation at the station at observation time (WMO
  4677 codes 50-69, 80-84, 91, 92, 95-97, 99; WMO 4680 equivalents; METAR DZ or RA not "in the vicinity").
  Showers in sight, thunder without rain and past-hour codes do not count. **Robust rain day**: rain in at
  least two different clock hours, or a moderate or heavy code. **Amount day**: an hourly to 6-hourly
  liquid-precipitation group (ISD field AA) above zero.
- Day alignment. GSOD days are UTC days and GHCN-Daily source S keeps the GSOD date, so the join is by UTC
  day. Offsets -1, 0 and +1 were scored: at the US airports GSOD credits most totals to the following day
  (best offset +1), which is why the same-day test fails there. The **tolerant** test counts a rain day as
  captured when GSOD is wet on that day or the next; for GHCN-Daily, whose US sources use the local day, the
  window is the day before, the day and the day after.
- `summarize.py`: shares are reported for station-years with at least 20 rain days of the kind tested.
  "Confirmed" means at least 30 % of robust rain days with no wet value in the tolerant window.
- `ideam.py`: IDEAM automatic gauges from datos.gov.co.
- Downloads are cached gzip-compressed under `data/raw/rain/` (not committed). The ISD address in the task
  (`ncei.noaa.gov/data/global-hourly/access/`) now redirects to the public bucket
  `noaa-global-hourly-pds.s3.amazonaws.com`, which is what the code reads. Standard library only, system
  Python 3.13; no environment was needed.

Reproduce: `cd src/rain; python sample.py; python run_step1.py sample 2023; python summarize.py;
python run_step1.py extend 2016-2024 ../../results/rain/step1/extend_list.csv; python summarize.py;
python ideam.py 2023`. The 2023 pass takes about 7 minutes and the extension about 40.

## Results for 2023 (`station_year.csv`, `summary.json`)

Share of METAR rain days with no wet value in GSOD, by station (median, 10th to 90th percentile, maximum):

| Group | Stations | All rain days, same UTC day | All rain days, tolerant | Robust rain days, tolerant | Amount days, tolerant |
|---|---|---|---|---|---|
| Positive control, Barranquilla | 1 | 100 % | 100 % | 100 % | no amounts reported |
| Flagged | 103 | 70 % (59-93, 100) | 53 % (38-86, 100) | 46 % (26-85, 100) | 10 % (0-44, 78) |
| Matched control | 103 | 43 % (21-59, 81) | 18 % (6-44, 71) | 10 % (1-37, 69) | 3 % (0-19, 52) |
| Negative control, US ASOS | 20 | 37 % (19-46, 51) | 10 % (4-15, 27) | 5 % (2-10, 17) | 0 % (0-0, 1) |

Stations at or above 30 % (robust rain days, tolerant): flagged 84 of 103 (88 before requiring 20 robust
rain days), control 13 of 103, negative 0 of 20. At or above 50 %: 45, 3, 0 (of the 97 confirmed: 48). At or
above 80 %: 14, 0, 0.

Positive control. Barranquilla 2023 reproduces the earlier scan exactly: 297 zeros with flag G, 32 with flag
H, 1 wet day, rain indicator on 83 days. With the stricter definition there are 82 METAR rain days: GSOD has
49 G zeros, 31 H zeros and 2 missing; GHCN-Daily has 49 zeros and 33 absent days. Annual total 17 mm in both.
Its SYNOP reports carry 3-hour and 6-hour precipitation groups that are all zero (0 of 2,608 and 0 of 983
above zero), so the zeros are transmitted by the station.

Negative control. None of the 20 airports reaches 30 % on either tolerant test. The highest are Honolulu
(27 % of all rain days, 17 % of robust ones) and Los Angeles (24 %, 16 %), where light showers often leave a
trace. Days with a positive hourly amount are captured by GSOD in 99 to 100 % of cases at every airport.

Confirmed stations by country (`confirmed_stations.csv`): US 30, Canada 12, Chile 6, Mexico 6, Colombia 6,
Argentina 5, Greece 4, China and Taiwan 3, and one or two in 19 other country codes. 34 are within 30 degrees
of the equator (27 outside the US). The 30 US stations are small airports and Alaskan stations, not the large
ASOS sites; 26 of them feed GHCN-Daily through source W and all 26 pass the test there too.

GHCN-Daily. Of the 97 confirmed stations, 79 have a GHCN-Daily id; 34 take their 2023 values from source S
(32 of them at or above 30 % in GHCN-Daily), 26 from W (26), 6 from Environment Canada (5), 6 from ECA&D
(0), and 7 have an id but no 2023 values. Where a national source exists (the six ECA&D stations: Lerwick,
Orland, Lanzarote and others) GHCN-Daily is unaffected and the loss is in GSOD only.

Annual totals. GSOD and GHCN-Daily totals for the examples are below. `isd_mm_best_period` in
`station_year.csv` is a rough sum of the ISD amount groups and overcounts where 24-hour groups are sent
several times a day; it is only usable where the 6-hour groups dominate.

## 2016-2024 for the confirmed flagged stations (`station_onset.csv`)

| Year | Median share lost | Stations at or above 30 % | 50 % | 80 % |
|---|---|---|---|---|
| 2016 | 15 % | 26 | 17 | 10 |
| 2017 | 18 % | 28 | 16 | 6 |
| 2018 | 16 % | 29 | 17 | 5 |
| 2019 | 20 % | 30 | 19 | 5 |
| 2020 | 24 % | 33 | 19 | 9 |
| 2021 | 29 % | 41 | 21 | 10 |
| 2022 | 34 % | 45 | 23 | 8 |
| 2023 | 52 % | 84 | 45 | 14 |
| 2024 | 39 % | 54 | 34 | 18 |

84 stations, Barranquilla excluded. First year of the unbroken run above 30 % that reaches 2023: 2016 or
earlier 8, 2017 2, 2018 3, 2019 2, 2020 5, 2021 9, 2022 16, 2023 39. 25 stations are above 30 % in each of
2021-2024. 17 are above 30 % in 2023 only (below it in 2022 and 2024).

Barranquilla: share lost 32 %, 17 %, 8 %, 16 % in 2016-2019 and 100 % in every year from 2020; GSOD annual
totals 496, 1,152, 1,021, 522 mm, then 0, 0, 0, 17, 0. The onset is 2020, as in the earlier work.

The Colombian airports share a pattern: Pereira, Ipiales and Puerto Carreno lose under 7 % until 2019 (Medellin
19 to 43 %); all four lose most rain days in 2021 (GSOD totals 226, 97, 0 and 84 mm), recover in 2022 and
lose 44 to 70 % again in 2023 and 2024.

## External check: IDEAM gauges (`ideam_colombia_2023.csv`)

Dataset `s54a-sgyg` on datos.gov.co ("Precipitacion", sensor 0240, raw 10-minute telemetry). Gauges were
taken from the IDEAM catalogue `hp9r-jxuu`. Only two of the five airports have 2023 data in the dataset;
Puerto Carreno has data only for 2026, Pereira and the gauge next to Olaya Herrera have none.

| Airport | IDEAM days observed | IDEAM days with 1 mm or more | Of those, wet in GSOD (same or next day) | Zero in GSOD | Missing in GSOD | With METAR rain |
|---|---|---|---|---|---|---|
| Barranquilla (0029045190) | 344 | 163 | 0 | 161 | 2 | 66 |
| Ipiales San Luis (0052055230) | 317 | 111 | 53 | 37 | 42 | 86 |

The zero and missing columns are for the same UTC day. In the other direction, the gauge has 0.1 mm or more on 78 of 81 METAR rain days at Barranquilla and on 122
of 130 at Ipiales, and METAR rain appears on 1 of 137 and 2 of 61 gauge-dry days. The METAR rain day is
therefore a conservative reference at these two sites: it rarely reports rain the gauge does not see, and it
misses part of the gauge's wet days. At Ipiales GSOD misses 52 % of gauge wet days and GHCN-Daily 59 %.
The Barranquilla gauge total (4,148 mm in 344 days) is not credible, as the earlier Barranquilla work found;
only its wet or dry state is used here.

## Example stations

| Station | 2023 evidence | Record |
|---|---|---|
| Samos, Greece (`16723099999`, GHCN `GR000167230`) | 52 robust rain days, 98 % with no wet value; 0 of 674 six-hour and 0 of 701 twelve-hour groups above zero | GSOD and GHCN-Daily totals 374-679 mm in 2016-2021, then 1, 48 and 8 mm in 2022-2024; 351 valid zeros in GHCN-Daily in 2023 |
| Pereira Matecana, Colombia (`80210099999`, GHCN `COM00080210`) | 156 robust rain days, 65 % lost in GSOD and 53 % in GHCN-Daily; its 222 rain days hold 77 H zeros, 44 G zeros and 64 missing values | GSOD total 1,755-2,404 mm in 2016-2019, 597 mm in 2023, 461 mm in 2024 |
| Punta Arenas, Chile (`85934099999`, GHCN `CI000085934`) | 102 robust rain days, 51 % lost; 131 days with a positive 6-hour amount, 42 % of them not wet in GSOD | 6-hour groups add up to about 264 mm; GSOD 70 mm, GHCN-Daily 70 mm; 302 valid zeros |

A US case that reaches GHCN-Daily through source W: Llano Municipal Airport, Texas (`72011053983`,
`USW00053983`), 85 robust rain days in 2023 and a GHCN-Daily total of 0.0 mm from 361 valid zeros; 225-663 mm
in 2016-2021.

## Limits

- **The check is not independent of the selection.** The flag uses GSOD's rain indicator, which is built from
  the same hourly reports as the METAR rain day. The day-level test adds a stricter rain definition, a
  tolerance for timing and a calibration on stations with working gauges; it does not add a second instrument.
  The only independent instruments here are the two IDEAM gauges.
- **Present weather is imperfect.** An observer or sensor can report rain that leaves a trace, and drizzle
  counts as rain here. The negative control puts that floor at 5 % (up to 17 %) for robust rain days.
  Automatic present-weather sensors can over-report: Syros shows rain on 223 days, too many for the Aegean,
  so its 71 % is not reliable.
- **Controls are matched by country,** so the 13 of 103 that pass describe the affected countries, not the
  world. The 2023 scan flagged 104 of 5,372 stations (1.9 %); a prevalence needs the full scan with this test.
- **The negative control is US only.** Large US airports report hourly amounts; a healthy non-US SYNOP station
  with one 24-hour total may behave differently. The matched controls (median 10 %) are the nearest proxy.
- **Selection on 2023** inflates 2023 against other years in the 2016-2024 table.
- **Snow.** Only liquid codes count, so cold stations are judged on their rain days. GSOD PRCP includes melted
  snow; snow days were not tested.
- **Missing versus zero.** The rule counts both. A missing value is visible to a user and a zero is not: 65
  of the 97 lose rain days mostly as zeros.
- **Cause not identified.** This step shows where rain days are lost, not whether the station, the GTS
  message or the ISD-to-GSOD processing loses them. The 2021 gap shared by four Colombian airports and the
  2023 peak suggest reporting or ingestion episodes, not broken gauges, for many stations (an inference).
- **One GHCN-Daily match is doubtful:** Puerto Carreno maps to `VE000005484` by WMO number and distance.
- IDEAM telemetry is raw and unvalidated; timestamps were taken as local time (UTC-5).

## Files

- `gsod_2023_station_summary.csv`: the input of `sample.py` (one row per GSOD station in 2023).
- `sample.csv`: the 229 sample rows (Barranquilla appears as flagged and as positive control); 103 flagged
  stations, 104 matched controls (one per flagged station, Barranquilla included), 20 negative controls.
- `station_year.csv`: 908 station-years (228 stations in 2023, 85 of them for 2016-2024), all metrics.
- `station_year_counts.jsonl`: the raw counts behind it.
- `confirmed_stations.csv`: the 97 stations, with form of loss and GHCN-Daily source.
- `station_onset.csv`: share lost and GSOD total by year, 2016-2024.
- `ideam_colombia_2023.csv`, `summary.json`, `extend_list.csv`.
