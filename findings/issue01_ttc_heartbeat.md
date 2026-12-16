# Issue 01 Audit Brief: TTC Civic Heartbeat (Three Pulses, One Commute)

## Provenance and verified window

- **Pull timestamp (UTC):** `2026-12-12T15:44:23Z`
- **Verified date window:** `2025-01-01` to `2026-10-31` (22 months: 12 months in 2025, 10 months YTD in 2026; `extrapolation_used: false`)
- **GTFS schedule snapshot:** `ttc-routes-and-schedules` (`2026-12-20` to `2027-01-02`, context only)

| Resource | Package ID | Resource ID | CKAN Last Modified | SHA-256 (prefix) |
| --- | --- | --- | --- | --- |
| `subway_delays` | `996cfe8d-fb35-40ce-b569-698d51fc683b` | `0b6e5c52-e993-46d6-8d74-8602ee224457` | `2026-11-23T20:02:35.015801` | `b5a937c04c4c78b9` |
| `subway_codes` | `996cfe8d-fb35-40ce-b569-698d51fc683b` | `b2d8f5e0-0997-46b5-8abd-caa685a0290b` | `2025-04-07T19:22:45.345293` | `30122b4eabf204ed` |
| `streetcar_delays` | `b68cb71b-44a7-4394-97e2-5d2f41462a5d` | `cf2fdd12-6f0e-4644-aae7-0bbfc31df031` | `2026-11-23T20:02:48.893739` | `9a54ba40759f571c` |
| `streetcar_codes` | `b68cb71b-44a7-4394-97e2-5d2f41462a5d` | `06d13be4-a8b7-4365-ac68-2169de8e0630` | `2025-04-07T19:22:11.131875` | `37885d3ef1060e97` |
| `bus_delays` | `e271cdae-8788-4980-96ce-6a5c95bc6618` | `b5725365-9252-4bfe-b6f4-cda7ddf74341` | `2026-11-23T20:03:09.910027` | `c38c8c6944e2a6d1` |
| `bus_codes` | `e271cdae-8788-4980-96ce-6a5c95bc6618` | `874ae66c-9f6f-443f-91e0-1d37d416e0d8` | `2025-04-07T19:21:37.400182` | `17a32cce4dadf783` |
| `gtfs_schedules` | `7795b45e-e65a-4465-81fc-c36b9dfff169` | `cfb6b2b8-6191-41e3-bda1-b175c51148cb` | `2026-12-11T13:38:54` | `70374b5a23123017` |

## System-wide row accounting (2025-01-01 to 2026-10-31)

- **Total logged rows (all 3 modes):** 189,335
- **Zero-minute logged rows (excluded from delays):** 53,735 (28.38%)
- **Nonzero delay rows (all causes):** 135,600
- **Excluded trauma, injury, track-level, and emergency rows:** 21,320 (315,586 min)
- **Separated route-diversion rows (MFDV / MTDV):** 10,400 (1,136,688 min)
- **Standard operational delay rows:** 103,880 (1,562,087 min; 1,084.8 days)

## Mode comparison: zero-minute, operational standard, and diversions

| Mode | Logged Rows | Zero-Min Rows (%) | Nonzero Rows | Excluded Trauma/Emerg | Diversions (Count / Med / Mean) | Operational Standard (Count / Med / Mean / Total Min) |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Subway | 50,682 | 33,386 (65.9%) | 17,296 | 6,714 | 0 | 10,582 / 4.0m / 7.57m / 80,113m |
| Streetcar | 25,882 | 5,792 (22.4%) | 20,090 | 4,254 | 2,659 / 27.0m / 48.6m | 13,177 / 10.0m / 18.29m / 241,037m |
| Bus | 112,771 | 14,557 (12.9%) | 98,214 | 10,352 | 7,741 / 71.0m / 130.2m | 80,121 / 12.0m / 15.49m / 1,240,937m |

## 2025 (12 months) vs 2026 YTD (10 months) monthly averages

