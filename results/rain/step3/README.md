# Step 3: why GSOD loses the rain

Run on 2026-12-10. Plan: `docs/plan_lluvia_gsod.md`. Steps 1 and 2: `results/rain/step1/README.md`,
`results/rain/step2/README.md`. Code: `src/rain/` (`fields.py`, `make_scan_lists.py`, `run_step3.py`,
`summarize_step3.py`, `ogimet.py`, `automation.py`).

Steps 1 and 2 showed that GSOD, and GHCN-Daily after it, lose 30 % or more of the rain days at 3 to 6 % of the
tested stations, in national blocks that switch on in particular years. This step asks why. The hypothesis
under test was the migration of SYNOP reports from the alphanumeric code (TAC) to BUFR.

## Verdict

**The BUFR hypothesis is right about the largest blocks and about the rise since 2019, and wrong as a single
cause.** Three mechanisms are visible in the raw hourly records, and they sit in different places.

1. **NOAA's ingestion of BUFR SYNOP (supported, high confidence).** ISD marks records decoded from BUFR with the
   remark `SYN004BUFR`. Among the 85 stations followed over 2016-2024, alphanumeric SYNOP records carry 59
   usable precipitation-amount groups per 100 records and BUFR-derived ones 6.4 (4.5 with a known period). When a country's alphanumeric
   SYNOP stops arriving, the rain disappears from GSOD in the same month and comes back when the alphanumeric
   reports come back: Finland, September to November 2024 (34 stations start losing in the same month); Norway
   from September 2020 (Orland until October 2023); Sweden in 2023; Argentina from March 2024. The reports were
   sent: Ogimet, an independent archive of the same GTS traffic, has them with their amounts.
2. **A change in NOAA's decoding in 2022 (high confidence that it happened; medium for its share of the loss).**
   Until March 2022 a BUFR-derived record almost never had an amount with an unknown accumulation period (1 case
   in 362,669 records). There are no BUFR-derived records in May and June 2022. From September 2022 there are
   10,306 positive amounts with the period missing, and 6-hour or 24-hour amounts fall to a fifth of their
   earlier rate. GSOD does not use an amount without a period. This is a calendar-date change on NOAA's side,
   but it only reaches stations whose precipitation arrives by BUFR, so it shows up by country.
3. **What the station sends (supported for the stations checked; reason not known).** In Chile from June 2022 the
   report text carries a 24-hour total of zero or trace (`70000`, `79999`) while the 6-hour groups of the same
   24 hours are positive, and GSOD takes the single 24-hour value. In Colombia in 2023 the remaining
   alphanumeric reports carry `6///1` or `60001` while reporting rain. In Greece, at Canadian stations and at
   Kankaanpaa the amounts are zeros on rain days. Ogimet shows the same text, so these are upstream of NOAA.

Against the alternatives: (a) automation, 1 of 77 stations switched to automatic coding in its onset year;
(b) a NOAA processing change on one date for everybody, the US control does not move (4 to 10 % of rain days
lost in every month of 2019, 2023 and 2024) and onsets cluster by country, but mechanism 2 is such a change
restricted to the BUFR path; (c) countries ending their 6-hourly amounts, seen as part of mechanism 3 in
Colombia and not elsewhere; (d) gauge failure at single stations, compatible with most of the US and Canadian
cases, which show no change in their records, and not tested further here.

Size: from 2019 to 2024 the affected stations outside the US go from 91 to 234, and those whose lost days are
mainly "BUFR-derived records without a usable amount" from 6 to 113.

## 1. What each kind of record carries

`fields.py` puts every hourly ISD record in a class and counts its additional-data sections. For the 85 step-1
stations over 2016-2024 (764 station-years, one file missing; `summary.json`, key
`record_census_followed_stations`):

