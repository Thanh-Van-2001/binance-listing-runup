"""Build the draft: numbers -> LaTeX -> PDF, check the log, write a flattened single-file source for submission,
copy the PDF to D:/holy_grail/out. Run from anywhere: python scripts/build.py
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
OUTPDF = r"D:\holy_grail\out\DigitalFinance_listing_leakage_DRAFT.pdf"


def run(cmd):
    r = subprocess.run(cmd, cwd=PAPER, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


rc, out = run([sys.executable, os.path.join(HERE, "make_numbers.py")])
print(out.strip().splitlines()[-1])
if rc:
    sys.exit(out)
for step in (["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"], ["bibtex", "main"],
             ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
             ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]):
    rc, out = run(step)
    if rc and step[0] == "pdflatex":
        sys.exit("\n".join(out.splitlines()[-40:]))
    if step[0] == "bibtex":
        warn = [l for l in out.splitlines() if "Warning" in l or "error" in l.lower()]
        print("bibtex:", "; ".join(warn) if warn else "clean")
        # cosmetic: sn-apacite.bst leaves empty \newblock paragraphs after the DOI, which print as blank lines
        bbl_path = os.path.join(PAPER, "main.bbl")
        bbl = open(bbl_path, encoding="utf-8").read()
        bbl = re.sub(r"(\\newblock\n\n)+(?=\\PrintBackRefs)", "", bbl)
        open(bbl_path, "w", encoding="utf-8", newline="\n").write(bbl)

for _ in range(3):  # extra passes while LaTeX asks for them
    log = open(os.path.join(PAPER, "main.log"), encoding="latin-1").read()
    if "Rerun to get" not in log:
        break
    rc, out = run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"])
    if rc:
        sys.exit("\n".join(out.splitlines()[-40:]))
log = open(os.path.join(PAPER, "main.log"), encoding="latin-1").read()
errors = re.findall(r"^! .*", log, re.M)
undef = re.findall(r"(?:Reference|Citation) `[^']+' (?:on page \d+ )?undefined", log)
rerun = "Rerun to get" in log
over = re.findall(r"Overfull \\hbox \((\d+\.\d+)pt too wide\)[^\n]*\n?[^\n]*", log)
underv = len(re.findall(r"Underfull \\vbox", log))
pages = re.search(r"Output written on main\.pdf \((\d+) pages", log)
print(f"pages {pages.group(1) if pages else '?'}; errors {len(errors)}; undefined refs/cites {len(undef)}; rerun needed {rerun}")
print("overfull boxes (pt):", [o for o in over] or "none")
if errors or undef:
    print(errors[:5], undef[:5])

# ---------------------------------------------------------------- word counts (texcount-free approximation)
src = open(os.path.join(PAPER, "main.tex"), encoding="utf-8").read()
vals = dict(re.findall(r"\\csname V@([^\\]+)\\endcsname\{(.*)\}$", open(os.path.join(PAPER, "generated", "values.tex"), encoding="utf-8").read(), re.M))


def words(tex):
    tex = re.sub(r"\\V\{([^}]+)\}", lambda m: re.sub(r"\\ensuremath\{(.*)\}", r"\1", vals.get(m.group(1), "X")), tex)
    tex = re.sub(r"(?<!\\)%.*", "", tex)  # comments only, not \%
    tex = tex.replace("\\$", " USD ")  # escaped dollar signs are text, not math delimiters
    tex = re.sub(r"\\begin\{(table|figure)\}.*?\\end\{\1\}", " ", tex, flags=re.S)
    tex = re.sub(r"\$[^$]*\$", " x ", tex)
    tex = re.sub(r"\\(cite[pt]?|ref|label|input|includegraphics|bibliography)\{[^}]*\}", " x ", tex)
    tex = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", tex)
    tex = re.sub(r"[{}~]", " ", tex)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.,%+\-]*", tex))


abstract = re.search(r"\\abstract\{(.*?)\}\n\n\\keywords", src, re.S).group(1)
body = src.split("\\maketitle", 1)[1].split("\\backmatter", 1)[0]
appx = src.split("\\begin{appendices}", 1)[1].split("\\end{appendices}", 1)[0]
decl = src.split("\\backmatter", 1)[1].split("\\begin{appendices}", 1)[0]
print(f"words: abstract {words(abstract)}; main text {words(body)}; declarations {words(decl)}; appendices {words(appx)}")

# ---------------------------------------------------------------- flattened single-file source (template asks for one .tex)
flat = re.sub(r"\\input\{(generated/[^}]+)\}", lambda m: open(os.path.join(PAPER, m.group(1)), encoding="utf-8").read().rstrip("\n")
              if m.group(1).endswith(".tex") else m.group(0), src)
flat = flat.replace("\\bibliography{refs}", open(os.path.join(PAPER, "main.bbl"), encoding="utf-8").read())
os.makedirs(os.path.join(PAPER, "submission"), exist_ok=True)
with open(os.path.join(PAPER, "submission", "main_flat.tex"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write(flat)
for f in ("sn-jnl.cls", "sn-apacite.bst", "refs.bib", "apacite.sty", "english.apc"):
    shutil.copy2(os.path.join(PAPER, f), os.path.join(PAPER, "submission", f))
os.makedirs(os.path.join(PAPER, "submission", "generated"), exist_ok=True)
for f in ("fig_placebo.pdf", "fig_types.pdf"):
    shutil.copy2(os.path.join(PAPER, "generated", f), os.path.join(PAPER, "submission", "generated", f))
shutil.copy2(os.path.join(PAPER, "main.pdf"), OUTPDF + ".part")
os.replace(OUTPDF + ".part", OUTPDF)
print("copied", OUTPDF)
