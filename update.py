"""Holt täglich Termine von marktcom.de und rausgegangen.de und schreibt
events.json sowie eine .ics-Datei pro Termin nach ics/.

Fällt eine Quelle aus, bleiben ihre bisherigen Termine erhalten.
Aufruf:  python update.py            (abrufen + schreiben)
         python update.py --offline  (nur vorhandene Daten neu aufbereiten)
"""
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import time
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "events.json"
ICS_DIR = ROOT / "ics"
NOW = dt.datetime.now(TZ)
TODAY = NOW.date()
HORIZON = TODAY + dt.timedelta(days=150)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
                  "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.5",
    "Accept": "text/html,application/xhtml+xml",
}

# ---------------------------------------------------------------- helpers
MONTHS = {"jan": 1, "feb": 2, "mär": 3, "mae": 3, "mar": 3, "mrz": 3, "apr": 4, "mai": 5, "may": 5,
          "jun": 6, "jul": 7, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dez": 12, "dec": 12}


def log(*a):
    print(*a, flush=True)


def lines_of(el):
    raw = [l.strip() for l in el.get_text("\n").split("\n")]
    out = []
    for l in raw:
        if not l:
            continue
        if out and (l.startswith("|") or out[-1].endswith("|")):
            out[-1] = (out[-1] + " " + l).strip()
        else:
            out.append(l)
    return out


def guess_year(month, day):
    d = dt.date(TODAY.year, month, day)
    if d < TODAY - dt.timedelta(days=60):
        d = dt.date(TODAY.year + 1, month, day)
    return d


def make_id(src, url, d):
    return hashlib.sha1(f"{src}|{url}|{d}".encode()).hexdigest()[:12]


def get(session, url, params=None):
    r = session.get(url, params=params, headers=HEADERS, timeout=30)
    log(f"  {r.status_code} {r.url}")
    r.raise_for_status()
    time.sleep(1.2)
    return r.text


# ---------------------------------------------------------------- rausgegangen
RG_CITIES = {"leipzig": 0, "halle": 27, "chemnitz": 68, "jena": 74, "dresden": 100, "erfurt": 100, "magdeburg": 100}
RG_PATHS = ["", "tipps-fuer-heute/", "tipps-fuer-morgen/", "tips-for-tomorrow/",
            "tipps-fuers-wochenende/", "tips-for-the-weekend/"]
RG_DATE = re.compile(r"(\d{1,2})\.\s*([A-Za-zÄÖÜäöü]{3})[A-Za-zäöü]*\.?\s*(?:\|\s*(\d{1,2}:\d{2}))?")
RG_SKIP = {"pick of the day", "tipp des tages", "sponsored", "gesponsert", "win", "neu", "new", "ausverkauft", "sold out"}
KREATIV = re.compile(r"kreativ|kunsthandwerk|handmade|handgemacht|design|maker|diy|schmuck|töpfer|keramik|vintage", re.I)
XMAS = re.compile(r"weihnacht|advent|winter|lichter|fest|markt|glüh", re.I)
CLASSIC = re.compile(r"klassik|advent|weihnacht|kirche|orgel|chor|orchester|oratori|bach|kantate|gewandhaus|quartett|sinfon|requiem", re.I)


def rg_category(cat, title):
    c = (cat or "").lower()
    if any(k in c for k in ("market", "markt", "märkte", "flohm")):
        return "Kreativ" if KREATIV.search(title) else "Markt"
    if any(k in c for k in ("exhibition", "ausstellung")):
        return "Ausstellung"
    if any(k in c for k in ("theater", "show", "performance", "comedy", "kabarett", "gesprochen", "spoken",
                            "lesung", "film", "kino", "bühne")):
        return "Bühne"
    if "festival" in c:
        return "Fest"
    if any(k in c for k in ("famil", "kinder", "children")):
        return "Fest" if XMAS.search(title) else None
    if any(k in c for k in ("concert", "konzert", "music", "musik")):
        return "Musik" if CLASSIC.search(title) else None
    if any(k in c for k in ("food", "essen", "drink", "trinken")):
        return "Markt" if re.search(r"markt", title, re.I) else None
    return None


def parse_rausgegangen(html, km, city):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.select('a[href*="/events/"]'):
        href = a.get("href", "")
        url = href if href.startswith("http") else "https://rausgegangen.de" + href
        url = re.sub(r"rausgegangen\.de/en/", "rausgegangen.de/", url)
        ls = lines_of(a)
        idx = next((i for i, l in enumerate(ls) if RG_DATE.search(l) and "|" in l), None)
        if idx is None:
            idx = next((i for i, l in enumerate(ls) if RG_DATE.search(l)), None)
        if idx is None:
            continue
        m = RG_DATE.search(ls[idx])
        mon = MONTHS.get(m.group(2).lower()[:3])
        if not mon:
            continue
        d = guess_year(mon, int(m.group(1)))
        t = m.group(3) or ""
        if not t and idx + 1 < len(ls) and re.fullmatch(r"\|?\s*\d{1,2}:\d{2}", ls[idx + 1]):
            t = ls[idx + 1].strip("| ")
        rest = [l for l in ls[idx + 1:] if l.lower() not in RG_SKIP and not re.fullmatch(r"\|?\s*\d{1,2}:\d{2}", l)
                and not re.fullmatch(r"[\d.,]+\s*[kK]?", l)]
        if len(rest) < 2:
            continue
        title, venue = rest[0], rest[1]
        cat_raw = rest[-1] if len(rest) >= 3 else ""
        price = rest[2] if len(rest) >= 4 else ""
        cat = rg_category(cat_raw, title)
        if not cat:
            continue
        price = price.replace(" to ", "–").replace(" bis ", "–").replace("Free admission", "frei").replace("Eintritt frei", "frei")
        out.append({"d": d.isoformat(), "t": t, "title": title, "venue": venue, "city": city.capitalize() if km else "Leipzig",
                    "km": km, "cat": cat, "price": price, "src": "rausgegangen", "url": url})
    return out


def scrape_rausgegangen(session):
    found = {}
    for city, km in RG_CITIES.items():
        for p in RG_PATHS:
            url = f"https://rausgegangen.de/{city}/{p}"
            try:
                html = get(session, url)
            except Exception as e:
                log(f"  übersprungen: {e}")
                if p == "":
                    break  # Stadt gibt es nicht oder Seite blockt
                continue
            for ev in parse_rausgegangen(html, km, city):
                found.setdefault((ev["url"], ev["d"]), ev)
    log(f"rausgegangen: {len(found)} Termine")
    return list(found.values())


# ---------------------------------------------------------------- marktcom
MC_URL = "https://www.marktcom.de/termine/radius"
MC_PARAMS = {"lat": "51.3406321", "lng": "12.3747329", "radius": "100", "stadt": "Leipzig - Sachsen"}
MC_SKIP = {"Wochenmarkt", "Militaria und Waffenbörse", "Tiere und Zubehör", "Automarkt-, Oldtimer- & Teilemarkt",
           "Zweiräder-, Teilemarkt", "Briefmarken, Münzen, Ansichtskartenbörse", "Computermarkt", "Markt im Ausland",
           "Trödelhallen, Antikläden, Lagerverkauf"}
MC_CATS = {"Antik- Sammlermarkt", "Antik-Trödelmarkt", "Antiquariat & Bücherbörse", "Automarkt-, Oldtimer- & Teilemarkt",
           "Bambini, Kinder & Jugend", "Briefmarken, Münzen, Ansichtskartenbörse", "Computermarkt",
           "Film, Comic, Manga & Figurenbörse", "Floh-, Trödel- & Jahrmarkt", "Flohmarkt nur Privatanbieter",
           "Garten, Pflanzenmarkt", "Kunsthandwerk & Kreativ", "Markt im Ausland", "Messen & Ausstellungen",
           "Militaria und Waffenbörse", "Mineralien & Fossilienbörse", "Mittelaltermarkt",
           "Modellbau, Eisenbahn & Spielzeug", "Musik, CD & Schallplattenbörse", "Nachtmarkt",
           "privater Hof-/ Garagentrödel", "Puppen, Bärenbörse", "Schmuck & Uhrenbörse", "Second Hand & Modemarkt",
           "Second-Hand & Lifestylemarkt", "Sonstige", "Sportbörse", "Stadtfest", "Stoffmarkt", "Tiere und Zubehör",
           "Trödelhallen, Antikläden, Lagerverkauf", "Weihnachtsmarkt", "Wochenmarkt", "Zweiräder-, Teilemarkt"}


def mc_category(c, title):
    if c in ("Kunsthandwerk & Kreativ", "Stoffmarkt", "Schmuck & Uhrenbörse") or re.search(r"kreativ|kunsthandwerk|handmade|designmarkt", title, re.I):
        return "Kreativ"
    if c in ("Stadtfest", "Mittelaltermarkt", "Weihnachtsmarkt"):
        return "Fest"
    return "Markt"


def parse_marktcom(html):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.select('a[href*="/veranstaltung/"]'):
        box = a.find_parent("li") or a.parent.parent
        ls = lines_of(box)
        txt = " | ".join(ls)
        dm = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", txt)
        if not dm:
            continue
        d = dt.date(int(dm.group(3)), int(dm.group(2)), int(dm.group(1)))
        km_m = re.search(r"ca\.?\s*(\d+)\s*km", txt)
        km = int(km_m.group(1)) if km_m else None
        if km is None or km > 100:
            continue
        cat = next((l for l in ls if l in MC_CATS), "Sonstige")
        if cat in MC_SKIP:
            continue
        title = a.get_text(" ", strip=True)
        plz_i = next((i for i, l in enumerate(ls) if re.match(r"^\d{5}\s+\S", l)), None)
        city = re.sub(r"^\d{5}\s+", "", ls[plz_i]) if plz_i is not None else ""
        venue = ls[plz_i + 1] if plz_i is not None and plz_i + 1 < len(ls) and not re.search(r"\d{2}\.\d{2}\.\d{4}", ls[plz_i + 1]) else ""
        terrain = next((l for l in ls if l in ("überdacht", "teilweise überdacht", "Freigelände")), "")
        href = a.get("href", "")
        url = href if href.startswith("http") else "https://www.marktcom.de" + href
        out.append({"d": d.isoformat(), "t": "", "title": title, "venue": venue + (f" ({terrain})" if terrain else ""),
                    "city": city, "km": km, "cat": mc_category(cat, title), "price": "", "src": "marktcom", "url": url,
                    "_base": url.split("?")[0], "_kind": cat})
    return out


def merge_days(events):
    """Gleiche Veranstaltung an aufeinanderfolgenden Tagen -> ein Eintrag mit Enddatum."""
    groups = {}
    for e in events:
        groups.setdefault((e["_base"], e["title"]), []).append(e)
    out = []
    for evs in groups.values():
        evs.sort(key=lambda e: e["d"])
        cur = None
        for e in evs:
            if cur and dt.date.fromisoformat(e["d"]) - dt.date.fromisoformat(cur.get("e", cur["d"])) <= dt.timedelta(days=1):
                if e["d"] != cur["d"]:
                    cur["e"] = e["d"]
                continue
            cur = dict(e)
            out.append(cur)
    for e in out:
        e.pop("_base", None)
        e.pop("_kind", None)
    return out


def scrape_marktcom(session):
    params = dict(MC_PARAMS, **{"q[datum_gteq]": TODAY.strftime("%d.%m.%Y")})
    found, seen = [], set()
    for page in range(1, 25):
        if page > 1:
            params["page"] = str(page)
        html = get(session, MC_URL, params)
        evs = parse_marktcom(html)
        new = [e for e in evs if (e["url"], e["d"]) not in seen]
        if not evs:
            break
        for e in new:
            seen.add((e["url"], e["d"]))
        found += new
        if dt.date.fromisoformat(max(e["d"] for e in evs)) > HORIZON:
            break
    merged = merge_days(found)
    log(f"marktcom: {len(merged)} Termine")
    return merged


# ---------------------------------------------------------------- output
def ics_escape(s):
    return str(s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    b = line.encode()
    if len(b) <= 74:
        return line
    parts, cur = [], ""
    for ch in line:
        if len((cur + ch).encode()) > 73:
            parts.append(cur)
            cur = ch
        else:
            cur += ch
    parts.append(cur)
    return "\r\n ".join(parts)


VTZ = ["BEGIN:VTIMEZONE", "TZID:Europe/Berlin", "BEGIN:DAYLIGHT", "TZOFFSETFROM:+0100", "TZOFFSETTO:+0200", "TZNAME:CEST",
       "DTSTART:19700329T020000", "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU", "END:DAYLIGHT", "BEGIN:STANDARD",
       "TZOFFSETFROM:+0200", "TZOFFSETTO:+0100", "TZNAME:CET", "DTSTART:19701025T030000",
       "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU", "END:STANDARD", "END:VTIMEZONE"]


def ics_for(e):
    d = dt.date.fromisoformat(e["d"])
    if e.get("t"):
        h, m = map(int, e["t"].split(":"))
        start = dt.datetime(d.year, d.month, d.day, h, m)
        end = start + dt.timedelta(hours=2)
        ds = f"DTSTART;TZID=Europe/Berlin:{start:%Y%m%dT%H%M%S}"
        de = f"DTEND;TZID=Europe/Berlin:{end:%Y%m%dT%H%M%S}"
    else:
        last = dt.date.fromisoformat(e.get("e") or e["d"]) + dt.timedelta(days=1)
        ds, de = f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{last:%Y%m%d}"
    loc = ", ".join(x for x in (e.get("venue"), e.get("city")) if x)
    desc = "\n".join(x for x in (e.get("price"), e.get("url")) if x)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Unsere Unternehmungen//DE", "CALSCALE:GREGORIAN", *VTZ,
             "BEGIN:VEVENT", f"UID:{e['id']}@unsere-unternehmungen", f"DTSTAMP:{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}",
             ds, de, fold("SUMMARY:" + ics_escape(e["title"]))]
    if loc:
        lines.append(fold("LOCATION:" + ics_escape(loc)))
    if desc:
        lines.append(fold("DESCRIPTION:" + ics_escape(desc)))
    if e.get("url"):
        lines.append(fold("URL:" + e["url"]))
    lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Erinnerung", "TRIGGER:-PT3H" if e.get("t") else "TRIGGER:-PT6H", "END:VALARM",
              "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def finalize(events):
    seen, out = set(), []
    for e in events:
        if (e.get("e") or e["d"]) < TODAY.isoformat() or e["d"] > HORIZON.isoformat():
            continue
        key = (e["src"], e.get("url") or e["title"], e["d"])
        if key in seen:
            continue
        seen.add(key)
        e = {k: v for k, v in e.items() if v not in (None, "") or k in ("t",)}
        e["id"] = make_id(e["src"], e.get("url") or e["title"], e["d"])
        out.append(e)
    out.sort(key=lambda e: (e["d"], e.get("t") or "99", e.get("km", 0)))
    return out


def main():
    offline = "--offline" in sys.argv
    old = json.loads(DATA.read_text("utf-8")).get("events", []) if DATA.exists() else []
    results, notes = {}, []
    if not offline:
        import requests
        s = requests.Session()
        for name, fn in (("marktcom", scrape_marktcom), ("rausgegangen", scrape_rausgegangen)):
            try:
                results[name] = fn(s)
            except Exception as e:
                log(f"{name}: Fehler {e!r}")
                results[name] = []
    events = []
    for src in ("marktcom", "rausgegangen"):
        if results.get(src):
            events += results[src]
            notes.append(f"{src}: {len(results[src])} neu")
        else:
            kept = [e for e in old if e.get("src") == src]
            events += kept
            if not offline:
                notes.append(f"{src}: nicht erreichbar, {len(kept)} alte behalten")
    events = finalize(events)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({"updated": NOW.isoformat(timespec="minutes"), "note": "; ".join(notes),
                                "events": events}, ensure_ascii=False, indent=1), "utf-8")
    ICS_DIR.mkdir(exist_ok=True)
    for f in ICS_DIR.glob("*.ics"):
        f.unlink()
    for e in events:
        (ICS_DIR / f"{e['id']}.ics").write_text(ics_for(e), "utf-8", newline="")
    log(f"Fertig: {len(events)} Termine. {'; '.join(notes)}")
    if not offline and not any(results.values()):
        sys.exit("Keine Quelle erreichbar.")


if __name__ == "__main__":
    main()
