# Adds the "Eccentric Luxury Skits" category to gen.zip (in place). Run inside ~/prompt-book-auto
import zipfile, shutil, sys, re, io

ZIP = "gen.zip"
CAT = "Eccentric Luxury Skits"
NOTES = r'''
// ---- Category-specific instructions (added by add_category.py) ----
const CATEGORY_NOTES = {
  "Eccentric Luxury Skits":
    "ECCENTRIC LUXURY SKITS: viral AI skit video in the style of an absurd rich-lifestyle comedy. " +
    "Invent ONE ORIGINAL recurring character with a fixed look that you describe fully in every prompt " +
    "(tall, very thin, exaggerated cartoonish proportions, big expressive eyebrows, funny hair tufts, one bold single-colour tailored outfit with matching shoes, a gold watch). " +
    "Never copy a real person, celebrity or existing character, and never show real brand names, logos or readable real names. " +
    "Scene = an over-the-top luxury moment: gold bars lowered into a glass tank, a supercar or helicopter arrival at a grand hotel, red carpet with cheering crowd, yacht deck, private jet stairs, vault, champagne tower, luxury shopping spree, a surprise reveal. " +
    "Style: hyper-realistic vertical phone footage, 9:16, handheld camera with slow push-in / orbit / low-angle hero shot, 8 seconds, shallow depth of field, golden-hour or night city lights, crowd and bystander reactions, satisfying sounds (metal clinks, water splash, camera flashes, engine rumble, applause). " +
    "Include a short beat-by-beat timeline (0-2s, 2-5s, 5-8s) and a funny or surprising final shot.",
};
const categoryNotes = (cats) => {
  const seen = new Set();
  const out = [];
  for (const c of cats) { const n = CATEGORY_NOTES[c]; if (n && !seen.has(c)) { seen.add(c); out.push(`[${c}] ${n}`); } }
  return out.length ? ` Special instructions: ${out.join(" ")}` : "";
};
'''

zin = zipfile.ZipFile(ZIP)
files = {n: zin.read(n) for n in zin.namelist()}
zin.close()
src = files["lib/generator.js"].decode()
if CAT in src:
    print("Already added. Nothing to do."); sys.exit(0)

# 1) add to MAJOR_CATEGORIES
m = re.search(r"const MAJOR_CATEGORIES = \[", src)
if not m: sys.exit("ERROR: MAJOR_CATEGORIES not found")
src = src[:m.end()] + f'\n  "{CAT}",' + src[m.end():]

# 2) add notes block before generate()
m = re.search(r"\n(async )?function generate\(", src)
if not m: sys.exit("ERROR: generate() not found")
src = src[:m.start()] + "\n" + NOTES + src[m.start():]

# 3) append notes to the category list used in the instruction
pat = re.compile(r"(const list3 = categories\.map\([^\n]*?\.join\(\"; \"\))(;)")
if not pat.search(src): sys.exit("ERROR: list3 line not found")
src = pat.sub(r"\1 + categoryNotes(categories)\2", src, count=1)

files["lib/generator.js"] = src.encode()
shutil.copy(ZIP, ZIP + ".bak")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for n, b in files.items(): z.writestr(n, b)
print("OK: category added ->", CAT)