| Class of record | Records | Usable amount groups (AA) per 100 records | Present weather (MW, AW, AU) | Past weather (AY, AZ) | Cloud (GA, GD, GF) | Snow depth (AJ) | Extreme temperature (KA) |
|---|---|---|---|---|---|---|---|
| Alphanumeric SYNOP (FM-12, report text in the remark) | 1,202,600 | 59 | 37 % | 32 % | 82 % | 1.7 % | 24 % |
| BUFR-derived SYNOP (FM-12, remark `SYN004BUFR`) | 562,131 | 6.4 | 28 % | 63 % | 74 % | 4.1 % | 11 % |
| METAR and SPECI (FM-15, FM-16) | 8,155,144 | 16 | 19 % | 0 % | 89 % | 0 % | 3.6 % |

- "Usable amount groups" counts AA groups with a depth and no error flag (`<class>_aavalid`, including groups
  whose period is unknown), divided by the number of records; a record can carry up to four. The other columns are
  shares of records. The summary key `with_usable_amount` holds the same ratio. With a known period the ratios
  are 0.59 (alphanumeric), 0.045 (BUFR-derived) and 0.16 (METAR).
- The report-type field says FM-12 for both kinds of SYNOP, and the data-source flag (4) and the quality-control
  process (V020) are the same for all of them. **Only the remark tells them apart.**
- Of the 257,258 amount groups in BUFR-derived records, 86 % have the depth missing and 2 % are zeros. In the
  alphanumeric records 16 % are missing and 66 % are zeros. A BUFR-derived record almost never says "no rain".
- A BUFR-derived record often carries temperature, wind and pressure and nothing else
  (`...ADDMA1999999100721MD1710121+9999REMSYN004BUFR`).

## 2. NOAA's decoding of BUFR changed in 2022

Same 85 stations, BUFR-derived records by month (`bufr_decoding_by_month.csv`):

| Period | BUFR-derived records | Positive 6-hour or 24-hour amounts | Positive amounts with the period missing (code 99) |
|---|---|---|---|
| January 2016 to March 2022 | 362,669 | 12,591 | 1 |
| May and June 2022 | 2 | 0 | 0 |
| September 2022 to December 2024 | 194,253 | 1,469 | 10,306 |

The first amounts with a missing period appear in April 2022 (65). The gap of May and June 2022 is general:
the stations scanned for 2022 have 109,899 BUFR-derived records in April, 0 in May, 644 in June and 110,141 in
September (`monthly_pooled.csv`). After it, an amount from BUFR usually arrives without the length of time it
refers to. GSOD does not use it in the two station-months checked: at Helsinki-Vantaa in October 2024 and at Comodoro Rivadavia in August 2024,
ISD holds a positive amount on every day with 1 mm or more (7 of 7 and 6 of 6) and GSOD is wet on none
(section 4). Romania shows the change is not fatal by itself: 68 stations there are BUFR-only in 2023, 69 % of
their amounts have no period, and none is affected. Enough dated amounts still arrive there (an inference from
the counts).

## 3. What changes at onset

Three stations, monthly: SYNOP records by kind, days with a contradicted 24-hour zero (until the final review the
figure plotted contradicted groups under a days label), and the share of rain
days lost (`figures/onset_examples.svg`, from `station_month_census.csv`).

![Record kinds, contradicted 24-hour zeros and rain days lost at three stations, 2016-2024](figures/onset_examples.png)

- **Orland, Norway.** Alphanumeric SYNOP: 571 records in August 2020, 5 in September, 0 until September 2023,
  97 in October 2023. Rain days lost: 1 of 22 in August 2020, 17 of 22 in September; 19 of 23 in September 2023,
  1 of 7 in November.
- **Satenas, Sweden.** Alphanumeric SYNOP ends in March 2023. BUFR-derived records carry the load until
  August (735 and 721 records in July and August; 0 and 4 of 22 rain days lost) and fall to 106 in September
  and 3 in October (11 of 12 and 20 of 20 lost). SMHI announced a new BUFR template from 4 September 2023
  (section 8).
