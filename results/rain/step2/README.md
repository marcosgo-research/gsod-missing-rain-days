# Step 2: independent gauges and global prevalence

Run on 2026-12-09. Plan: `docs/plan_lluvia_gsod.md`. Step 1: `results/rain/step1/README.md`. Code: `src/rain/`.

Step 1 found 97 stations outside Barranquilla that lose 30 % or more of their robust METAR rain days in GSOD
in 2023. Its weak point was the reference: the METAR rain day comes from the same hourly reports GSOD is built
from. Step 2 adds (A) daily gauge records that do not pass through GSOD and (B) the same test on every GSOD
station, for 2019, 2023 and 2024.

## Verdict

**The loss is real where it can be checked, and it is not rare.**

- **A.** 47 of the 97 stations have a usable independent gauge record within 10 km. It **confirms 36,
  contradicts 1 and is inconclusive for 10**; 50 have no usable gauge. At the 36, GSOD holds a median of 24 %
  of the gauge's annual total and 32 % of its wet days. The positive control (Barranquilla) is confirmed; of
  18 large US airports with a gauge, 15 are contradicted as expected, 2 are inconclusive and 1 is a false
  confirmation (Honolulu, a rain-shadow site).
- **B.** Of the GSOD stations that have a precipitation record and enough reported rain to be tested, 3.2 %
  (2019), 5.3 % (2023) and 6.4 % (2024) lose 30 % or more of their robust rain days. US stations with an
  automatic gauge reporting every hour stay at 1.4 to 1.7 % in the three years. GHCN-Daily inherits the loss
  in about three of four affected stations for which it has values.
- The METAR test undercounts. In Chile the national record shows GSOD keeping about 100 % of the rain in
  2019-2021 and a median of 51 %, 24 % and 30 % in 2022, 2023 and 2024, under 65 % at every one of the ten
  airports checked, including four the METAR test had not flagged.

## A. Independent gauges

### Sources (all public, no key; checked on 2026-12-09)

| Source | Address | Used for | Result |
|---|---|---|---|
| ECCC daily climate data | `https://api.weather.gc.ca/collections/climate-daily` (same data as the `climate.weather.gc.ca` bulk CSV) | Canada | a usable 2023 record within 10 km for 13 of the 16 Canadian sample stations |
| DMC, annual table of daily rainfall | `https://climatologia.meteochile.gob.cl/application/anual/aguaCaidaAnual/<code>/<year>` | Chile | all 10 Chilean sample stations (9 usable in 2023; La Serena has one wet day); the DMC web service needs a personal token and was not used, CR2 was not needed |
| SMN/CONAGUA national climatological database | `https://smn.conagua.gob.mx/tools/RESOURCES/Normales_Climatologicas/Diarios/<state>/dia<id>.txt` | Mexico | usable for 10 of the 16 Mexican sample stations |
| IDEAM telemetry | `https://www.datos.gov.co/resource/s54a-sgyg.json`, catalogue `hp9r-jxuu` | Colombia, 2023 only | usable for 4 of the 11 Colombian sample stations (7 have some 2023 data); DHIME was not tried |
| GHCN-Daily neighbours | `https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_station/<id>.csv.gz`, values whose source flag is not S or W | US COOP (0, 7) and CoCoRaHS (N); ECA&D (E) elsewhere | usable for 59 of the 78 US sample stations and 16 in Europe |
| ECA&D non-blended series | `https://knmi-ecad-assets-prd.s3.amazonaws.com/download/ECA_nonblend_rr.zip` | Europe | usable for 20 stations together with the E-flagged GHCN-Daily series |

**The ECA&D series for Greece are not independent.** Their provider field is "GSOD" (156 such series run past
2016) and their totals equal GSOD's to the millimetre, so they were dropped. No independent record was found
for the four Greek stations, the five in Argentina, the three in China and Taiwan, or the African and
Asian ones.

### Method (`gauges.py`, `validate_gauges.py`, `summarize_gauges.py`)

- Every step-1 sample station (228) was searched for gauges within 10 km. A gauge is usable for 2023 with at
  least 250 days of record and 15 days with 1 mm or more; 116 stations have one.
