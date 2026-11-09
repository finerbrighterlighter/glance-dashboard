#!/usr/bin/env python3
"""Fetch Jolpica (Ergast) F1 data, write Glance-shaped JSON. Keeps old file on any failure."""
import json, os, sys, urllib.request, datetime
BASE = "https://api.jolpi.ca/ergast/f1/current"
out = sys.argv[1]

def get(path):
    req = urllib.request.Request(f"{BASE}/{path}.json", headers={"User-Agent": "glance-f1-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["MRData"]

def sess(d):
    if not d: return {"date": None, "time": None}
    return {"date": d["date"], "time": d.get("time", "00:00:00Z").rstrip("Z")}

def conv_next(m):
    r = m["RaceTable"]["Races"][0]
    c = r["Circuit"]
    return {"season": int(r["season"]), "round": int(r["round"]), "race": [{
        "raceName": r["raceName"], "round": int(r["round"]),
        "schedule": {"race": sess(r), "qualy": sess(r.get("Qualifying")),
            "fp1": sess(r.get("FirstPractice")), "fp2": sess(r.get("SecondPractice")),
            "fp3": sess(r.get("ThirdPractice")),
            "sprintQualy": sess(r.get("SprintQualifying") or r.get("SprintShootout")),
            "sprintRace": sess(r.get("Sprint"))},
        "circuit": {"circuitName": c["circuitName"], "country": c["Location"]["country"],
                    "city": c["Location"]["locality"]}}]}

def conv_drivers(m):
    l = m["StandingsTable"]["StandingsLists"][0]
    return {"season": int(l["season"]), "drivers_championship": [{
        "position": int(s["position"]), "points": float(s["points"]) if "." in s["points"] else int(s["points"]),
        "wins": int(s["wins"]),
        "driver": {"shortName": s["Driver"].get("code", s["Driver"]["familyName"][:3].upper())},
        "team": {"teamName": s["Constructors"][-1]["name"] if s["Constructors"] else ""}}
        for s in l["DriverStandings"]]}

def conv_cons(m):
    l = m["StandingsTable"]["StandingsLists"][0]
    return {"season": int(l["season"]), "constructors_championship": [{
        "position": int(s["position"]), "points": float(s["points"]) if "." in s["points"] else int(s["points"]),
        "wins": int(s["wins"]), "team": {"teamName": s["Constructor"]["name"]}}
        for s in l["ConstructorStandings"]]}

rc = 0
for name, path, fn in (("next", "next", conv_next), ("drivers", "driverstandings", conv_drivers),
                       ("constructors", "constructorstandings", conv_cons)):
    try:
        data = fn(get(path))
        tmp = os.path.join(out, f".{name}.tmp")
        with open(tmp, "w") as f: json.dump(data, f)
        os.replace(tmp, os.path.join(out, f"{name}.json"))
    except Exception as e:
        rc = 1
        print(f"{datetime.datetime.now().astimezone().isoformat(timespec='seconds')} f1 cache: {name} failed: {e!r}", file=sys.stderr)
sys.exit(rc)