| Mode | 2025 Oper. Incidents (Avg/Mo) | 2026 YTD Oper. Incidents (Avg/Mo) | 2025 Median / Mean | 2026 YTD Median / Mean |
| --- | ---: | ---: | ---: | ---: |
| Subway | 5,532 (461.0/mo) | 5,050 (505.0/mo) | 5.0m / 7.58m | 4.0m / 7.57m |
| Streetcar | 7,612 (634.3/mo) | 5,565 (556.5/mo) | 10.0m / 18.89m | 10.0m / 17.47m |
| Bus | 45,430 (3,785.8/mo) | 34,691 (3,469.1/mo) | 12.0m / 15.08m | 13.0m / 16.02m |

## 7x24 Polyrhythm peak and quietest slots (operational standard)

| Track | Mapped Incidents | Peak Slot (Day, Hour, Count) | Quietest Slot (Day, Hour, Count) |
| --- | ---: | --- | --- |
| `subway` | 10,582 | Sunday 08:00 (220) | Thursday 03:00 (0) |
| `streetcar` | 13,177 | Saturday 16:00 (131) | Tuesday 02:00 (44) |
| `bus` | 80,121 | Wednesday 17:00 (975) | Wednesday 03:00 (58) |
| `no_operator_available` | 9,767 | Saturday 17:00 (249) | Wednesday 03:00 (3) |

## Bus No Operator Available dropouts (TFCNO + MFESA)

- **Total nonzero incidents:** 9,767 (12.19% of operational bus delays)
- **Total delay minutes:** 144,063 (median 12.0 min, mean 14.75 min)
- **2025 (12 mo):** 6,216 (518.0/mo) vs **2026 YTD (10 mo):** 3,551 (355.1/mo)

| Code | Description | Incidents | Total Min | Median | Mean |
| --- | --- | ---: | ---: | ---: | ---: |
| `MFESA` | NO OPERATOR AVAILABLE DUE TO ESA | 288 | 4,539 | 15.0m | 15.76m |
| `TFCNO` | NO OPERATOR AVAILABLE | 9,479 | 139,524 | 12.0m | 14.72m |

## Top operational routes and lines (with GTFS snapshot context)

### Subway (GTFS operational match: 99.99%)

| Line / Route | Oper. Incidents | Total Min | Median | Mean | GTFS Weekday Trips | GTFS Weekly Trips |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Line 1 Yonge-University (YU) | 5,356 | 40,656 | 5.0m | 7.59m | 715 | 4,603 |
| Line 2 Bloor-Danforth (BD) | 4,655 | 35,002 | 4.0m | 7.52m | 767 | 4,769 |
| Line 4 Sheppard (SHP) | 570 | 4,441 | 5.0m | 7.79m | 457 | 3,138 |

### Streetcar (GTFS operational match: 98.85%)

| Line / Route | Oper. Incidents | Total Min | Median | Mean | GTFS Weekday Trips | GTFS Weekly Trips |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 504 KING | 2,338 | 44,232 | 10.0m | 18.92m | 689 | 4,678 |
| 501 QUEEN | 2,174 | 40,345 | 10.0m | 18.56m | 526 | 3,668 |
| 506 CARLTON | 1,727 | 35,529 | 10.0m | 20.57m | 264 | 1,829 |
| 505 DUNDAS | 1,595 | 31,266 | 10.0m | 19.60m | 376 | 2,544 |
| 503 KINGSTON ROAD | 1,163 | 17,191 | 10.0m | 14.78m | 336 | 2,222 |
| 512 ST. CLAIR | 1,117 | 16,683 | 10.0m | 14.94m | 358 | 2,454 |
| 510 SPADINA | 1,067 | 14,187 | 10.0m | 13.30m | 438 | 3,068 |
| 511 BATHURST | 588 | 10,176 | 10.0m | 17.31m | 362 | 2,468 |
| 507 LONG BRANCH | 520 | 7,633 | 10.0m | 14.68m | 217 | 1,509 |
| 509 HARBOURFRONT | 332 | 6,264 | 10.0m | 18.87m | 256 | 1,784 |

