#!/usr/bin/env python3
"""Copy daily GPS positions from the Nevada Geodetic Laboratory (NGL) into the site.

Browsers can't read NGL's files from another web page, so the scheduled GitHub
Actions job runs this and publishes the copies next to index.html.

  python3 scripts/fetch_gps.py OUT_DIR

Writes OUT_DIR/final/STA.tenv3, OUT_DIR/rapid/STA.tenv3 and OUT_DIR/status.json.
The station list is read from index.html. Rows older than KEEP_DAYS are dropped
to keep the site small; everything else is as NGL published it. Files that
haven't changed since the last run (per OUT_DIR/.state.json) aren't downloaded
again, and if a download fails the previous copy is kept.

Data: Blewitt, Hammond & Kreemer (2018), https://doi.org/10.1029/2018EO104623
"""
import datetime, email.utils, json, pathlib, re, sys, time, urllib.error, urllib.request

BASE = "https://geodesy.unr.edu/gps_timeseries/IGS20/"
SERIES = {"final": "tenv3/IGS20/", "rapid": "rapids/IGS20/"}
KEEP_DAYS = 2600      # the page's longest window is 2500 days
REQUIRED = ["UWEV", "CRIM"]  # the forecast baseline; without these, don't publish
MAX_AGE_DAYS = 10     # warn if the newest required solution is older than this
UA = "HawaiiVolcanoDashboard/1.3 (scheduled GPS copy)"
MJD0 = datetime.date(1858, 11, 17)


def get(url, since):
    """Return (body, Last-Modified), or None if unchanged since `since`."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, **({"If-Modified-Since": since} if since else {})})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("ascii", "replace"), r.headers.get("Last-Modified")
        except urllib.error.HTTPError as e:
            if e.code == 304:
                return None
            if e.code < 500 or attempt == 2:
                raise
        except OSError:
            if attempt == 2:
                raise
        time.sleep(5 * (attempt + 1))


def trim(text):
    """Check it's a tenv3 file and keep the header plus the last KEEP_DAYS of rows."""
    lines = text.strip().split("\n")
    if "YYMMMDD" not in lines[0]:
        raise ValueError("not a tenv3 file")
    first = (datetime.date.today() - MJD0).days - KEEP_DAYS
    rows = [l for l in lines[1:] if len(l.split()) >= 17 and int(l.split()[3]) >= first]
    return "\n".join([lines[0], *rows]) + "\n"


def last_day(path):
    rows = path.read_text().strip().split("\n")[1:] if path.exists() else []
    return MJD0 + datetime.timedelta(days=int(rows[-1].split()[3])) if rows else None


def main(out):
    line = next(l for l in open(pathlib.Path(__file__).parent.parent / "index.html", encoding="utf-8") if l.startswith("const STA "))
    stations = re.findall(r'"?\b([A-Z0-9]{4})"?:\[', line)
    out.mkdir(parents=True, exist_ok=True)
    state_file = out / ".state.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    new = same = 0
    failed, absent = [], []
    for sta in stations:
        for name, sub in SERIES.items():
            key, dest = f"{name}/{sta}", out / name / f"{sta}.tenv3"
            try:
                got = get(f"{BASE}{sub}{sta}.tenv3", state.get(key) if dest.exists() else None)
                if got is None:
                    same += 1
                    continue
                body = trim(got[0])
                dest.parent.mkdir(exist_ok=True)
                dest.write_text(body)
                state[key] = got[1]
                new += 1
            except urllib.error.HTTPError as e:
                (absent if e.code == 404 else failed).append(key)
                if e.code != 404:
                    print(f"{key}: HTTP {e.code}")
            except Exception as e:
                failed.append(key)
                print(f"{key}: {e}" + (" (keeping the previous copy)" if dest.exists() else ""))
            time.sleep(0.2)  # go easy on NGL's server
    state_file.write_text(json.dumps(state))
    print(f"{len(stations)} stations: {new} files updated, {same} unchanged, {len(absent)} not offered by NGL, {len(failed)} failed")

    latest = {s: max(filter(None, (last_day(out / n / f"{s}.tenv3") for n in SERIES)), default=None) for s in REQUIRED}
    missing = [s for s in REQUIRED if not (out / "final" / f"{s}.tenv3").exists()]
    if missing:
        sys.exit(f"No data for {', '.join(missing)}; not publishing, so the current site stays up.")
    if not new and not same:
        sys.exit("No GPS file could be checked; not publishing, so the current site stays up.")
    oldest = min(latest.values())
    if (datetime.date.today() - oldest).days > MAX_AGE_DAYS:
        print(f"::warning::Newest UWEV/CRIM solution is {oldest}; NGL may have stopped updating.")
    (out / "status.json").write_text(json.dumps({
        "checked": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "latest": {s: str(d) for s, d in latest.items()}}))


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