- **Punta Arenas, Chile.** The alphanumeric reports continue. From June 2022 they carry a 24-hour group at 18
  and 21 UTC that is zero or trace, on up to 11 days a month (17 contradicted groups at most), while the 6-hour groups inside the same 24 hours
  are positive; there was no such day in 2021. Example, 21 July 2022: `60011` (1 mm in 6 hours) at 12 UTC,
  `333 70000` at 18 UTC, GSOD `0.00 G`.

**Finland, the 38 tested stations, 2024** (`country_month.csv`):

| Month | Alphanumeric SYNOP records | BUFR-derived records | Usable amounts, alphanumeric | Usable amounts, BUFR-derived | Robust rain days | Lost in GSOD |
|---|---|---|---|---|---|---|
| July | 26,369 | 982 | 28,326 | 30 | 573 | 25 (4 %) |
| August | 26,210 | 561 | 28,127 | 24 | 449 | 27 (6 %) |
| September | 4,558 | 22,370 | 4,694 | 486 | 449 | 375 (84 %) |
| October | 1,148 | 26,831 | 1,063 | 506 | 515 | 499 (97 %) |
| November | 743 | 25,504 | 720 | 947 | 465 | 421 (91 %) |
| December | 24,081 | 2,483 | 24,994 | 113 | 424 | 108 (25 %) |

The same step in other blocks (`country_month.csv`):

- Norway, 36 stations: 16,511 alphanumeric records in August 2020 and 128 in September; rain days lost go from
  10 % to 51 %.
- Colombia, 10 stations: 1,698 in September 2020 and none from October; lost from 13 % to 100 %. No SYNOP of
  either kind arrives; the stations report by METAR only.
- Argentina, 79 stations: 46,306 in January 2024 and 14,472 in July, while BUFR-derived records rise from 3,218
  to 36,328; lost from 14 % to 48 %.
- Austria, 85 stations: the alphanumeric reports continue and the loss follows the decoding change, 3 % of
  rain days lost in May and June 2022 and 22 to 31 % from September to December.

For the step-1 sample the picture is weaker. Of its 77 stations with an onset after 2016 (`onset_changes.csv`),
16 show a change in SYNOP records in the onset year (8 lose half or more of the alphanumeric reports, 8 gain
BUFR-derived records beside them), all outside the US. 58 show no change in record classes or amount groups: 24
of the 25 US stations and 34 of the 52 others. That sample was chosen on a 2023 indicator and many of its
onsets are small steps across the 30 % line.

## 4. Where the loss happens: Ogimet against ISD and GSOD

`ogimet.py` reads one month of SYNOP reports per station from Ogimet (`https://www.ogimet.com/cgi-bin/getsynop`)
and compares, per UTC day, the amounts in the report text with ISD and GSOD (`ogimet_summary.csv`,
`ogimet_days.csv`, 496 station-days).

| Station, month | Ogimet reports | ISD records, alphanumeric / BUFR-derived | Ogimet days with 1 mm or more | Of those, ISD has a positive amount | Of those, GSOD wet (day or next) | Reading |
|---|---|---|---|---|---|---|
| Orland, October 2019 | 744 | 681 / 51 | 22 | 22 | 22 | baseline |
| Orland, October 2021 | 744 | 0 / 66 | 26 | 6 | 6 | sent, not in ISD |
| Satenas, October 2022 | 427 | 321 / 105 | 9 | 9 | 9 | baseline |
| Satenas, October 2023 | 742 | 0 / 3 | 12 | 2 | 0 | sent, not in ISD |
| Helsinki-Vantaa, July 2024 | 741 | 709 / 23 | 12 | 12 | 11 | baseline |
| Helsinki-Vantaa, October 2024 | 744 | 3 / 741 | 7 | 7 | 0 | in ISD, period lost |
| Comodoro Rivadavia, August 2023 | 744 | 664 / 69 | 5 | 5 | 5 | baseline |
| Comodoro Rivadavia, August 2024 | 744 | 41 / 689 | 6 | 6 | 0 | in ISD, period lost |
| Punta Arenas, May 2021 | 497 | 246 / 1 | 2 | 2 | 2 | baseline |
| Punta Arenas, May 2023 | 744 | 243 / 224 | 9 | 9 | 4 | 24-hour zero in the text |
| Pereira, March 2019 | 147 | 142 / 0 | 6 | 6 | 5 | baseline |
| Pereira, March 2023 | 185 | 140 / 41 | 0 | 0 | 0 | no amount in the text on 22 rain days |
| Kankaanpaa, July 2018 | 401 | 242 / 109 | 5 | 5 | 5 | baseline |
| Kankaanpaa, July 2024 | 249 | 236 / 234 | 0 | 0 | 0 | no amount in the text on 14 rain days |