### Bus (GTFS operational match: 98.17%)

| Line / Route | Oper. Incidents | Total Min | Median | Mean | GTFS Weekday Trips | GTFS Weekly Trips |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 52 LAWRENCE WEST | 1,967 | 37,874 | 20.0m | 19.25m | 606 | 3,892 |
| 102 MARKHAM ROAD | 1,800 | 28,605 | 12.0m | 15.89m | 401 | 2,660 |
| 32 EGLINTON WEST | 1,662 | 20,690 | 12.0m | 12.45m | 222 | 1,456 |
| 7 BATHURST | 1,530 | 15,992 | 10.0m | 10.45m | 251 | 1,711 |
| 939 FINCH EXPRESS | 1,511 | 21,017 | 15.0m | 13.91m | 335 | 2,111 |
| 29 DUFFERIN | 1,443 | 18,602 | 8.0m | 12.89m | 291 | 2,158 |
| 54 LAWRENCE EAST | 1,363 | 19,265 | 12.0m | 14.13m | 388 | 2,535 |
| 63 OSSINGTON | 1,358 | 13,701 | 10.0m | 10.09m | 673 | 4,640 |
| 95 YORK MILLS | 1,346 | 15,955 | 10.0m | 11.85m | 274 | 1,875 |
| 116 MORNINGSIDE | 1,323 | 11,530 | 8.0m | 8.72m | 280 | 1,916 |

## Transparent exclusions log (trauma, injury, track-level, emergency)

### Subway: 6,714 nonzero incidents (51,729 min)

| Code | Category | Description | Nonzero Incidents | Total Min | Median | Mean |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `SUDP` | `disorderly_assault_or_emergency` | DISORDERLY PATRON | 2,054 | 12,907 | 5.0m | 6.28m |
| `MUPAA` | `disorderly_assault_or_emergency` | PAA - NO TROUBLE FOUND | 1,396 | 5,806 | 4.0m | 4.16m |
| `MUIR` | `medical_or_injury` | INJURED/ILL CUSTOMER ON TRAIN - MEDICAL AID REFUSED | 1,366 | 9,512 | 5.0m | 6.96m |
| `SUUT` | `track_level_or_priority_one` | UNAUTHORIZED AT TRACK LEVEL | 588 | 7,041 | 9.0m | 11.97m |
| `MUI` | `medical_or_injury` | INJURED/ILL CUSTOMER ON TRAIN - TRANSPORTED | 574 | 6,235 | 7.0m | 10.86m |
| `SUAP` | `disorderly_assault_or_emergency` | ASSUALT / PATRON INVOLVED | 256 | 2,733 | 8.0m | 10.68m |
| `SUPOL` | `disorderly_assault_or_emergency` | HELD BY POLICE - NON TTC RELATED | 96 | 1,057 | 7.0m | 11.01m |
| `SUEAS` | `disorderly_assault_or_emergency` | EAS ACTIVATED - NO TROUBLE FOUND | 95 | 1,231 | 11.0m | 12.96m |
| `MUIRS` | `medical_or_injury` | INJURED/ILL CUSTOMER IN STATION - MEDICAL AID REFUSED | 65 | 347 | 4.0m | 5.34m |
| `SUAE` | `disorderly_assault_or_emergency` | ASSAULT / EMPLOYEE INVOLVED | 64 | 767 | 8.0m | 11.98m |
| `MUIS` | `medical_or_injury` | INJURED/ILL CUSTOMER IN STATION - TRANSPORTED | 55 | 428 | 5.0m | 7.78m |
| `MUPR1` | `track_level_or_priority_one` | PRIORITY ONE - TRAIN IN CONTACT WITH PERSON | 37 | 3,002 | 78.0m | 81.14m |
| `MUIE` | `medical_or_injury` | INJURED EMPLOYEES | 25 | 107 | 4.0m | 4.28m |
| `SUSA` | `disorderly_assault_or_emergency` | ASSAULT / SEXUAL | 19 | 194 | 8.0m | 10.21m |
| `SUROB` | `disorderly_assault_or_emergency` | ROBBERY | 11 | 94 | 6.0m | 8.55m |
| `SUBT` | `disorderly_assault_or_emergency` | BOMB THREAT | 6 | 169 | 19.0m | 28.17m |
| `SUSP` | `disorderly_assault_or_emergency` | SUSPICIOUS PACKAGE | 6 | 66 | 6.5m | 11.00m |
| `STAE` | `disorderly_assault_or_emergency` | ASSAULT - EMPLOYEE INVOLVED | 1 | 33 | 33.0m | 33.00m |

