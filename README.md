# CESC 325L lab companion

Optional web companion to the Word lab documents. GitHub Pages serves it from `main`, `/ (root)`:

- All labs: `https://aj-munoz.github.io/CESC325L/`
- One lab: `https://aj-munoz.github.io/CESC325L/#lab03` (Lab 6 side quest: `#lab06s`)

## Files
- `index.html` – the whole app (lab list, lab pages, report, CSV tools)
- `labs/index.json` – the lab list; `"status": "word"` lists a lab without a companion page (Lab 10)
- `labs/labNN.json` – one file per lab
- `media/` – figures taken from the Word documents
- `src/convert.py` – reads a lab .docx into JSON (Consolas text = code; `COMPLETE THIS ON YOUR OWN` / `____` = gaps; `// ...?` comments = comment questions; `✓ Checkpoint` boxes = sign-offs; `Qn.` under Lab Report = report questions)
- `src/extras.py` – what the Word file doesn't carry: build-it-yourself functions (max 3 per lab), Learn more notes, gap self-checks, CSV tools
- `src/ta_codes.json` – checkpoint codes (edit here, then re-run assemble)
- `build/base/` – the converted Word content (assemble reads it)
- `build.py` – single-file copy for offline testing

## Update a lab after editing its Word document
```
python3 -I src/convert.py path/to/CESC325L_Lab3_Buttons_Serial.docx build/base/lab03.json media lab03
python3 -I src/assemble.py
```
Commit `labs/`, `media/` and `src/ta_codes.json`.

Student answers stay in their own browser until they print the report.
