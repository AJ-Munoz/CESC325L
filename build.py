"""Single-file copy for offline testing: python3 build.py -> dist/companion_single.html
(lab data and figures inlined, so it also opens from file://). The repo itself uses index.html + labs/ + media/."""
import json, pathlib, base64
root = pathlib.Path(__file__).parent
ix = json.loads((root / "labs/index.json").read_text())
labs = {}
for l in ix["labs"]:
    f = root / "labs" / ((l.get("id") or "lab" + l["n"]) + ".json")
    if f.exists():
        d = json.loads(f.read_text())
        for s in d["sections"]:
            for b in s["blocks"]:
                if b["t"] == "img":
                    p = root / b["src"]
                    b["src"] = "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
        labs[d["id"]] = d
blob = json.dumps({"index": ix, "labs": labs}, ensure_ascii=False).replace("</", "<\\/")
html = (root / "index.html").read_text().replace("<!--LAB-DATA-->", f'<script type="application/json" id="lab-data">{blob}</script>')
out = root / "dist" / "companion_single.html"; out.parent.mkdir(exist_ok=True); out.write_text(html)
print("wrote", out, len(html))
