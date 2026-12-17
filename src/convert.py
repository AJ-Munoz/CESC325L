"""Convert a CESC 325L lab .docx into the companion's lab JSON (base content only).

Usage: python3 -I src/convert.py LAB.docx OUT.json MEDIA_DIR PREFIX

How the Word document is read:
  - a paragraph whose text is all Consolas            -> code line (consecutive lines form one code block)
  - Consolas runs inside a normal paragraph            -> `inline code`
  - Heading 1                                          -> section; Heading 2/3 -> subheading
  - 1-column tables                                    -> one callout per row ("✓ ..." rows -> checkpoints)
  - other tables                                       -> data tables
  - "Qn." paragraphs under "Lab Report"                -> report questions
  - bold-led paragraphs in a "choose/extension/make it yours" section -> checkbox options
  - in code: COMPLETE THIS ON YOUR OWN / ____          -> required gaps
  - in code: a // comment containing "?"               -> comment question
"""
import sys, re, json, pathlib
import docx
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml.ns import qn

CODE_FONTS = {"Consolas", "Courier New", "Cascadia Mono", "Cascadia Code", "Menlo", "Lucida Console"}


def run_font(r):
    f = r.font.name
    if f:
        return f
    rpr = r._element.rPr
    if rpr is not None and rpr.rFonts is not None:
        return rpr.rFonts.get(qn("w:ascii"))
    return None


def is_code_run(r):
    return (run_font(r) or "") in CODE_FONTS


def para_kind(p):
    runs = [r for r in p.runs if r.text.strip()]
    if not runs:
        return "blank"
    if all(is_code_run(r) for r in runs):
        return "code"
    return "text"


def code_text(p):
    return "".join(r.text for r in p.runs).replace("\t", "  ").rstrip()


def rich(p):
    """Paragraph -> light markdown: **bold**, *italic*, `code`."""
    segs = []
    for r in p.runs:
        t = r.text.replace("\t", " ")
        if not t:
            continue
        if is_code_run(r) and t.strip():
            st = "c"
        elif r.bold and t.strip():
            st = "b"
        elif r.italic and t.strip():
            st = "i"
        else:
            st = ""
        if segs and segs[-1][0] == st:
            segs[-1][1] += t
        else:
            segs.append([st, t])
    out = ""
    for st, t in segs:
        if not st:
            out += t
            continue
        lead = t[: len(t) - len(t.lstrip())]
        trail = t[len(t.rstrip()):]
        core = t.strip()
        mark = {"b": "**", "i": "*", "c": "`"}[st]
        out += lead + mark + core + mark + trail
    out = re.sub(r"\*\*\s*\*\*", "", out)
    return re.sub(r"[ \u00a0]{2,}", " ", out).strip()


def plain(p):
    return re.sub(r"\s+", " ", p.text).strip()


def lead_bold(p):
    """Text of the bold runs at the start of a paragraph."""
    t = ""
    for r in p.runs:
        if not r.text.strip() and not t:
            continue
        if r.bold:
            t += r.text
        else:
            break
    return re.sub(r"\s+", " ", t).strip()


def images_in(p, doc, media, prefix, counter):
    out = []
    for blip in p._element.iter(qn("a:blip")):
        rid = blip.get(qn("r:embed"))
        if not rid:
            continue
        part = doc.part.related_parts[rid]
        ext = pathlib.Path(part.partname).suffix or ".png"
        counter[0] += 1
        name = f"{prefix}_fig{counter[0]}{ext}"
        (media / name).write_bytes(part.blob)
        out.append({"t": "img", "src": "media/" + name, "alt": ""})
    return out


GAP_RE = re.compile(r"COMPLETE THIS ON YOUR OWN|_{3,}")


