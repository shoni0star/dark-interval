# Fetch live gauge data and write data.json for the Dark Interval Monitor.
# Each gauge is fetched separately; if one source fails, its previous data is kept.
import csv, io, json, re, urllib.request, datetime, traceback

UA = {"User-Agent": "dark-interval-monitor/1.0"}
def get(url, ua=True):  # FRED rejects custom user agents, so it gets Python's default
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA if ua else {}), timeout=60) as r:
        return r.read().decode()
def fred(sid, start="2015-01-01"):
    rows = list(csv.reader(io.StringIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", ua=False))))[1:]
    return [[d, float(v)] for d, v in rows if d >= start and v not in ("", ".")]
def rebase(s, base_date):
    b = next(v for d, v in s if d >= base_date)
    return [[d, round(v / b * 100, 1)] for d, v in s]
def owid_csv(slug):
    return list(csv.DictReader(io.StringIO(get(f"https://ourworldindata.org/grapher/{slug}.csv"))))
def owid_indicator(i):
    d = json.loads(get(f"https://api.ourworldindata.org/v1/indicators/{i}.data.json"))
    m = json.loads(get(f"https://api.ourworldindata.org/v1/indicators/{i}.metadata.json"))
    names = {e["id"]: e["name"] for e in m["dimensions"]["entities"]["values"]}
    return [(names[e], y, v) for e, y, v in zip(d["entities"], d["years"], d["values"])]
yr = lambda y: f"{int(y)}-01-01"

try: out = json.load(open("data.json"))
except Exception: out = {"gauges": {}}
out["updated"] = datetime.date.today().isoformat()
G = out.setdefault("gauges", {})
def gauge(name, fn):
    try:
        G[name] = fn(); print("ok  ", name)
    except Exception:
        print("FAIL", name, "(kept previous)"); traceback.print_exc()

# Ch2. Postings: AI-exposed vs less exposed sectors (Indeed, Feb 2020 = 100), US, Australia, UK.
def postings():
    out = {}
    for cc in ["US", "AU", "GB", "DE", "FR"]:
        want = {"Software Development": [], "Nursing": []}
        for r in csv.DictReader(io.StringIO(get(f"https://raw.githubusercontent.com/hiring-lab/job_postings_tracker/master/{cc}/job_postings_by_sector_{cc}.csv"))):
            if r["variable"] == "total postings" and r["display_name"] in want:
                want[r["display_name"]].append([r["date"], float(r["indeed_job_postings_index"])])
        out[cc] = {k: v[::7] + ([v[-1]] if v and v[-1] != v[::7][-1] else []) for k, v in want.items()}
    return out
gauge("postings", postings)
# China: NBS urban surveyed unemployment via chinadata.live's free API (youth 16–24 excl. students, new method from 2024).
def cn(slug, start="2000-01"):
    rows = list(csv.reader(io.StringIO(get(f"https://chinadata.live/api/v2/data/{slug}?format=csv"))))[1:]
    return [[d + "-01", float(v)] for d, v in rows if d >= start and v]
# Ch2. Young people vs everyone, by country (unemployment rate, %). US: BLS 16–24 monthly; Australia and UK: OECD 15–24 quarterly.
gauge("youth", lambda: {
    "US": {"Young people": fred("LNS14024887"), "Everyone": fred("UNRATE")},
    "AU": {"Young people": fred("LRUN24TTAUQ156S"), "Everyone": fred("LRHUTTTTAUQ156S")},
    "GB": {"Young people": fred("LRUN24TTGBQ156S"), "Everyone": fred("LRHUTTTTGBQ156S")},
    "DE": {"Young people": fred("LRUN24TTDEQ156S"), "Everyone": fred("LRHUTTTTDEQ156S")},
    "FR": {"Young people": fred("LRUN24TTFRQ156S"), "Everyone": fred("LRHUTTTTFRQ156S")},
    "CN": {"Young people": cn("china-youth-unemployment"), "Everyone": cn("china-unemployment", "2024-01")}})
# Ch2. Entry door: unemployment of new graduates (bachelor's, 20–24) vs older graduates (25+), 12-month average, %.
def ma12(sr):
    return [[sr[i][0], round(sum(v for _, v in sr[i-11:i+1]) / 12, 1)] for i in range(11, len(sr))]
gauge("entry", lambda: {"New graduates, 20–24": ma12(fred("CGBD2024", "2014-01-01")), "Graduates 25 and over": ma12(fred("CGBD25O", "2014-01-01"))})
# Ch2. Incumbents: share of the unemployed out of work 27 weeks or more, %.
# Stanford Digital Economy Lab Canaries (ADP payroll): employment of 22-25s in most vs least AI-exposed jobs, Nov 2022 = 100.
def canaries():
    import zipfile
    with urllib.request.urlopen(urllib.request.Request("https://storage.googleapis.com/aviary-del-public/release_memos/latest/downloads/canaries_age_by_exposure_results.zip", headers=UA), timeout=60) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    rows = list(csv.DictReader(io.StringIO(z.read("canaries_age_by_exposure.csv").decode())))
    col = "Early Career 1 (22-25)"
    ser = lambda q: [[x["observation_date"], round(float(x[col]), 1)] for x in rows if x["exposure_quintile"].startswith(q) and x[col]]
    return {"Most exposed jobs": ser("Quintile 5"), "Least exposed jobs": ser("Quintile 1"), "vintage": rows[-1]["vintage"]}
gauge("canaries", canaries)

gauge("stuck", lambda: {"Out of work 27+ weeks": fred("LNS13025703", "2005-01-01")})
# Ch2. Tech layoffs: layoff and discharge rate, information sector vs all private jobs, 12-month average, % (JOLTS, not seasonally adjusted).
gauge("techlayoffs", lambda: {"Information (incl. tech)": ma12(fred("JTU5100LDR", "2004-01-01")), "All private jobs": ma12(fred("JTU1000LDR", "2004-01-01"))})
# Ch2. Cuts companies blame on AI (Challenger, Gray & Christmas). No feed: challenger.json is updated by hand each month.
def aicuts():
    c = json.load(open("challenger.json"))
    m = c["monthly"]
    return {"All announced cuts": [[d, t] for d, t, a, x in m], "Cuts citing AI": [[d, a] for d, t, a, x in m],
            "Technology sector": [[d, x] for d, t, a, x in m], "years": c["years"]}
gauge("aicuts", aicuts)
# Ch2. Opposition to AI infrastructure: protest counts and physical incidents. infra.json is updated by hand.
gauge("infra", lambda: json.load(open("infra.json")))
# Ch2. Engels' pause: productivity vs real median weekly earnings, 2019 Q4 = 100
gauge("pause", lambda: {"Output per hour": rebase(fred("OPHNFB"), "2019-10-01"), "Median real weekly pay": rebase(fred("LES1252881600Q"), "2019-10-01")})

# Ch3. AI-related bills passed into law since 2016, by country (AI Index via OWID). Cross-section.
def bills():
    rows = owid_indicator(1227950)
    latest = max(y for _, y, _ in rows)
    return {"year": latest, "bars": sorted([[n, v] for n, y, v in rows if y == latest], key=lambda x: -x[1])}
gauge("bills", bills)

# Ch4 and ch6. Internet use, high- vs low-income countries (% of population): the last technology's spread.
def internet():
    want = {"High-income countries": [], "Low-income countries": [], "World": []}
    for r in owid_csv("share-of-individuals-using-the-internet"):
        if r["Entity"] in want and int(r["Year"]) >= 1995:
            want[r["Entity"]].append([yr(r["Year"]), float(list(r.values())[3])])
    return want
gauge("internet", internet)

# Ch5. Share of the world's people living in liberal democracies (V-Dem via OWID), %.
def democracy():
    s = []
    for r in owid_csv("people-living-in-democracies-autocracies"):
        if r["Entity"] == "World" and int(r["Year"]) >= 1975:
            vals = [float(v or 0) for v in list(r.values())[3:8]]
            s.append([yr(r["Year"]), round(vals[4] / sum(vals) * 100, 1)])
    return {"Liberal democracies": s}
gauge("democracy", democracy)

# Ch5. Is a crash building? Greenwood, Hanson, Shleifer & Sorensen (2022) warning signs, US, quarterly:
# 3-year change in debt-to-GDP by sector (BIS via FRED) and 3-year real change in share prices (OECD index / CPI) and house prices (BIS real).
def crash():
    def q(s):  # monthly -> quarter-start, last month of each quarter
        o = {}
        for d, v in s: o[d[:5] + {"01": "01", "02": "01", "03": "01", "04": "04", "05": "04", "06": "04", "07": "07", "08": "07", "09": "07", "10": "10", "11": "10", "12": "10"}[d[5:7]] + "-01"] = v
        return sorted(o.items())
    def ch3(s, pct):
        s = dict(s); ks = sorted(s); out = []
        for k in ks:
            y, m = int(k[:4]), k[5:7]; b = f"{y-3}-{m}-01"
            if b in s and k >= "1990-01-01": out.append([k, round((s[k] / s[b] - 1) * 100 if pct else s[k] - s[b], 1)])
        return out
    cpi = dict(q(fred("CPIAUCSL", "1950-01-01")))
    shares = [(d, v / cpi[d]) for d, v in q(fred("SPASTT01USM661N", "1950-01-01")) if d in cpi]
    return {"Business debt": ch3(fred("QUSNAM770A", "1980-01-01"), False), "Household debt": ch3(fred("QUSHAM770A", "1980-01-01"), False),
            "Real share prices": ch3(shares, True), "Real house prices": ch3(fred("QUSR628BIS", "1980-01-01"), True)}
gauge("crash", crash)

# Ch7. Freedom of expression index, world average (V-Dem via OWID), 0–1.
def expression():
    s = [[yr(r["Year"]), round(float(r["Freedom of expression index"]), 3)] for r in owid_csv("freedom-of-expression-index") if r["Entity"] == "World" and int(r["Year"]) >= 1975]
    return {"World average": s}
gauge("expression", expression)

# Ch8. Reported AI incidents and controversies per year (AI Incident Database via AI Index, via OWID).
gauge("incidents", lambda: {"Reported incidents": [[yr(y), v] for n, y, v in owid_indicator(1227953) if n == "World"]})

# US Census Business Trends and Outlook Survey: share of businesses using AI in the last two weeks, %.
# The question widened in late 2025 ("producing goods or services" -> "any of its business functions"), so two series.
# xlsx read with regexes (no XML parser needed).
def btos():
    import zipfile, html as H
    def book(name):
        with urllib.request.urlopen(urllib.request.Request("https://www.census.gov/hfp/btos/downloads/" + name.replace(" ", "%20"), headers=UA), timeout=60) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
        sn = [n for n in z.namelist() if n.lower() == "xl/sharedstrings.xml"]
        ss = [H.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", si))) for si in re.findall(r"<si>(.*?)</si>", z.read(sn[0]).decode(), re.S)] if sn else []
        names = re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', z.read("xl/workbook.xml").decode())
        relx = {}
        for m in re.finditer(r"<Relationship [^>]*>", z.read("xl/_rels/workbook.xml.rels").decode()):
            t = m.group(0); i = re.search(r'Id="([^"]+)"', t).group(1); g = re.search(r'Target="([^"]+)"', t).group(1)
            relx[i] = "xl/" + g.split("xl/")[-1].lstrip("/")
        out = {}
        for n, rid in names:
            rows = []
            for row in re.findall(r"<row[^>]*>(.*?)</row>", z.read(relx[rid]).decode(), re.S):
                r = {}
                for a, v in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", row, re.S):
                    col = re.search(r'r="([A-Z]+)', a).group(1)
                    m = re.search(r"<v>([^<]*)</v>", v or "") or re.search(r"<t[^>]*>([^<]*)</t>", v or "")
                    val = m.group(1) if m else None
                    if val is not None and 't="s"' in a: val = ss[int(val)]
                    r[col] = H.unescape(val) if val else val
                rows.append(r)
            out[H.unescape(n)] = rows
        return out
    nat = book("National.xlsx")
    dates = {}
    for r in nat["Collection and Reference Dates"][1:]:
        if r.get("D") and r.get("H"):
            dates[r["D"]] = (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(r["H"])))).isoformat()
    def series(rows, qid):
        h = rows[0]
        for r in rows[1:]:
            if r.get("A") == qid and r.get("D") == "Yes":
                pts = [[dates[h[c]], float(v.rstrip("%"))] for c, v in r.items() if c not in "ABCD" and v and v.endswith("%") and h.get(c) in dates]
                return sorted(pts)
        raise ValueError("BTOS AI question not found")
    new = series(nat["Response Estimates"], "7")
    old = series(book("AI Core Questions.xlsx")["National Estimates"], "7")
    return {"Any business function (from late 2025)": new, "Producing goods or services (to 2025)": old}
gauge("btos", btos)
# Bick, Blandin & Deming's Real-Time Population Survey (St. Louis Fed, via FRED): share of US adults 18-64 using generative AI, %, quarterly.
# Self-reported, online panel; 2024 waves reweighted up 5-6 points in 2025 (appraisals.md, graded B for the level).
gauge("rps", lambda: {"Workers, for their job": fred("RPSGENAIUSAGESHAREWORK", "2024-01-01"), "All adults, any use": fred("RPSGENAIUSAGESHAREALL", "2024-01-01")})

# Ch9. METR time horizon: the length of task (in skilled-human minutes) the best model finishes half the time.
def metr():
    # METR's time-horizons page stopped updating (Sep 2026). Source is now the Q4 2026 capability update,
    # headline chart data (TH1.1 + TH2 combined suite, 50% horizon). If METR publishes a newer update, change these URLs.
    page = get("https://metr.org/blog/2026-11-20-q4-2026-capability-update/")
    for u in sorted(set(re.findall(r"/assets/images/q4-2026-capability-update/[0-9a-f]+\.json", page))):
        d = json.loads(get("https://metr.org" + u))
        if d.get("chart") == "headline/panel2": break
    else: raise ValueError("METR headline chart not found")
    t = {x["name"]: x["rows"] for x in d["panels"][0]["tables"]}
    rows = sorted((r for r in t["models"] if r.get("frontier")), key=lambda r: r["released"])
    pts, best = [], 0
    for r in rows:
        if r["horizon_minutes"] > best:
            best = r["horizon_minutes"]; pts.append([r["released"], round(best, 1)])
    return {"Best model": pts, "doubling_days": round(t["frontier trends"][0]["doubling_months"] * 30.44), "latest_model": rows[-1]["model"]}
gauge("metr", metr)

# Remote Labor Index (CAIS + Scale AI): share of real paid remote projects the best AI completes to a client-acceptable standard.
# Dates are when a result was added to the leaderboard, not model release dates.
def rli():
    page = get("https://labs.scale.com/leaderboard/rli")
    flight = "".join(re.findall(r'self.__next_f.push\(\[1,"(.*?)"\]\)', page, flags=re.S)).encode().decode("unicode_escape", errors="ignore")
    rows = [json.loads(m) for m in re.findall(r'\{"model":"[^{}]*?"score":[\d.]+[^{}]*?"createdAt":"[^"]+"[^{}]*\}', flight)]
    rows = sorted({r["model"]: r for r in rows}.values(), key=lambda r: r["createdAt"])
    if len(rows) < 5: raise ValueError("RLI leaderboard not parsed")
    pts, best = [], -1
    for r in rows:
        if r["score"] > best:
            best = r["score"]; pts.append([r["createdAt"][:10], best])
    return {"Best AI": pts, "leader": max(rows, key=lambda r: r["score"])["model"]}
gauge("rli", rli)

json.dump(out, open("data.json", "w"), separators=(",", ":"))
for k, g in G.items():
    print(k, {s: (len(v), v[-1]) if isinstance(v, list) and v else v for s, v in g.items()} if isinstance(g, dict) else g)
