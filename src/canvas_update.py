"""Apply the standard companion changes to a Canvas course export (.imscc).

  python3 -I src/canvas_update.py EXPORT.imscc DOCX_DIR OUT.imscc

- Replaces each CESC325L_*.docx in the export with the newer copy in DOCX_DIR (same file name)
  and regenerates its PDF with LibreOffice.
- Adds "Lab companion (optional)" (External URL, new tab) as the first item of the first module,
  unless an item with that URL is already there.
Run it on a copy; inspect the result after importing into an empty course.
"""
import sys, re, uuid, shutil, subprocess, tempfile, zipfile, pathlib, hashlib

URL = "https://aj-munoz.github.io/CESC325L/"
TITLE = "Lab companion (optional): build, check, sign off, print your report"

src, docx_dir, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
work = pathlib.Path(tempfile.mkdtemp())
with zipfile.ZipFile(src) as z:
    z.extractall(work)

# 1) newer Word files and their PDFs
media = work / "web_resources" / "Uploaded Media"
md5 = lambda p: hashlib.md5(p.read_bytes()).hexdigest()
changed = []
for old in sorted(media.glob("CESC325L_*.docx")):
    new = docx_dir / old.name
    if new.exists() and md5(new) != md5(old):
        shutil.copy(new, old)
        changed.append(old)
if changed:
    pdfdir = pathlib.Path(tempfile.mkdtemp())
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(pdfdir), *map(str, changed)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
    for d in changed:
        pdf = pdfdir / (d.stem + ".pdf")
        if pdf.exists() and (media / pdf.name).exists():
            shutil.copy(pdf, media / pdf.name)
print("updated:", ", ".join(d.stem for d in changed) or "none")

# 2) companion link in the first module
mm = work / "course_settings" / "module_meta.xml"
m = mm.read_text()
if URL in m:
    print("companion link already present")
else:
    item, res = "g" + uuid.uuid4().hex, "g" + uuid.uuid4().hex
    a = m.index("<module "); b = m.index("</module>", a)
    mod = re.sub(r"<position>(\d+)</position>(\s*<new_tab)", lambda x: f"<position>{int(x.group(1)) + 1}</position>{x.group(2)}", m[a:b])
    entry = (f'<items>\n      <item identifier="{item}">\n        <content_type>ExternalUrl</content_type>\n        <workflow_state>active</workflow_state>\n'
             f'        <title>{TITLE}</title>\n        <identifierref>{res}</identifierref>\n        <url>{URL}</url>\n        <position>1</position>\n'
             f'        <new_tab>true</new_tab>\n        <indent>0</indent>\n        <link_settings_json>null</link_settings_json>\n      </item>')
    mod = mod.replace("<items>", entry, 1) if "<items>" in mod else mod.replace("</title>", "</title>\n    " + entry + "\n    </items>", 1)
    mm.write_text(m[:a] + mod + m[b:])
    man = work / "imsmanifest.xml"
    s = man.read_text()
    first = re.search(r'(<item identifier="LearningModules">\s*<item identifier="[^"]+">\s*<title>[^<]*</title>)', s)
    s = s.replace(first.group(1), first.group(1) + f'\n          <item identifier="{item}" identifierref="{res}">\n            <title>{TITLE}</title>\n          </item>', 1)
    s = s.replace("<resources>", f'<resources>\n    <resource identifier="{res}" type="imswl_xmlv1p1">\n      <file href="{res}.xml"/>\n    </resource>', 1)
    man.write_text(s)
    (work / f"{res}.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<webLink xmlns="http://www.imsglobal.org/xsd/imsccv1p1/imswl_v1p1">\n'
        f'  <title>{TITLE}</title>\n  <url href="{URL}"/>\n</webLink>\n')
    print("companion link added to the first module")

# 3) repack, manifest first
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(work / "imsmanifest.xml", "imsmanifest.xml")
    for p in sorted(work.rglob("*")):
        if p.is_file() and p.name != "imsmanifest.xml" or (p.is_file() and p.parent != work):
            z.write(p, p.relative_to(work).as_posix())
print("wrote", out)