- **Gauge wet day**: 1 mm or more. National records use local or morning-to-morning days and GSOD uses UTC
  days, so for each station-year one day offset (-1, 0 or +1) is chosen, the one that captures most, and the
  share missed is counted at that offset. A three-day window is also reported; it captures by chance where it
  rains on most days (Punta Arenas: 26 % missed in the window, 55 % at the best offset, GSOD total 70 of
  289 mm).
- **Two kinds of evidence.** A *separate gauge* is another instrument (CoCoRaHS, COOP, a second ECCC station,
  an SMN or IDEAM gauge). A *same-station record* is the national record of the airport itself (DMC, the ECCC
  record with the station's own identifier, ECA&D within 1.5 km). The second tests the path from the station
  to GSOD but not the station's gauge. The verdict uses the nearest separate gauge when there is one.
- **Verdict.** *Confirms*: 30 % or more of the gauge's wet days have no wet value in GSOD **and** GSOD's
  total on the same days is under 75 % of the gauge's. *Contradicts*: under 20 % missed and total at 75 % or
  more. Otherwise *inconclusive*.

### The decisive table (2023; `gauge_validation.csv`, `summary.json` key `gauges`)

| Group | Stations | Confirmed by gauge | Inconclusive | Contradicted | No usable gauge |
|---|---|---|---|---|---|
| METAR-confirmed in step 1 | 97 | **36** | 10 | **1** | 50 |
| Positive control, Barranquilla | 1 | 1 | 0 | 0 | 0 |
| Flagged or control, not METAR-confirmed | 110 | 11 | 10 | 29 | 60 |
| Negative control, large US airports | 20 | 1 | 2 | 15 | 2 |

Of the 36, 27 rest on a separate gauge and 9 on a same-station record. Counting wet days only, without the
condition on the total, the first row reads 42, 4, 1, 50.

By country, for the 97:

| Country | Stations | Confirmed | Inconclusive | Contradicted | No usable gauge |
|---|---|---|---|---|---|
| United States | 30 | 15 | 2 | 1 | 12 |
| Canada | 12 | 5 | 4 | 0 | 3 |
| Mexico | 6 | 4 | 1 | 0 | 1 |
| Chile | 6 | 5 | 0 | 0 | 1 |
| Colombia | 6 | 1 | 0 | 0 | 5 |
| Northern Europe (NO, FI, UK, DK, LV) | 6 | 5 | 0 | 0 | 1 |
| Sweden | 2 | 0 | 2 | 0 | 0 |
| Spain | 2 | 1 | 1 | 0 | 0 |
| Argentina, Greece, China/Taiwan and 12 others | 27 | 0 | 0 | 0 | 27 |

The 36 confirmed stations: share of gauge wet days missed by GSOD 62 % (median; quartiles 51 and 81 %); GSOD
total 24 % of the gauge total (11 and 40 %); GSOD days with 1 mm or more 32 % of the gauge's (18 and 43 %).
In absolute terms the median gauge has 796 mm and 74 wet days and GSOD has 191 mm and 24.

**GHCN-Daily.** 28 of the 36 have GHCN-Daily values on those days. 24 miss 30 % or more of the gauge's wet
days there too. The four that do not (Orland, Kankaanpaa, Lerwick, Lanzarote) are fed by ECA&D, not by GSOD.

**Year the loss starts**, same gauge, first year of the unbroken run above 30 % that reaches 2023: 2016 or
earlier 6, 2017 1, 2018 or earlier 2, 2019 1, 2020 1, 2021 5, 2022 9 (2 more "2022 or earlier"), 2023 7 (2
more "2023 or earlier", where the gauge has one year). Twenty-one of the 36 start in 2021, 2022 or 2023.

Some of the confirmed stations (all in `gauge_validation.csv`):

| Station | Gauge | Gauge wet days | Missed by GSOD | Missed by GHCN-Daily | GSOD / gauge total, mm | Starts |
|---|---|---|---|---|---|---|
| Llano, Texas | CoCoRaHS, 3.8 km | 59 | 100 % | 100 % | 0 / 663 | 2022 |
| Austin, Minnesota | CoCoRaHS, 1.6 km | 67 | 87 % | 87 % | 15 / 649 | 2016 or earlier |
| Gadsden, Alabama | CoCoRaHS, 2.0 km | 106 | 86 % | 88 % | 211 / 1,332 | 2023 |
| Sand Point, Alaska | US Climate Reference Network, 4.6 km | 166 | 93 % | no values | 5 / 1,108 | 2016 or earlier |
| Lynn Lake, Manitoba | second ECCC station, 1.6 km | 57 | 81 % | 75 % | 45 / 306 | 2021 |
| Sioux Lookout, Ontario | second ECCC station, 0.5 km | 76 | 82 % | no values | 46 / 444 | 2022 |
| Cozumel | SMN 23048, 2.5 km | 90 | 92 % | no values | 157 / 2,212 | 2016 or earlier |
| Tuxtla Gutierrez | SMN 07202, 1.8 km | 54 | 52 % | 54 % | 321 / 897 | 2023 |
| Ipiales San Luis | IDEAM, 0.9 km | 114 | 70 % | 73 % | 306 / 818 | 2023 or earlier |
| Punta Arenas | DMC, same station | 82 | 55 % | 55 % | 69 / 289 | 2022 |
| Concepcion Carriel Sur | DMC, same station | 75 | 51 % | 51 % | 194 / 797 | 2022 |
| Lerwick | Met Office through ECA&D, same station | 221 | 59 % | 0 % | 630 / 1,374 | 2023 |
| Orland, Norway | MET Norway through ECA&D, same station | 153 | 78 % | 0 % | 196 / 998 | 2021 |
| Esbjerg | DMI through ECA&D, 0.6 km | 174 | 100 % | no values | 0 / 1,212 | 2016 or earlier |

### Contradictions and doubtful cases

- **Port Isabel, Texas (contradicted).** A CoCoRaHS gauge 5.2 km away has 40 wet days; GSOD misses 5 % of
  them and its total is 102 % of the gauge's. Of 84 robust METAR rain days only 54 have any rain in the
  gauge. The METAR-based loss (42 %) was a false alarm, most likely a present-weather sensor that reports
  rain too often (an inference).
- **Barcelona (inconclusive; probably a false alarm).** The AEMET airport record misses 4 % and matches the
  total (99 %); the nearest separate gauge, 4.8 km away, gives 27 %. Its METAR share was 35 %, the weakest
  kind of step-1 confirmation.
- **Swift Current, Gjoa Haven, Baie Comeau (inconclusive).** A second ECCC gauge shows 40 to 50 % of wet days
  missed, but GSOD's total is 77 to 119 % of that gauge's, and the airport's own ECCC record agrees with
  GSOD. Rain days are shifted or merged; the water is not lost.
- **Satenas and Malmen, Sweden (inconclusive).** 41 and 45 % of wet days missed, totals 82 and 78 %.
- **Torreon, York (Nebraska), Rockport (Texas), Havre St Pierre (inconclusive)**: one of the two conditions
  fails by a small margin.
- **Syros and Karpathos (no independent gauge).** Their only "gauge" is GSOD itself. GSOD totals of 433 and
  627 mm are not low for the Aegean, and only a third of their robust METAR days have any rain in GSOD (66 of
  195 and 31 of 87). They look like false alarms of the same kind as Port Isabel (an inference; step 1
  already doubted Syros).
- **Lynn Lake.** The separate gauge confirms (45 of 306 mm). The airport's own ECCC record has 62 mm and
  agrees with GSOD. Here the deficient record is the airport's, and a same-station record alone would have
  missed it.

So the METAR test produced one demonstrated false alarm among the 47 stations that could be checked, and
three probable ones (Barcelona, Syros, Karpathos).

### What the gauges say about the METAR reference

- On robust METAR rain days the gauge has 0.1 mm or more within a day in 93 % of cases at the 36 confirmed
  stations (3,172 of 3,407) and in 95 % at the US negative controls (1,597 of 1,685). The reference rarely
  reports rain a gauge does not see.
- It misses losses. Among the 50 not-confirmed stations with a gauge, 11 are confirmed by it: Chile 4, Mexico
  3, United States 3, Colombia 1. Five of them have few rain reports (13 to 24 robust days at Juan
  Fernandez, Santo Domingo, Puerto Williams, Tulancingo and Naples), so the METAR test had little to work
  with. These stations are matched controls from the affected countries, not a random sample.
- **Chile.** GSOD total as a share of the DMC total on the same days, median over the airports with data:
  56 %, 71 %, 81 % in 2016-2018; 99 %, 100 %, 96 % in 2019-2021; 51 % in 2022, 24 % in 2023, 30 % in 2024. In
  2023 the range is 19 to 31 %. The drop is dated, country-wide and seen in the national record, which
  points to the reporting or the processing and not to ten gauges (an inference).
  `figures/chile_gsod_vs_dmc_totals.svg`.

### Controls for the gauge test

- Negative control. 18 of the 20 large US airports have a usable gauge (all separate, 1 to 9 km): median
  share missed 4 %, GSOD total 98 % of the gauge's. Honolulu is a false confirmation: its three usable gauges,
  between 5.7 and 8.6 km away, have two to four times the rain GSOD has for the airport, while a COOP gauge 1.1 km away,
  short of the usable-record rule, shows 13 % missed. Rainfall changes over a few kilometres there (an
  inference). Over all 50 airport-gauge pairs, 3 reach 30 %, all at Honolulu. Los Angeles and Dallas-Fort Worth are inconclusive (total 73 %; 20 % missed).
- Positive control. The IDEAM gauge at Barranquilla has 164 wet days in 2023 and GSOD captures none.

## B. Global prevalence

### Method (`isdraw.py`, `run_step2_scan.py`, `summarize_step2.py`)

- Every GSOD station with 300 or more daily records in the year was scored with the step-1 code against its
  own hourly reports. GSOD and GHCN-Daily come from the yearly archives; the hourly reports from the compact
  ISD files on `noaa-isd-pds.s3.amazonaws.com/data/<year>/`, a tenth of the size of the CSV files. The compact
  reader agrees with the step-1 CSV reader on 14,116 of 14,117 station-days, and the scan reproduces the
  step-1 share for all 144 stations they have in common.
- Years: 2023, 2019 and 2024. One year takes 30 to 40 minutes on this laptop with the CPU shared, so the
  nine years would have taken about five hours; the scan was stopped after three, as the task allowed.
- **Who can be tested.** In 2023 there are 10,286 stations with 300 or more days. 3,290 have no precipitation
  record (fewer than 100 days with a wet value or a zero flagged A to G). 1,967 have a record but fewer than
  20 robust METAR rain days. **5,029 are tested** (5,233 in 2019, 5,201 in 2024).
- **Affected**: 30 % or more of robust METAR rain days with no wet GSOD value on the day or the next, as in
  step 1.
- **Calibration.** US ASOS-type control: US stations with a WBAN number and 7,000 or more hourly
  precipitation groups in the year (887 to 927 stations). Their share lost has median 5 %, 95th percentile
  20 % and 99th percentile 37 to 41 % in the three years, so the 30 % threshold sits near the 98.5th
  percentile. The 13 that exceed it in 2023 include real failures confirmed in part A (Gadsden, Point Mugu)
  and Wainwright (4.6 mm in the year), and the one demonstrated false alarm (Port Isabel). The control rate
  is therefore an upper bound on the false-alarm rate of the test.

### Prevalence (`prevalence.csv`; 95 % Wilson intervals)

| Year | Tested | Lose 30 % or more | Lose 50 % or more | Lose 80 % or more | US ASOS-type control, 30 % or more |
|---|---|---|---|---|---|
| 2019 | 5,233 | 167, 3.2 % (2.8-3.7) | 49, 0.9 % | 8, 0.2 % | 16 of 921, 1.7 % (1.1-2.8) |
| 2023 | 5,029 | 268, 5.3 % (4.7-6.0) | 103, 2.0 % | 21, 0.4 % | 13 of 927, 1.4 % (0.8-2.4) |
| 2024 | 5,201 | 333, 6.4 % (5.8-7.1) | 128, 2.5 % | 24, 0.5 % | 13 of 887, 1.5 % (0.9-2.5) |

| Group | 2019 | 2023 | 2024 |
|---|---|---|---|
| Outside the US | 91 of 3,786, 2.4 % (2.0-2.9) | 195 of 3,609, 5.4 % (4.7-6.2) | 234 of 3,791, 6.2 % (5.5-7.0) |
| US, not ASOS-type | 60 of 526, 11.4 % | 60 of 493, 12.2 % | 86 of 523, 16.4 % |
| Within 23.5 degrees of the equator | 18 of 795, 2.3 % | 41 of 815, 5.0 % (3.7-6.8) | 46 of 855, 5.4 % (4.1-7.1) |
| Latitude 0-15 | 3.2 % | 6.6 % (4.7-9.2) | 7.6 % (5.6-10.4) |
| Latitude 15-30 | 2.3 % | 4.1 % (2.9-5.9) | 5.3 % (3.9-7.2) |
| Latitude 30-45 | 3.0 % | 3.8 % (3.1-4.7) | 5.4 % (4.5-6.4) |
| Latitude 45-60 | 2.9 % | 6.3 % (5.1-7.7) | 5.1 % (4.1-6.4) |
| Latitude 60-90 | 6.2 % | 11.3 % (8.4-15.0) | 18.3 % (14.7-22.7) |

- In 2019 the rate outside the US (2.4 %) is close to the control's (1.7 %); in 2023 and 2024 it is about
  four times the control's. The control does not move.
- The loss comes in national blocks that change from year to year. 2023: Latvia 25 of 25 (no Latvian station
  has a precipitation record in 2019 or 2024, so they are tested in 2023 only), Colombia 12 of 23,
  Sweden 8 of 12, Chile 7 of 14, Lithuania 7 of 16, Norway 6 of 10, Mexico 8 of 36, Canada 30 of 162,
  Argentina 13 of 81. 2024: Finland 33 of 38 (0 of 37 in 2019, 1 of 36 in 2023), Colombia 16 of 24, Chile 8 of 12, Argentina 39 of 79, Canada 29
  of 162, Austria 13 of 82. 2019: Mexico 6 of 31, Canada 20 of 163 and little else. Large networks are almost
  clean: China 3 of 287 and Russia 10 of 493 in 2023.
- 34 of the 85 countries with five or more tested stations have at least one affected station in 2023.
- 600 of the 6,220 stations tested in any of the three years are affected in at least one: 456 in one year,
  120 in two, 24 in all three.
- Form. In 2023, 140 of the 268 lose their rain days mostly as zeros and 128 mostly as missing values (93 and
  74 in 2019; 149 and 184 in 2024).
- Sensitivity. Asking for 200 valid days instead of 100 gives 2.3 %, 3.9 % and 4.3 %; asking for 300 gives
  1.6 %, 2.5 % and 2.0 %. The rise from 2019 holds; the size depends on how complete a record must be.

Map: `figures/map_affected_2023.svg`. By year: `figures/prevalence_by_year.svg`.

### GHCN-Daily

| Year | Affected | With a GHCN-Daily id | With GHCN-Daily values that year | Of those, 30 % or more lost in GHCN-Daily too |
|---|---|---|---|---|
| 2019 | 167 | 105 | 81 | 66 (81 %) |
| 2023 | 268 | 189 | 139 | 109 (78 %) |
| 2024 | 333 | 193 | 129 | 90 (70 %) |

By the main source of the GHCN-Daily values in 2023: source S (GSOD) 63 of 72, source W 34 of 37, a national
or other source 12 of 30. A national source protects GHCN-Daily in most cases, as step 1 found for the
ECA&D stations.

### Effect on two common statistics

- **Against an independent gauge** (part A, 36 stations, 2023): annual total 24 % of the gauge's (quartiles
  11 and 40 %); days with 1 mm or more 32 % (18 and 43 %).
