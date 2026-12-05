"""python3 test_churchcal.py: published-value checks, plus parity with churchcal.js (needs node)."""
import datetime, json, os, subprocess, sys
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calendar")
sys.path.insert(0, HERE)
import churchcal as C

T = json.load(open(os.path.join(HERE, "churchcal_checks.json"), encoding="utf-8"))
bad = 0
def eq(what, got, want):
    global bad
    if got != want:
        bad += 1
        print("FAIL", what, "got", got, "want", want)
for y, d in T["pascha"].items():
    eq("pascha " + y, C.pascha(int(y)).isoformat(), d)
for d, t in T["tone"].items():
    eq("tone " + d, C.tone(d), t)
for d, n in T["names"].items():
    x = C.day(d)
    g = x["movable"] or x["sunday"] or x["feast"]
    eq("name " + d, n if g and n.startswith(g) else g, n)
for d, f in T["fast"].items():
    eq("fast " + d, C.fast(d), f)

# parity with the JS version, every day 2000-2100
js = """const C=require('./churchcal.js');const o={days:[],feasts:[]};
for(let d=new Date(2000,0,1);d<=new Date(2100,11,31);d.setDate(d.getDate()+1)){o.days.push(C.day(new Date(d)));
 if(d.getDate()===1) o.feasts.push(C.nextFeasts(new Date(d),8));}
process.stdout.write(JSON.stringify(o));"""
try:
    ref = json.loads(subprocess.run(["node", "-e", js], cwd=HERE, capture_output=True, text=True, encoding="utf-8",
                                    check=True).stdout)
except FileNotFoundError:
    ref = None
    print("node not found: parity check skipped")
if ref:
    d, i, j = datetime.date(2000, 1, 1), 0, 0
    while d <= datetime.date(2100, 12, 31):
        if C.day(d) != ref["days"][i]:
            bad += 1
            if bad < 10: print("PARITY", d, C.day(d), ref["days"][i])
        if d.day == 1:
            if C.next_feasts(d, 8) != ref["feasts"][j]:
                bad += 1
                if bad < 10: print("PARITY feasts", d)
            j += 1
        d += datetime.timedelta(days=1); i += 1
    print("parity checked", i, "days")
print(f"{bad} failed" if bad else "all checks passed")
sys.exit(1 if bad else 0)
