# Experimental Eruption Monitoring Dash

A live dashboard of seismicity, GPS, tilt, webcams and Hawaiian Volcano Observatory (HVO) notices for Kīlauea, Mauna Loa and the Island of Hawaiʻi.

**Dashboard: https://richardmallen.github.io/EruptionMonitoringDash-Experimental-Kilauea/**

> **This is an experiment, not an official eruption forecast.** The GPS-based onset dates and probabilities are a research idea checked only against past episodes, and may be wrong. This is not a USGS or HVO product. Do not use it for safety decisions. For official information, see [HVO's Kīlauea updates](https://www.usgs.gov/volcanoes/kilauea/volcano-updates).

## How it works

`index.html` is the whole dashboard. Earthquakes, notices, webcams and tilt plots load straight from USGS in the visitor's browser. Browsers can't read the GPS files from another website, so the [Publish dashboard](.github/workflows/pages.yml) workflow copies them from the Nevada Geodetic Laboratory (NGL) every 6 hours with `scripts/fetch_gps.py` and publishes them with the page.

The experimental forecast fits the recent lengthening of the GPS baseline across Kīlauea's caldera (UWEV–CRIM) and estimates when it will regain its level from just before the last lava fountaining episode. `forecast_hindcast.py` is the calibration against past episodes.

## Keeping it running

- **Every 60 days:** GitHub turns off scheduled workflows after 60 days without activity in a public repository. If the GPS stops updating, open the **Actions** tab, choose **Publish dashboard** and select **Enable workflow**.
- **Refresh now:** in the same place, select **Run workflow**.
- **Changes:** any commit to `main` republishes the site.

## Run it on your own computer

`python3 serve.py` opens the dashboard at http://localhost:8765/ and fetches GPS on demand.

## Data sources

- Earthquakes: USGS / ANSS Comprehensive Earthquake Catalog
- Alert levels, notices, webcams and tilt plots: USGS Hawaiian Volcano Observatory
- GPS: Nevada Geodetic Laboratory. Blewitt, G., W. C. Hammond, and C. Kreemer (2018), Harnessing the GPS data explosion for interdisciplinary science, *Eos*, 99, https://doi.org/10.1029/2018EO104623. Station data citations are on NGL's station pages, such as [UWEV](https://geodesy.unr.edu/NGLStationPages/stations/UWEV.sta) and [CRIM](https://geodesy.unr.edu/NGLStationPages/stations/CRIM.sta).