In the first four "after" rows the station's reports are in Ogimet with their amounts and NOAA's record lacks
them or cannot use them: the loss is at NOAA's ingestion. In the last three the report text itself has a zero,
a missing group or a contradictory total: the loss is upstream of NOAA. Liepaja, Latvia, is another kind: 729
reports in August 2022 and 12 days with 1 mm or more; ISD holds the amounts as 1-hour groups and GSOD has no
value at all.

## 5. All tested stations

`run_step3.py scan` reads the raw files of every station step 2 tested outside the US in 2019, 2023 and 2024,
of 300 US controls, and, for 2020-2022, of the stations of the 18 countries with five or more affected station-years in
2019, 2023 and 2024 (those tested in any of these years): 18,833 station-years (`scan_station_year_fields.csv`). "Affected" is step 2's definition and the
counts match it (91, 195 and 234 stations outside the US in 2019, 2023 and 2024).

**Share of stations affected, by how much of their SYNOP arrives as BUFR-derived records**
(`bufr_dose_response.csv`):

| BUFR-derived share of SYNOP records | 2019 | 2023 | 2024 |
|---|---|---|---|
| 0 to 2 % | 46 of 2,236, 2.1 % | 88 of 2,302, 3.8 % | 49 of 2,113, 2.3 % |
| 2 to 25 % | 30 of 694, 4.3 % | 30 of 736, 4.1 % | 29 of 732, 4.0 % |
| 25 to 50 % | 2 of 228, 0.9 % | 26 of 197, 13.2 % | 63 of 499, 12.6 % |
| 50 to 75 % | 1 of 72, 1.4 % | 28 of 162, 17.3 % | 60 of 212, 28.3 % |
| 75 to 95 % | 3 of 206, 1.5 % | 15 of 74, 20.3 % | 23 of 73, 31.5 % |
| 95 to 100 % | 5 of 326, 1.5 % | 3 of 100, 3.0 % | 5 of 134, 3.7 % |

In 2019 the share does not matter. In 2023 and 2024 a station that gets between a quarter and 95 % of its SYNOP
by BUFR is three to fourteen times more likely to be affected than one that gets none. Stations that are
BUFR-only and still tested are mostly clean (Romania, the Netherlands, Switzerland); the ones that lost
everything are no longer in the pool, which the next table corrects in part.

**Stations clean in 2019 (under 15 % lost), by what happened to their alphanumeric SYNOP**
(`became_affected.csv`; "record lost" means step 2 found no precipitation record that year):

| Change from 2019 | 2023: stations | Affected | Record lost | Affected or lost | 2024: stations | Affected | Record lost | Affected or lost |
|---|---|---|---|---|---|---|---|---|
| Alphanumeric SYNOP halved or gone | 124 | 17 | 64 | 65 % | 169 | 33 | 55 | 52 % |
| Alphanumeric kept, BUFR-derived records added | 261 | 18 | 9 | 10 % | 400 | 50 | 9 | 15 % |
| No change in SYNOP records | 2,209 | 32 | 49 | 3.7 % | 2,117 | 33 | 50 | 3.9 % |
| No alphanumeric SYNOP already in 2019 | 265 | 8 | 48 | 21 % | 274 | 14 | 46 | 22 % |

**Main cause of the lost rain days at affected stations outside the US** (`summary.json`, key
`main_cause_of_affected_non_us`; rules in `fields.lost_day_cause`):