- **Within the same station** (`downstream_within_station.csv`): 111 stations are affected in one of the
  three years and lose under 15 % in the other two. In the affected year the GSOD annual total is 59 % of the
  median of the two clean years (quartiles 45 and 71 %) and the wet-day count 64 % (54 and 71 %). The number
  of robust METAR rain days is unchanged (98 %; 90 and 110 %), so the drop is not a dry year. For the 19 that
  lose 50 to 80 %: total 31 %, wet days 40 %.
- **Across stations, 2023**: affected stations have 0.52 GSOD wet days per METAR rain day (median); the rest
  have 1.04 and the US control 0.96.

The within-station figure is smaller than the gauge figure because it covers milder cases: 90 of the 111 lose
30 to 50 %, and stations affected in two or three years are left out by construction.

## Limits

- **Half of the 97 could not be checked** (50), and none in Argentina, Greece, China, Africa or South Asia.
  The 36 of 47 describe North America, Chile, Mexico and northern Europe.
- **A same-station record is not a second instrument.** Nine confirmations rest on one (five in Chile). It
  shows that the national service has the rain and GSOD does not; it cannot show a broken gauge. The 27
  confirmations by a separate gauge do not have this limit.
- **A separate gauge can be up to 10 km away.** Honolulu shows the cost: a false confirmation where rainfall
  changes over a few kilometres. The condition on the total removes six weak confirmations and not that one.
