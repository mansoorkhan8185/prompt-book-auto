# Makes the generator read per-category instructions + character picture from the admin page. Run inside ~/prompt-book-auto
import zipfile, shutil, sys, re
ZIP = "gen.zip"
z = zipfile.ZipFile(ZIP); files = {n: z.read(n) for n in z.namelist()}; z.close()
src = files["lib/generator.js"].decode()
if "loadCategoryRules" in src: print("Already added. Nothing to do."); sys.exit(0)

BLOCK = r'''
// ---- Per-category rules from the admin page (settings/categoryRules) + character picture ----
let RULES = {};
let REFS = [];
const ruleKey = (c) => String(c || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
async function loadCategoryRules(fb, cats) {
  RULES = {}; REFS = [];
  try {
    const all = (await fb.database().ref("settings/categoryRules").once("value")).val() || {};
    for (const c of new Set(cats)) {
      const r = all[ruleKey(c)];
      if (!r) continue;
      const rule = { instructions: String(r.instructions || ""), character: String(r.character || ""), refNo: 0 };
      const img = String(r.image || "");
      if (img && REFS.length < 3) {
        try {
          let mime = "image/jpeg", b64 = "";
          const m = img.match(/^data:(image\/[a-z+.-]+);base64,(.+)$/i);
          if (m) { mime = m[1]; b64 = m[2]; }
          else if (/^https?:/i.test(img)) {
            const res = await fetch(img);
            if (res.ok) { mime = (res.headers.get("content-type") || "image/jpeg").split(";")[0]; b64 = Buffer.from(await res.arrayBuffer()).toString("base64"); }
          }
          if (b64 && b64.length < 5_000_000) { REFS.push({ inlineData: { mimeType: mime, data: b64 } }); rule.refNo = REFS.length; }
        } catch (e) { console.warn("Reference image skipped for", c, "-", e.message); }
      }
      RULES[c] = rule;
    }
    console.log("Category rules loaded:", Object.keys(RULES).join(", ") || "none", "| reference images:", REFS.length);
  } catch (e) { console.warn("Category rules not loaded:", e.message); }
}
function rulesText(cats) {
  const out = [];
  for (const c of new Set(cats)) {
    const r = RULES[c]; if (!r) continue;
    let t = `RULES FOR CATEGORY "${c}" (follow strictly): ${r.instructions}`;
    if (r.character) t += ` MAIN CHARACTER (the SAME person in every prompt of this category, describe word for word): ${r.character}`;
    if (r.refNo) t += ` A reference image of the main character is attached as image ${r.refNo}: describe exactly that person (face, hair, ears, clothes, accessories) in detail and identically in every prompt of this category, and never change the outfit.`;
    out.push(t);
  }
  return out.length ? " " + out.join(" ") : "";
}
'''
m = re.search(r"\n(async )?function generate\(", src)
if not m: sys.exit("ERROR: generate() not found")
src = src[:m.start()] + "\n" + BLOCK + src[m.start():]

pat = re.compile(r"(const list3 = categories\.map\([^\n]*?\.join\(\"; \"\)(?: \+ categoryNotes\(categories\))?)(;)")
if not pat.search(src): sys.exit("ERROR: list3 line not found")
src = pat.sub(r"\1 + rulesText(categories)\2", src, count=1)

a = "parts: [{ text: instruction }]"
if src.count(a) != 1: sys.exit("ERROR: askGemini parts line not found")
src = src.replace(a, "parts: [{ text: instruction }, ...REFS]")

b = "const items = await generate(plan, avoid);"
if src.count(b) != 1: sys.exit("ERROR: generate call not found")
src = src.replace(b, "await loadCategoryRules(fb, plan);\n  const items = await generate(plan, avoid);\n  REFS = [];")

files["lib/generator.js"] = src.encode()
shutil.copy(ZIP, ZIP + ".bak3")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as o:
    for n, bb in files.items(): o.writestr(n, bb)
print("OK: category rules + character picture enabled")
