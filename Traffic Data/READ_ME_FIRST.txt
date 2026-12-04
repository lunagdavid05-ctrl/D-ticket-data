READ ME FIRST: GUIDE TO THE "TRAFFIC DATA" FOLDER
Project: Did the Deutschlandticket reduce car traffic? (ECON 4555, Transport Economics)
Author: David Luna

This folder holds the raw road-traffic data I collected in the early stages of the project, for Germany,
France and the Netherlands. It explains where each file came from and how it was obtained.

Important: the final regressions do NOT run on most of these files. The main analysis
("City Traffic DiD") downloads its own, larger station data and keeps it in "City Traffic DiD/data/raw/".
It reads only two files from here:
  - Germany (Sensoto API)/eligible_stations.csv     (list of German stations)
  - France/Paris/paris_sensor_weekly.csv             (Paris, used in a robustness check only)
Everything else is kept to document how the project developed and which data sources were tried.


======================================================================
1. THE "Do not use this data" FOLDER
======================================================================
This folder holds German counting stations that I exported early on, before I understood the
vehicle-class codes in the BASt data. They are kept only so the record is complete. They are not
used anywhere in the analysis.

  Buchholz_good, Frankfurt-Oberrad_good, Gompitz_good, München-Kreuzhof (W)_good
      These contain MOTORCYCLE counts only. Their columns are Mot_R1 / Mot_R2, which the
      metadata (sensors.json) defines as "Verkehrsmenge Motorräder" (motorcycle volume) in each
      direction. Motorcycles are not the outcome of the project (cars and light vans are), so these
      files are irrelevant to the question.

  München-Riem (W)_good
      This one is all-vehicle counts (KFZ_R1 / KFZ_R2), not motorcycles, but it covers only
      about 95 weeks (2025-2026). It was replaced by the full 2015-2026 export of the same
      station in Germany/München-Riem (W)/.

  The "_good" in the folder names refers only to data completeness when they were downloaded,
  not to whether they are suitable for the project.

  Traffic_Data_Combined.xlsx (in the top of this folder) was built from these five "_good" folders
  (its Notes sheet says so). Because of that it is mostly motorcycle data, and it should NOT be used
  either.


======================================================================
2. HOW THE DATA WAS OBTAINED
======================================================================
All data are public, open-licence data. No accounts, paid sources or data requests were used.

  Germany
    Source: BASt (Bundesanstalt für Straßenwesen, the federal highway research institute) permanent
    automatic counting stations, licence CC BY 2.0 DE. Accessed through Sensoto, a platform that
    republishes the BASt hourly counts (network "open/bast-traffic").
    - Germany/ : exported by hand from the Sensoto website, one folder per station.
    - Germany (Sensoto API)/ : downloaded with a script through the Sensoto API on 2026-11-27
      (script: download_sensoto_bast_stations.py).

  France
    Source: city and regional open-data portals (Paris, Bordeaux, Rennes, Toulouse, Haute-Garonne),
    plus the national Ministry of Ecological Transition for Lyon's national roads. Licences ODbL or
    Licence Ouverte. Downloaded with scripts (download_france_traffic_data.py for Paris,
    download_france_cities_traffic.py for the other cities, download_lyon_traffic.py for Lyon,
    download_france_rural_traffic.py for Haute-Garonne).

  Netherlands
    Source: Rijkswaterstaat INWEVA annual national-road traffic (CC0) and the Gemeente Utrecht traffic
    count map. Downloaded with download_netherlands_traffic.py.

  Where the scripts are: all download scripts except the Haute-Garonne one are in
  "Previous Analysis (copied from extras)/scripts/". The Haute-Garonne script
  (download_france_rural_traffic.py) was not copied into this project folder.

  Each country and several cities have their own README.md with the exact dataset names, URLs,
  field definitions and processing steps. Those are listed below.


======================================================================
3. WHAT EACH FOLDER CONTAINS
======================================================================
Germany/  (10 stations, manual exports)
  One folder per BASt station: Echterdingen 2, Eichkamp, Eichstätt, Engelsdorf, Gescher, Köpernitz,
  Malchow, München-Riem (W), Neukölln, Werbig.
  Each folder has:
    measurements.csv   Weekly vehicle counts, Dec 2014 to Nov 2026. Columns:
                         begin, end    = start and end of the week (Monday weeks)
                         KFZ_R1_v / KFZ_R2_v = all motor vehicles ("Kraftfahrzeuge") in
                                         direction 1 / direction 2 that week
                         _c            = share of hours that reported data that week (1.000 = complete)
                         _lo / _hi     = range fields from the export
    devices.json, sensors.json, networks.json   Station name, location and sensor definitions.
    phenomenon_de.csv / phenomenon_en.csv        Sensoto's general glossary of measurement types
                                                 (not specific to the station).

Germany (Sensoto API)/  (15 additional stations, downloaded by script)
  README.md                    How the stations were selected.
  One folder per station (Blankenfelde, Hanau, Weimar, ...), same measurements.csv format as above.
  eligible_stations.csv        All 1,122 BASt stations with complete data 2015-2025 (at least 90% of
                               hours each year), and which 15 were drawn at random (seed 4555).
                               The main analysis uses this list.
  _screen_coverage.csv,        Coverage checks used to decide which stations were eligible.
  _screen_sensor_spans.csv

France/
  README.md                    Overview of every French source and what is (and is not) available.
  Paris/                       ~1,500-1,900 permanent loop sensors, hourly data aggregated to weekly
                               and daily, 2015 to Nov 2026. The best French series. Has its own
                               README.md and the city's field definitions (NOTICE_...pdf).
  Bordeaux/                    Daily counts from Oct 2025 only, plus annual averages 2009-2025.
  Rennes/                      Annual average daily traffic per station, 1995-2026.
  Toulouse/                    One-week spot counts at changing sites (cross-section only).
  Lyon/                        No open time series exists. A one-week sensor snapshot plus annual
                               national-road traffic. Has its own README.md.
  Haute-Garonne (rural)/       Annual traffic at rural permanent stations, 2015-2025. Has its own
                               README.md.

Netherlands/
  README.md                    Overview and processing notes.
  INWEVA/                      Annual average daily traffic on motorways and national roads within
                               10 km of Amsterdam, Rotterdam, Den Haag, Utrecht and Eindhoven,
                               2012-2025, plus national totals and chained indices.
  Utrecht/                     utrecht_links.csv (street-link names and locations). The README also
                               describes weekly Utrecht count files, but those are not in this folder.

Traffic_Data_Combined.xlsx     Do not use (see section 1). Built from the "Do not use this data"
                               folder, so it is mostly motorcycle counts.


======================================================================
4. WHY MOST OF THIS WAS NOT USED IN THE FINAL ANALYSIS
======================================================================
  - France and the Netherlands mostly publish only annual figures, short windows, or one-off counts,
    which cannot support a monthly before/after comparison. Paris was the only usable French series,
    and it had its own car-reduction policies (30 km/h limit, Olympics), so it appears only as a
    robustness check.
  - The final design compares Germany with Austria, Switzerland, Finland, Norway and Great Britain,
    whose station data are downloaded directly by "City Traffic DiD/scripts/01_download_traffic.py".
    See "City Traffic DiD/READ_ME_FIRST.txt" for that analysis.