| Year | Affected | BUFR-derived records without a usable amount | No SYNOP, or SYNOP without amounts | Zeros in the alphanumeric reports | 24-hour zero contradicted | Amounts present, not used |
|---|---|---|---|---|---|---|
| 2019 | 91 | 6 | 34 | 38 | 5 | 8 |
| 2022 (18 countries) | 85 | 33 | 5 | 35 | 5 | 7 |
| 2023 | 195 | 40 | 31 | 66 | 12 | 46 |
| 2024 | 234 | 113 | 37 | 57 | 9 | 18 |

From 2019 to 2024 the affected stations outside the US rise by 143 and the BUFR class by 107. In 2023 the rise
of 104 is spread: 34 BUFR, 38 "amounts present, not used" (Latvia's 25 stations are in this class, section 4),
28 zeros in the reports.

## 6. One date or many? (alternative b)

- **US control.** The 300 US automatic-gauge stations lose between 3.7 % and 10.3 % of their robust rain days
  in each of the 36 months of 2019, 2023 and 2024, with no step (`monthly_pooled.csv`). A change in how GSOD is
  computed from ISD for every station would show there.
- **Onsets.** A station's onset is the first month from which it loses 60 % or more of its rain days over three
  months, after losing under 20 % over the six before, and keeps losing. 284 stations in 37 countries have one
  (`onset_months.csv`), in 60 different months (`onset_month_counts.csv`). 146 of them fall in country-months
  with three or more stations: Finland September 2024 (34), Austria October and September 2022 (16 and 10),
  Norway September 2020 (9), France January 2024 (9), Colombia October 2020 (7), Brazil September 2022 (6),
  Canada October 2023 (6), Sweden September 2023 (5), Argentina March 2024 (5). In 157 of the 284 the
  alphanumeric SYNOP is halved or gone at onset.
- **But 2022 is a date.** 70 onsets fall between July and November 2022, in Austria (33), Brazil (12), Canada
  (9), Russia (7), Colombia (5) and two other countries, right after the BUFR gap of section 2. That cluster is
  international and follows a change on NOAA's side.

So the data reject a single date for everything and support two layers: national dates at which the
alphanumeric reports stop or thin out, and one NOAA date in 2022 after which the BUFR path carries less.

## 7. Automation (alternative a)

`automation.py` compares, the year before onset and the onset year, the share of SYNOP present weather coded
with the automatic-station table (AW instead of MW) and the share of METARs marked AUTO
(`automation_at_onset.csv`). Of the 77 step-1 stations with an onset after 2016, one switches (Akrotiri,
Cyprus, 2023: 15 % to 100 % automatic coding). The Finnish block lasts three months and reverses, which a change
of instruments does not do.

## 8. Public evidence on migration and its dates

Checked on 2026-12-10. The last column comes from the records of this step.

| Country | Public notice | Source | In the ISD records |
|---|---|---|---|
| Sweden | "From September 4th, Sweden will start to send SYNOP with BUFR template 307080" (SMHI, 29 August 2023) | WMO Operational Newsletter 2021-2023, <https://wmo.int/node/33564> | alphanumeric SYNOP ends in March-April 2023; at the 12 tested stations BUFR-derived records fall from 5,053 in August 2023 to 1,715 in September and 1,156 in October, and the loss goes from 5 % to 56 % to 93 % |
| Norway | "From 22 November 2022, the Norwegian Meteorological Institute will start disseminating SYNOP BUFR data" in new bulletins (14 November 2022) | same page | alphanumeric SYNOP absent from September 2020 to September 2023 |
| Canada | hourly surface BUFR from 11 April 2022, 187 more stations from 28 June 2022 (ECCC) | same page | at the 161 tested stations BUFR-derived records rise from about 1,500 to 6,900 a month between April and October 2022; the alphanumeric reports stay and the affected count barely moves (20 of 163 in 2019, 30 of 162 in 2023) |
| Finland | 71 manual precipitation stations reported in BUFR from 11 September 2023 (FMI, 6 September 2023); nothing found for September 2024 | same page | block of September to November 2024 |
| France | "Starting 13 January 2025, Météo-France discontinues the parallel broadcasting of French SYNOP messages in FM12 TAC" | WMO Operational Newsletter 2025, <https://community.wmo.int/node/33824> | after the scanned years; 9 French stations have an onset in January 2024 |
| China | alphanumeric SYNOP ceased on 3 December 2019; "ECMWF receives Chinese SYNOPs reformatted to TAC in Washington" | ECMWF, <https://confluence.ecmwf.int/spaces/TCBUF/pages/28317022/Data+availability> | 7 of 320 stations affected in 2024 |
| World | "about 83% of SYNOP stations now provide BUFR" (January 2018); UK, Ireland and Netherlands SYNOPs switched off in November 2014, Spain and Germany in 2016-2017 | ECMWF, <https://confluence.ecmwf.int/spaces/TCBUF/pages/28316060/TAC+To+BUFR+Migration> | |
| Chile, Colombia, Argentina, Latvia | none found in the WMO newsletters of 2021-2025 (2024: <https://wmo.int/node/33765>) or by search | | Chile: contradicted 24-hour zeros from June 2022, BUFR-derived records from July 2022. Colombia: no SYNOP from October 2020, back in 2022, BUFR-derived records from July 2022. Argentina: from March 2024 |

The WMO and ECMWF pages were read through an automatic summary, so the quotations should be checked against the
pages before they are cited. From memory, not checked here: the ISD format document defines period code 99 of
the liquid-precipitation group as missing and condition code 2 as trace; WMO set November 2014 as the end of
parallel alphanumeric dissemination.

## Limits

- **ISD is read, not NOAA's code.** That BUFR-derived records lose their amounts is measured; why the decoder
  does so is not known, nor which stage does it: ISD is assembled from several feeds and "NOAA's side" here
  means everything between the GTS and the published ISD file. The 2022 change is dated from the records (April
  to September 2022); no notice of it was found, and NOAA was not asked.
- **Sender or relay.** The contradictory 24-hour zeros in Chile and the missing amounts in Colombia are in the
  report text held by both ISD and Ogimet. That rules out NOAA's processing of those reports. It does not tell
  whether the national encoder or a relay that rewrites BUFR as alphanumeric text produced them; the ECMWF page
  shows such relays exist. In Chile the contradictory groups start in June 2022, inside NOAA's BUFR gap; that
  coincidence is not explained.
- **Ogimet is one archive and 16 station-months.** It renders BUFR reports in the alphanumeric layout, so it
  cannot show which form a report travelled in. One 286 mm report at Satenas was dropped as not credible.
- **Survivorship.** A station whose record disappears leaves the tested pool, as step 2 noted. The BUFR path
  produces exactly that, so the dose-response table understates it. The "record lost" columns cover only
  stations that had a record in 2019.
- **Coverage.** The scan covers the stations step 2 tested outside the US and 300 US controls for 2019, 2023 and
  2024, and only the 18 countries with five or more affected station-years in 2019, 2023 and 2024 for 2020-2022. For those three years
  "tested" is approximated (a record means 100 days with a wet value or a zero flagged G), and onsets in other
  countries are not dated.
- **Lost-day causes are rules, not a model of GSOD.** They look at the amount groups of the day and the next.
  "Zeros in the alphanumeric reports" also describes a light shower at a healthy station: it is the largest
  class among the few lost days of clean stations too (46 to 49 % of them in every year).
- **Migration dates are thin.** WMO's Operational Newsletter dates four national changes; for Chile, Colombia,
  Argentina and Latvia no notice was found and the dates come from the records only.
- **Latvia is not explained by BUFR.** Its stations send hourly reports with 1-hour amounts only; GSOD has no
  precipitation value for them in 2022 and has one in 2023.
- **Not tested:** whether GHCN-Daily's national sources were affected by the same migration, and the stations
  that never had a GSOD precipitation record (about 3,300 a year in step 2).

## Files

- `station_month_census.csv`: the 85 step-1 stations, every month 2016-2024: records by class, amount groups,
  contradicted 24-hour zero groups (`z24c_*`) and days with one (`days_z24_psub`), rain days, lost days and their cause.
- `onset_changes.csv`: the 77 step-1 stations with an onset after 2016: record classes the year before and the
  onset year, and what changed. `automation_at_onset.csv`: automatic coding before and at onset.
- `bufr_decoding_by_month.csv`: BUFR-derived records and their amounts by month, 2016-2024.
- `scan_station_year_fields.csv`: every scanned station-year.
- `cause_by_year.csv`, `bufr_dose_response.csv`, `became_affected.csv`, `country_blocks.csv`,
  `country_month.csv`.
- `onset_months.csv`, `onset_month_counts.csv`, `monthly_pooled.csv`.
- `ogimet_days.csv`, `ogimet_summary.csv`: Ogimet against ISD and GSOD, per day and per station-month.
- `summary.json`: the numbers quoted here.
- `figures/onset_examples.{svg,png,pdf}`, `figures/make_figures.py`.

Reproduce: `cd src/rain; python run_step3.py stations 2016-2024; python make_scan_lists.py;
python run_step3.py scan 2023 2024 2022 2021 2020 2019 --list ../../data/processed/rain/step3/scan_list.csv;
python run_step3.py scan 2023 2024 --list ../../data/processed/rain/step3/scan_list_norecord.csv;
python summarize_step3.py; python ogimet.py; python automation.py;
python ../../results/rain/step3/figures/make_figures.py`. About 20 minutes per fully scanned year on this
laptop; Ogimet is read at one request every 40 seconds. The 2023 scan file also holds about 450 stations that
step 2 did not test, left from a first run over all stations; they are in `scan_station_year_fields.csv` with
`tested` 0 and enter no table. Downloads are cached under `data/raw/rain/` (not committed). Standard library
only, plus matplotlib for the figure. Step-1 and step-2 outputs are unchanged.

## Corrections made while writing the paper (2026-12-10)

- **Section 8, Norway.** The WMO Operational Newsletter entry of 14 November 2022 announces SYNOP BUFR for one new
  Antarctic station (Troll Airfield, WSI 0-578-0-92100), not a national migration. No notice dates the change in
  Norway's mainland records of September 2020. The other quotations in section 8 (Sweden, Canada, Finland, France,
  China, the UK/Ireland/Netherlands switch-off and Spain/Germany 2016-2017) were checked word for word against the
  pages. The "about 83 %" figure appears on the ECMWF migration page without a clear date and is not used in the paper.
- **From memory, now checked** in the ISD format document (`https://www.ncei.noaa.gov/pub/data/noaa/isd-format-document.pdf`):
  period code `99 = Missing` and condition code `2 = Trace` are correct. The document does not mention BUFR or
  `SYN004BUFR`; it lists only the remark type `SYN = Synoptic Remarks`. That `SYN004BUFR` marks a record decoded
  from BUFR is an inference from the records.
- **Final review (2026-12-10).** The usable-amount column is groups per 100 records, not a share of records; the
  Punta Arenas maximum is 11 days a month (17 groups); the 18 countries of the 2020-2022 scan were chosen on 2019, 2023
  and 2024. `station_month_census.csv` gained `days_z24_psub`; every other step-3 output is unchanged on rerun.
- **`became_affected.csv`.** Recounted by station-year: the table in section 5 is right. The group sizes differ by
  year (alphanumeric SYNOP halved or gone: 124 stations in 2023, 169 in 2024). Definition: stations outside the US,
  tested in 2019 with a loss share under 15 %, and in the later year either tested or without a GSOD precipitation
  record. Counting only "affected" (not "record lost"): 17 of 124 (13.7 %) against 32 of 2,209 (1.4 %) in 2023, and
  33 of 169 (19.5 %) against 33 of 2,117 (1.6 %) in 2024.