### Streetcar: 4,254 nonzero incidents (82,502 min)

| Code | Category | Description | Nonzero Incidents | Total Min | Median | Mean |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `STDP` | `disorderly_assault_or_emergency` | DISORDERLY PATRON | 1,287 | 19,545 | 10.0m | 15.19m |
| `MTUI` | `medical_or_injury` | INJURIED/ILL CUSTOMER - TRANSPORTED | 1,092 | 23,414 | 15.0m | 21.44m |
| `MTUIR` | `medical_or_injury` | INJURIED/ILL CUSTOMER - MEDICAL AID DECLINED | 847 | 12,629 | 10.0m | 14.91m |
| `TTOI` | `medical_or_injury` | ON BOARD INJURY | 217 | 5,895 | 10.0m | 27.17m |
| `MTPI` | `medical_or_injury` | COLLISION/PERSONAL INJURY - TTC NOT INVOLVED | 143 | 6,283 | 26.0m | 43.94m |
| `STAP` | `disorderly_assault_or_emergency` | ASSAULT - PATRON INVOLVED | 140 | 3,694 | 17.0m | 26.39m |
| `SFDP` | `disorderly_assault_or_emergency` | DISORDERLY PATRON | 89 | 885 | 9.0m | 9.94m |
| `MTPOL` | `disorderly_assault_or_emergency` | POLICE INVESTIGATION | 73 | 2,209 | 12.0m | 30.26m |
| `MTIE` | `medical_or_injury` | INJURED EMPLOYEES | 65 | 1,029 | 10.0m | 15.83m |
| `MFUI` | `medical_or_injury` | ILL CUSTOMER - TRANSPORTED | 58 | 561 | 10.0m | 9.67m |
| `TTPI` | `medical_or_injury` | TTC COLLISION - PERSONAL INJURY | 52 | 3,489 | 48.0m | 67.10m |
| `MFUIR` | `medical_or_injury` | ILL CUSTOMER - TRANSPORTATION DECLINED | 50 | 467 | 10.0m | 9.34m |
| `TFOI` | `medical_or_injury` | ON BOARD INJURY | 47 | 392 | 8.0m | 8.34m |
| `STAE` | `disorderly_assault_or_emergency` | ASSAULT - EMPLOYEE INVOLVED | 46 | 1,163 | 15.5m | 25.28m |
| `MFPI` | `medical_or_injury` | COLLISION/PERSONAL INJURY - TTC NOT INVOLVED | 12 | 223 | 15.0m | 18.58m |
| `STSA` | `disorderly_assault_or_emergency` | ASSAULT - SEXUAL | 9 | 251 | 27.0m | 27.89m |
| `SFAP` | `disorderly_assault_or_emergency` | ASSAULT - PATRON | 8 | 81 | 6.5m | 10.12m |
| `MFIE` | `medical_or_injury` | INJURED EMPLOYEES | 5 | 45 | 10.0m | 9.00m |
| `SFAE` | `disorderly_assault_or_emergency` | ASSAULT - EMPLOYEE | 5 | 123 | 9.0m | 24.60m |
| `TFPI` | `medical_or_injury` | TTC COLLISION - PERSONAL INJURY | 4 | 72 | 9.5m | 18.00m |
| `SFPOL` | `disorderly_assault_or_emergency` | HELD DUE TO POLICE INVESTIGATION | 3 | 22 | 7.0m | 7.33m |
| `STSP` | `disorderly_assault_or_emergency` | SUSPICIOUS PACKAGE | 1 | 10 | 10.0m | 10.00m |
| `STEAS` | `disorderly_assault_or_emergency` | EMERGENCY ALARM STATION ACTIVATION - NO TROUBLE FOUND | 1 | 20 | 20.0m | 20.00m |

