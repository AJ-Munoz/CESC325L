"""Build labs/*.json from the converted Word content (build/base) plus src/extras.py.

  python3 -I src/convert.py ... (once per lab)  ->  build/base/labNN.json
  python3 -I src/assemble.py                    ->  labs/labNN.json, labs/index.json, src/ta_codes.json
"""
import json, re, random, base64, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from extras import LABS, EXTRAS  # noqa: E402

WORDS = ["apogee", "perigee", "orbit", "thrust", "vector", "gimbal", "telemetry", "payload", "nozzle", "pitch",
         "yaw", "roll", "comet", "nebula", "quasar", "zenith", "nadir", "ion", "plasma", "booster", "rover",
         "lander", "beacon", "radar", "servo", "gyro", "photon", "eclipse", "solstice", "meteor"]

codes_path = ROOT / "src" / "ta_codes.json"
codes = json.loads(codes_path.read_text()) if codes_path.exists() else {}
rng = random.Random()


def code_for(lab, cid):
    key = f"{lab}.{cid}"
    if key not in codes:
        codes[key] = f"{rng.choice(WORDS)}-{rng.choice([x for x in range(10, 100) if x not in (13, 14, 69, 88)])}"
    return codes[key]


def enc(s):
    return base64.b64encode(s.encode()).decode()


FN = re.compile(r"^\w[\w\s\*&<>:]*?\b(\w+)\s*\([^;]*\)\s*\{")


def split_function(blocks, name):
    """Find function `name` in a code block, split it out, return index of the new block."""
    for i, b in enumerate(blocks):
        if b["t"] != "code":
            continue
        lines = b["code"]
        for li, l in enumerate(lines):
            m = FN.match(l)
            if m and m.group(1) == name:
                depth, n = 0, 0
                for l2 in lines[li:]:
                    n += 1
                    depth += l2.count("{") - l2.count("}")
                    if depth <= 0:
                        break
                before, fn, after = lines[:li], lines[li:li + n], lines[li + n:]
                strip = lambda xs: xs[next((k for k, x in enumerate(xs) if x.strip()), len(xs)):]
                before = list(reversed(strip(list(reversed(before)))))
                after = strip(after)
                new = []
                if before:
                    new.append(dict(b, code=before))
                    new[-1].pop("learn", None)
                new.append({"t": "build", "id": "b_" + name, "code": fn})
                if after:
                    new.append({"t": "code", "code": after})
                blocks[i:i + 1] = new
                return i + (1 if before else 0)
    raise SystemExit(f"function {name} not found")


fname = lambda n: f"{n}.json" if n.startswith("ble") else f"lab{n}.json"


def build_lab(n):
    lab = json.loads((ROOT / "build" / "base" / fname(n)).read_text())
    ex = EXTRAS.get(n, {})
    lab["id"] = fname(n)[:-5]
    lab["footer"] = "ERAU Prescott · Fall 2026"
    lab.setdefault("note", "The Word lab document is your main reference. This page is optional: use it if it helps you work through the lab.")
    for name, spec in ex.get("builds", {}).items():
        for s in lab["sections"]:
            if any(b["t"] == "code" and any(FN.match(l) and FN.match(l).group(1) == name for l in b["code"]) for b in s["blocks"]):
                k = split_function(s["blocks"], name)
                s["blocks"][k].update(spec)
                break
        else:
            raise SystemExit(f"lab{n}: build {name} not found")
    for L in ex.get("learn", []):
        hit = False
        for s in lab["sections"]:
            for b in s["blocks"]:
                if b["t"] in ("code", "build") and any(L["at"] in l for l in b["code"]):
                    b["learn"] = L["notes"]
                    hit = True
                    break
            if hit:
                break
        if not hit:
            raise SystemExit(f"lab{n}: learn anchor not found: {L['at']}")
    if ex.get("checks"):
        chk = {}
        for gid, spec in ex["checks"].items():
            spec = dict(spec)
            for k in ("ref", "accept", "show"):
                if k in spec:
                    spec[k] = enc(spec[k]) if isinstance(spec[k], str) else [enc(x) for x in spec[k]]
            chk[gid] = spec
        lab["checks"] = chk
    for Dn in ex.get("downloads", []):
        hit = [b for sec in lab["sections"] for b in sec["blocks"] if b["t"] == "code" and any(Dn["at"] in l for l in b["code"])]
        if not hit:
            raise SystemExit(f"lab{n}: download anchor not found")
        hit[0]["download"] = Dn["name"]
    for T in ex.get("tools", []):
        done = False
        for s in lab["sections"]:
            for i, b in enumerate(s["blocks"]):
                if b["t"] == "code" and any(T["after"] in l for l in b["code"]):
                    s["blocks"].insert(i + 1, {"t": "tool", "tool": T["tool"]})
                    done = True
                    break
            if done:
                break
        if not done:
            raise SystemExit(f"lab{n}: tool anchor not found")
    for s in lab["sections"]:
        for b in s["blocks"]:
            if b["t"] == "check":
                b["pw"] = code_for(n, b["id"])
    nb = sum(b["t"] == "build" for s in lab["sections"] for b in s["blocks"])
    assert nb <= 3, f"lab{n} has {nb} build functions"
    return lab


index = []
out = ROOT / "labs"
out.mkdir(exist_ok=True)
for n, status in LABS:
    base = json.loads((ROOT / "build" / "base" / fname(n)).read_text())
    entry = {"n": n, "id": fname(n)[:-5], "title": base["title"], "subtitle": base["subtitle"], "status": status}
    index.append(entry)
    if status in ("companion", "online"):
        lab = build_lab(n)
        for s in lab["sections"]:
            for b in s["blocks"]:
                if b["t"] == "mc":
                    b["answer"] = enc(str(b["answer"]))
        (out / fname(n)).write_text(json.dumps(lab, ensure_ascii=False, indent=1))
        entry["checkpoints"] = sum(b["t"] == "check" for s in lab["sections"] for b in s["blocks"])
        entry["builds"] = sum(b["t"] == "build" for s in lab["sections"] for b in s["blocks"])
(out / "index.json").write_text(json.dumps({"course": "CESC 325L — Fundamentals of Applied Microcontrollers Lab", "term": "ERAU Prescott · Fall 2026", "labs": index}, ensure_ascii=False, indent=1))
codes_path.write_text(json.dumps(codes, indent=1))
for e in index:
    print(e["n"], e["status"], e.get("builds", ""), e.get("checkpoints", ""), e["title"])
