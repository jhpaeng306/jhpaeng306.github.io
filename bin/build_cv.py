"""Build the CV PDF from _data/cv.yml and _bibliography/papers.bib.

Writes cv/build/header.tex and cv/build/body.tex (macro calls only), then
compiles cv/cv.tex to assets/pdf/CV.pdf if latexmk is installed.
All styling lives in cv/cv.tex.
"""

import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import bibtexparser
import yaml

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "cv/build"
PDF = ROOT / "assets/pdf/CV.pdf"
DATE_FORMAT = "%b %Y"  # "Sep 2024"; use "%Y" for the year only
# PDF section order (cv.yml keys, plus "Publications" from papers.bib). Sections not listed go last.
ORDER = ["Education", "Summer Schools", "Interests", "Publications", "Awards", "Teaching", "Experience",
         "Activities", "Skills", "Languages"]
LINKS = {"doi": ("DOI", "https://doi.org/"), "arxiv": ("arXiv", "https://arxiv.org/abs/"),  # papers.bib field:
         "html": ("HTML", ""), "pdf": ("PDF", ""), "code": ("Code", ""),                     # (label, URL prefix)
         "slides": ("Slides", ""), "poster": ("Poster", ""), "video": ("Video", "")}

CONFIG = yaml.safe_load((ROOT / "_config.yml").read_text())
SITE = CONFIG["url"].rstrip("/")
ME = CONFIG["scholar"]
SPECIAL = {c: "\\" + c for c in "&%$#_{}"} | {
    "\\$": r"\$", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "\\": r"\textbackslash{}"}
TOKEN = re.compile(r"(?<!\\)(\$[^$]+?(?<!\\)\$)|\[([^\]]+)\]\(([^)\s]+)\)")  # $math$ or [text](url)


def cmd(name, *args):
    return "\\" + name + "".join("{" + (a or "") + "}" for a in args)


def url(u):
    """Absolute URL; bare file names are files in assets/pdf/ (al-folio convention)."""
    u = u if "://" in u else SITE + (u if u.startswith("/") else "/assets/pdf/" + u)
    return u.replace("%", r"\%").replace("#", r"\#")


def plain(s):
    s = re.sub(r"\\\$|[&%$#_{}~^\\]", lambda m: SPECIAL[m[0]], s)
    s = re.sub(r'"(.+?)"', r"``\1''", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)
    return re.sub(r"\*(.+?)\*", r"\\textit{\1}", s)


def tex(s):
    """cv.yml text to LaTeX: escape, keep $math$, convert [text](url), **bold**, *italic*."""
    s, out, pos = "" if s is None else str(s), [], 0
    for m in TOKEN.finditer(s):
        out += [plain(s[pos:m.start()]), m[1] or cmd("href", url(m[3]), plain(m[2]))]
        pos = m.end()
    return "".join(out) + plain(s[pos:])


def when(d):
    return d.strftime(DATE_FORMAT) if isinstance(d, date) else tex(d)


def period(e):
    if "start_date" not in e:
        return when(e.get("date"))
    return f"{when(e['start_date'])} -- {when(e.get('end_date')) or 'Present'}"


def highlights(items):
    if not items:
        return ""
    return "\n\\begin{cvhighlights}\n" + "".join(f"  \\item {tex(h)}\n" for h in items) + "\\end{cvhighlights}"


def entry(e):
    title = tex(e.get("institution") or e.get("company") or e.get("title"))
    title = cmd("href", url(e["url"]), title) if e.get("url") else title
    if "institution" in e:
        sub = ", ".join(tex(e[k]) for k in ("studyType", "area") if e.get(k))
        return cmd("cventry", title, tex(e.get("location")), sub, period(e)) + highlights(e.get("highlights"))
    if "company" in e:
        sub = r" \textperiodcentered{} ".join(tex(e[k]) for k in ("position", "summary") if e.get(k))
        return cmd("cventry", title, tex(e.get("location")), sub, period(e)) + highlights(e.get("highlights"))
    if "title" in e:
        return cmd("cvaward", title, tex(e.get("awarder")), period(e)) + highlights([e["summary"]] if e.get("summary") else None)
    if "keywords" in e:
        return cmd("cvitem", tex(e["name"]), ", ".join(map(tex, e["keywords"])))
    if "language" in e:
        return cmd("cvitem", tex(e["language"]), tex(e.get("fluency")))
    return cmd("cvitem", tex(e.get("label")), tex(e.get("details") or e.get("bullet")))


def section(title, entries):
    return "\n\n".join([cmd("cvsection", tex(title))] + [entry(e) for e in entries])


def author(name):
    last, first = [p.strip() for p in name.split(",", 1)] if "," in name else name.rsplit(" ", 1)[::-1]
    short = " ".join("-".join(p[0] + "." for p in w.split("-")) for w in first.split()) + " " + last
    return cmd("me", short.strip()) if last in ME["last_name"] and first in ME["first_name"] else short.strip()


def authors(field):
    n = [author(a) for a in re.split(r"\s+and\s+", " ".join(field.split()))]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + "," * (len(n) > 2) + " and " + n[-1]


def venue(b):
    """'Journal, 543(2), 128925' from journal/booktitle, volume, number, pages."""
    vol = b.get("volume", "") + (f"({b['number']})" if b.get("number") else "")
    return ", ".join(x for x in (b.get("journal") or b.get("booktitle"), vol, b.get("pages")) if x)


def papers():
    with open(ROOT / "_bibliography/papers.bib") as f:
        bib = sorted(bibtexparser.load(f).entries, key=lambda b: b.get("year", ""), reverse=True)
    items = [cmd("cvpaper", authors(b["author"]), b["title"], venue(b), b.get("year"), b.get("note"),
                 " ".join(cmd("cvlink", url(prefix + b[k]), label) for k, (label, prefix) in LINKS.items() if b.get(k)))
             for b in bib]
    return cmd("cvsection", "Publications") + "\n\\begin{cvpapers}\n" + "\n".join(items) + "\n\\end{cvpapers}"


def main():
    cv = yaml.safe_load((ROOT / "_data/cv.yml").read_text())["cv"]
    header = {k: tex(cv.get(k)) for k in ("name", "label", "email", "location")} | {"site": SITE.split("://")[1]}
    blocks = {t: section(t, e) for t, e in cv["sections"].items()} | {"Publications": papers()}
    titles = [t for t in ORDER if t in blocks] + [t for t in blocks if t not in ORDER]

    BUILD.mkdir(exist_ok=True)
    (BUILD / "header.tex").write_text("".join(cmd("newcommand", "\\cv" + k, v) + "\n" for k, v in header.items()))
    (BUILD / "body.tex").write_text("\n\n".join(blocks[t] for t in titles) + "\n")

    if not shutil.which("latexmk"):
        print("latexmk not found: wrote cv/build/*.tex only (CI builds the PDF).")
        return
    subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "-outdir=build", "cv.tex"],
                   cwd=ROOT / "cv", check=True)
    shutil.copy(BUILD / "cv.pdf", PDF)


if __name__ == "__main__":
    main()