### Bus: 10,352 nonzero incidents (181,355 min)

| Code | Category | Description | Nonzero Incidents | Total Min | Median | Mean |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `SFDP` | `disorderly_assault_or_emergency` | DISORDERLY PATRON | 3,061 | 47,528 | 13.0m | 15.53m |
| `MFUI` | `medical_or_injury` | ILL CUSTOMER - TRANSPORTED | 2,206 | 33,480 | 13.0m | 15.18m |
| `TFOI` | `medical_or_injury` | ON BOARD INJURY | 1,995 | 28,227 | 12.0m | 14.15m |
| `MFUIR` | `medical_or_injury` | ILL CUSTOMER - TRANSPORTATION DECLINED | 1,169 | 17,889 | 13.0m | 15.30m |
| `MFPI` | `medical_or_injury` | COLLISION/PERSONAL INJURY - TTC NOT INVOLVED | 480 | 30,352 | 30.0m | 63.23m |
| `SFAP` | `disorderly_assault_or_emergency` | ASSAULT - PATRON | 432 | 6,232 | 12.0m | 14.43m |
| `SFPOL` | `disorderly_assault_or_emergency` | HELD DUE TO POLICE INVESTIGATION | 339 | 7,279 | 15.0m | 21.47m |
| `TFPI` | `medical_or_injury` | TTC COLLISION - PERSONAL INJURY | 325 | 5,324 | 12.0m | 16.38m |
| `SFAE` | `disorderly_assault_or_emergency` | ASSAULT - EMPLOYEE | 222 | 3,238 | 12.0m | 14.59m |
| `MFIE` | `medical_or_injury` | INJURED EMPLOYEES | 88 | 1,332 | 15.0m | 15.14m |
| `SFSA` | `disorderly_assault_or_emergency` | ASSAULT - SEXUAL | 35 | 474 | 10.0m | 13.54m |

## Methodological caveats

- Zero-minute logged rows: TTC logs events with Min Delay = 0 when no service gap is recorded. Counting raw rows inflates subway incident counts by 65.9% (33,386 of 50,682 subway rows are zero-minute).
- Partial-year 2026 window: 2026 covers 10 months (2026-01-01 to 2026-10-31). Use monthly averages when comparing 2025 (12 months) and 2026 YTD (10 months).
- Route diversions separated: MFDV (bus) and MTDV (streetcar) record total route-diversion duration (median 71.0 min on bus, 27.0 min on streetcar). Diversions are reported in their own bucket so reroute durations stay separate from passenger wait times.
- Trauma and emergency exclusions: 21,320 nonzero incidents (315,586 delay minutes) involving track-level incidents, customer/employee injuries, medical aid, disorderly patrons, assaults, police investigations, or emergency alarms are excluded from operational delay totals and documented under exclusions.
- Skewed delay distributions: Extreme outliers pull arithmetic means well above typical rider experience. Always pair median and mean delay minutes.
- ttc-routes-and-schedules is a single current schedule snapshot (2026-12-20 to 2027-01-02). Seasonal, suspended, or reorganized routes and internal dispatch codes (e.g., 999, 600, RAD) do not match this snapshot. Scheduled trip counts give current scale context only and should be kept distinct from historical 22-month delay-rate denominators.