def find_comment(line):
    """Index of a // comment outside string/char literals, or -1."""
    q = None
    i = 0
    while i < len(line) - 1:
        c = line[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
        elif line.startswith("//", i):
            return i
        i += 1
    return -1


def blanks(text, M):
    """Prose blanks (_____) become fill-in gaps b1, b2 ... labelled with the words before them."""
    def one(m):
        M.b += 1
        before = re.sub(r"\[\[gap:[^\]]*\]\]", "…", text[:m.start()])
        before = re.sub(r"\s+", " ", re.sub(r"_{3,}", "…", re.sub(r"[*`]", "", before))).strip()
        seg = re.split(r"(?<=[.:;])\s+", before)[-1]
        seg = seg if len(seg) <= 40 else "…" + seg[-40:].lstrip()
        after = re.match(r"\s*([^.,;:()\n_]{0,16})", text[m.end():]).group(1).strip()
        after = re.sub(r"[*`]", "", after).split(" ")[0] if after else ""
        lab = (seg + " ▢" + (" " + after if after else "")).replace("]", ")").replace("|", "/")
        return f"[[gap:b{M.b}|{lab}]]"
    return re.sub(r"_{3,}", one, text)


class Marks:
    def __init__(self):
        self.g = 0
        self.a = 0
        self.b = 0
        self.w = 0


def mark_code(lines, M):
    out = []
    for line in lines:
        ci = find_comment(line)
        code, com = (line, "") if ci < 0 else (line[:ci], line[ci:])
        # gaps in the code part
        def gap(m):
            M.g += 1
            return f"[[gap:g{M.g}|@@]]"
        code2 = GAP_RE.sub(gap, code)
        # a comment that says COMPLETE THIS ON YOUR OWN is a gap if the code had none
        if com and "COMPLETE THIS ON YOUR OWN" in com:
            hint = com.split("COMPLETE THIS ON YOUR OWN", 1)[1].lstrip(" :—-").strip()
            if code2 == code:  # whole-line gap
                M.g += 1
                indent = code[: len(code) - len(code.lstrip())] if code.strip() else line[: len(line) - len(line.lstrip())]
                lab = hint or "complete this part on your own"
                out.append((code.rstrip() + " " if code.strip() else indent) + f"[[gap:g{M.g}|{lab}]]")
                continue
            com = ("// " + hint) if hint else ""
            labtxt = hint
            from_gap = True
        else:
            labtxt = ""
            from_gap = False
        # label each gap with its line
        ctx = re.sub(r"\[\[gap:g\d+\|@@\]\]", "▢", code2).strip()
        ctx = (ctx[:60] + "…") if len(ctx) > 61 else ctx
        lab = ctx + (f" ({labtxt})" if labtxt else "")
        code2 = code2.replace("@@", lab.replace("]", ")").replace("|", "/"))
        # comment questions
        ctext = com[2:].strip() if com else ""
        if com and not from_gap and "COMPLETE THIS" not in com and not re.match(r"^\d+\.", ctext) and ("?" in com or re.match(r"^(Explain|Why|What|How)\b", ctext)):
            M.a += 1
            q = com[2:].strip().replace("]", ")").replace("|", "/")
            out.append(code2.rstrip() + ("  " if code2.strip() else "") + f"[[ask:a{M.a}|{q}]]")
        else:
            out.append(code2 + com)
    return out


def convert(path, out_json, media, prefix):
    doc = docx.Document(path)
    media.mkdir(parents=True, exist_ok=True)
    imgc = [0]
    M = Marks()
    lab = {"id": prefix, "course": "", "title": "", "subtitle": "", "libraries": "", "sections": []}
    head = []
    sec = None
    code_buf, blank_run = [], 0
    in_report = False
    choose = False

    def flush_code():
        nonlocal code_buf
        if code_buf:
            while code_buf and not code_buf[-1].strip():
                code_buf.pop()
            add({"t": "code", "code": mark_code(code_buf, M)})
        code_buf = []

    def add(b):
        nonlocal sec
        if sec is None:
            sec = {"id": "intro", "title": "Overview", "blocks": []}
            lab["sections"].append(sec)
        sec["blocks"].append(b)

    last_q = None
    for el in doc.element.body.iterchildren():
        tag = el.tag.split("}")[1]
        if tag == "p":
            p = Paragraph(el, doc)
            imgs = images_in(p, doc, media, prefix, imgc)
            kind = para_kind(p)
            style = p.style.name if p.style is not None else "Normal"
            if kind == "code":
                code_buf.extend([""] * blank_run if code_buf else [])
                blank_run = 0
                code_buf.extend(code_text(p).split("\n"))
                continue
            if kind == "blank" and not imgs:
                if code_buf:
                    blank_run += 1
                continue
            blank_run = 0
            flush_code()
            for im in imgs:
                add(im)
            if kind == "blank":
                continue
            text = rich(p)
            if not lab["sections"] and sec is None and style.startswith("Normal") or (style == "List Paragraph" and not lab["sections"]):
                if not head or len(head) < 3:
                    head.append(plain(p))
                    continue
            if style == "Heading 1" or (style.startswith("Normal") and re.match(r"^Part \d+\s+[—-]", plain(p)) and lead_bold(p) and len(lead_bold(p)) >= len(plain(p)) - 2):
                title = plain(p)
                sid = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "s"
                sec = {"id": sid, "title": title, "blocks": []}
                if re.match(r"(background|quick reference)", title, re.I):
                    sec["fold"] = True
                in_report = bool(re.match(r"lab report", title, re.I))
                choose = bool(re.search(r"choose|make it yours|extension", title, re.I))
                lab["sections"].append(sec)
                last_q = None
                continue
            if style in ("Heading 2", "Heading 3"):
                if in_report:
                    m = re.match(r"^\s*Q(\d+)\.\s*", plain(p))
                    if m:
                        last_q = {"t": "q", "id": "q" + m.group(1), "label": "Q" + m.group(1), "text": plain(p)[m.end():]}
                        add(last_q)
                        continue
                    if last_q is not None and not (len(plain(p)) < 40 and re.search(r"question|conclusion|code|calculation|schematic|analysis|pre-lab|report|reflection", plain(p), re.I)):
                        last_q["text"] += "\n\n" + plain(p)
                        continue
                add({"t": "h", "text": plain(p), "lv": int(style[-1])})
                last_q = None
                continue
            # a lead line right after a heading-1 that is all italic -> section lead
            if sec and not sec["blocks"] and "lead" not in sec and text.startswith("*") and text.endswith("*") and not text.startswith("**"):
                sec["lead"] = text.strip("*").strip()
                continue
            m = re.match(r"^\**\s*Q(\d+)\.\s*\**\s*", text)
            if in_report and m:
                body = re.sub(r"^\**\s*Q\d+\.\s*\**\s*", "", text).strip()
                q = {"t": "q", "id": "q" + m.group(1), "label": "Q" + m.group(1), "text": body}
                if re.search(r"\b(include|paste)\b.*(\bcode\b|function|\.ino\b)|\bfinal code\b", body, re.I):
                    q["mono"] = True
                add(q)
                last_q = q
                continue
            if in_report and last_q is not None and style != "Heading 2":
                last_q["text"] += "\n\n" + text
                continue
            lb = lead_bold(p)
            if choose and lb and len(lb) < 90 and (lb.rstrip().endswith((":", "—", "-")) or re.search(r"—\s*$", lb)):
                blk = sec["blocks"][-1] if sec["blocks"] and sec["blocks"][-1]["t"] == "choice" else None
                if blk is None:
                    blk = {"t": "choice", "id": "ext", "options": []}
                    add(blk)
                rest = text
                bl = "**" + lb + "**"
                if rest.startswith(bl):
                    rest = rest[len(bl):].strip()
                else:
                    rest = re.sub(r"^\*\*.*?\*\*\s*", "", rest)
                blk["options"].append({"id": chr(65 + len(blk["options"])), "label": lb.rstrip(":—- ").strip(), "text": rest})
                continue
            if style == "List Paragraph":
                if sec and sec["blocks"] and sec["blocks"][-1]["t"] == "list" and sec["blocks"][-1].get("lp"):
                    sec["blocks"][-1]["items"].append(blanks(text, M))
                else:
                    add({"t": "list", "items": [blanks(text, M)], "lp": True})
                continue
            text = blanks(text, M)
            add({"t": "p", "text": text})
            if "COMPLETE THIS ON YOUR OWN" in text:
                M.w += 1
                wl = re.sub(r"[*`]", "", text.split("COMPLETE THIS ON YOUR OWN")[0]).strip(" .:") or "Write this part on your own"
                add({"t": "write", "id": f"w{M.w}", "label": wl})
        elif tag == "tbl":
            flush_code()
            blank_run = 0
            t = Table(el, doc)
            ncols = len(t.columns)
            if ncols == 1:
                for row in t.rows:
                    cell = row.cells[0]
                    paras = [x for x in cell.paragraphs]
                    texts, codes = [], []
                    for x in paras:
                        k = para_kind(x)
                        if k == "code":
                            codes.extend(code_text(x).split("\n"))
                        elif k == "text":
                            texts.append(rich(x))
                    if not texts and not codes:
                        continue
                    first = paras[0] if paras else None
                    title = ""
                    for x in paras:
                        if x.text.strip():
                            title = lead_bold(x)
                            break
                    body = blanks("\n\n".join(texts), M)
                    if title:
                        bt = "**" + title + "**"
                        # strip the bold title from the body
                        body = re.sub(r"^\*\*" + re.escape(title).replace("\\ ", r"\s*") + r"\*\*\s*", "", body)
                        if body.startswith(title):
                            body = body[len(title):].strip()
                    if not lab["sections"] and re.match(r"required", title, re.I):
                        lab["libraries"] = re.sub(r"\*\*|`", "", body).strip()
                        lab["libraries_label"] = title
                        continue
                    if title.startswith("✓") or body.startswith("✓"):
                        name = re.sub(r"^✓\s*(final\s+)?checkpoint\s*:?\s*", "", title, flags=re.I).strip(" .:—-")
                        fin = bool(re.search(r"final", title, re.I))
                        add({"t": "check", "id": "", "name": name or ("Final" if fin else ""), "text": body})
                    else:
                        tl = title.lower()
                        kind = "brief" if "briefing" in tl else "warn" if ("watch out" in tl or "flight test" in tl) else "built" if "what you just built" in tl else "info"
                        add({"t": "callout", "kind": kind, "title": title, "text": body})
                    if codes:
                        add({"t": "code", "code": mark_code(codes, M)})
            else:
                rows = []
                for r in t.rows:
                    cells = []
                    seen = set()
                    for c in r.cells:
                        if id(c._tc) in seen:
                            continue
                        seen.add(id(c._tc))
                        cells.append(re.sub(r"\s+", " ", c.text).strip())
                    rows.append(cells)
                add({"t": "table", "head": rows[0], "rows": rows[1:]})
    flush_code()
    # header lines
    for h in head:
        if h.startswith("CESC"):
            lab["course"] = h
        elif re.match(r"Lab\s*\d", h) and not lab["title"]:
            lab["title"] = h
        elif not lab["subtitle"] and h != lab["title"]:
            lab["subtitle"] = h
    # name and number checkpoints
    n = 0
    for s in lab["sections"]:
        for b in s["blocks"]:
            if b["t"] == "check":
                n += 1
                b["id"] = f"c{n}"
                if not b["name"]:
                    b["name"] = re.sub(r"^(Part \d+).*", r"\1", s["title"]) if s["title"].startswith("Part") else s["title"]
            b.pop("lp", None)
    lab["sections"] = [s for s in lab["sections"] if s["blocks"] or s.get("lead")]
    pathlib.Path(out_json).write_text(json.dumps(lab, ensure_ascii=False, indent=1))
    return lab


if __name__ == "__main__":
    lab = convert(sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4])
    print(lab["title"], "|", len(lab["sections"]), "sections")