- **In Mexico the gauge test may not discriminate.** All ten Mexican stations with a gauge miss 30 % or more
  of its wet days, flagged or not. Either the loss is general in Mexican GSOD records or convective rain 2 to
  6 km away and the 8 a.m. reading day inflate the figure. Seven of the ten also fall under 75 % of the
  total.
- **IDEAM**: 2023 only, raw telemetry, and five of the six Colombian stations have no usable 2023 data.
  DHIME and the conventional-station datasets were not tried.
- **Three years, not nine.** Nothing is known about 2016-2018 and 2020-2022 at the global scale; the gauge
  histories in part A cover 2016-2024 for 116 stations only.
- **The tested pool is half of GSOD.** A station needs a precipitation record and 20 robust rain days. Dry
  stations, stations without present weather and stations with few hourly reports are not tested, and Chile
  shows the test misses losses at stations with sparse reports. About 1,800 stations a year report rain on 20
  or more days and have no precipitation record at all; in GSOD their days are 57 % zeros flagged I and 39 %
  missing values. They are a different problem (no record, and GHCN-Daily drops those days) and are not
  counted here.
- **Prevalence depends on the pool.** A station whose record falls under 100 valid days leaves the pool and
  is not counted as affected: the 23 to 25 Latvian stations are outside it in 2019 and 2024 and all inside
  it, and affected, in 2023. Without Latvia the 2023 rate is 243 of 5,004, 4.9 %.
