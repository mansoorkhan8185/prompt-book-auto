# Lets the workflow wake up more often (GitHub skips scheduled runs) but only generate once per ~2 hours. Run inside ~/prompt-book-auto
import zipfile, shutil, sys
ZIP = "gen.zip"
z = zipfile.ZipFile(ZIP); files = {n: z.read(n) for n in z.namelist()}; z.close()
src = files["lib/generator.js"].decode()
if "THROTTLE_MIN" in src: print("Already added. Nothing to do."); sys.exit(0)
anchor = "const perRun ="
if src.count(anchor) != 1: sys.exit("ERROR: anchor not found - file not changed")
block = '''// Scheduled runs wake up every 30 minutes; only generate if the last prompt is older than THROTTLE_MIN.
  const THROTTLE_MIN = 100;
  if (process.env.GITHUB_EVENT_NAME === "schedule") {
    const lastSnap = await ref.orderByKey().limitToLast(1).once("value");
    let lastAt = 0;
    lastSnap.forEach((c) => { const v = c.val(); lastAt = Number(v && v.createdAt) || 0; });
    const ageMin = (Date.now() - lastAt) / 60000;
    if (lastAt && ageMin < THROTTLE_MIN) {
      console.log(`Last prompt is ${Math.round(ageMin)} min old (< ${THROTTLE_MIN}). Skipping this run.`);
      return { categories: [], newMajor: null, saved: 0, skipped: true };
    }
  }
  '''
src = src.replace(anchor, block + anchor)
files["lib/generator.js"] = src.encode()
shutil.copy(ZIP, ZIP + ".bak5")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as o:
    for n, b in files.items(): o.writestr(n, b)
print("OK: throttle added")