- **The control is US only**, as in step 1, and includes real failures.
- **Within-station effect**: three years, so the "clean" level is the median of two years.
- **Snow** is not tested, as in step 1.
- **Cause not identified.** Chile in 2022, Latvia in 2023 and Finland in 2024 look like changes in reporting
  or processing for a whole country (an inference); Llano, Gadsden or Lynn Lake look like single stations
  without a working gauge.

## Files

- `gauge_validation.csv`: one row per step-1 sample station (228): verdict, the gauge used, wet days, shares
  missed by GSOD and GHCN-Daily, totals, share missed in each year 2016-2024 and the year the loss starts.
- `gauge_pairs.csv`: every station, gauge and year (2,830 rows, the GSOD-sourced ECA&D series dropped),
  with both day-matching rules.
- `scan_station_year.csv`: every scanned station-year (31,491) with counts, shares and flags.
- `prevalence.csv`: prevalence by year for groups, latitude bands and countries (five or more tested).
- `affected_stations_2023.csv`: the 268 stations.
- `downstream_within_station.csv`: the 111 within-station comparisons.
- `summary.json`: all numbers quoted here.
- `figures/`: `prevalence_by_year`, `map_affected_2023`, `chile_gsod_vs_dmc_totals` (SVG, PNG, PDF),
  `make_figures.py`.

Reproduce: `cd src/rain; python run_step2_scan.py 2023 2019 2024; python validate_gauges.py;
python summarize_step2.py; python ../../results/rain/step2/figures/make_figures.py`. The ECA&D archive
(1.5 GB) must be placed at `data/raw/rain/ecad/ECA_nonblend_rr.zip` first. Downloads are cached under
`data/raw/rain/` (not committed); the scan keeps no hourly files. Standard library only, plus matplotlib for
the figures. Step-1 outputs are unchanged: `stationyear.station_year` gives the same counts as before for the
four station-years rechecked.
