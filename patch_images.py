# Better app thumbnails: detailed first-frame prompt + higher quality. Run inside ~/prompt-book-auto
import zipfile, shutil, sys
ZIP = "gen.zip"
z = zipfile.ZipFile(ZIP); files = {n: z.read(n) for n in z.namelist()}; z.close()
src = files["lib/generator.js"].decode()
if "STILL_FRAME" in src: print("Already added. Nothing to do."); sys.exit(0)
R = [
 ('"image_prompt": "a 25-word description of the FIRST FRAME as a still poster image, vertical, no text"',
  '"image_prompt": "STILL_FRAME: one single frame of the scene as a photo description in 45-60 words in English: main subject with full look (for a recurring character repeat his complete face, hair and outfit details), setting, action pose, lighting, camera angle, colours, realistic photographic style, vertical, no text or logos in the picture"', True),
 ('String(prompt).slice(0, 600), steps: 6', 'String(prompt).slice(0, 1200), steps: 8', False),
 ('resize({ width: 720', 'resize({ width: 960', False),
 ('jpeg({ quality: 78', 'jpeg({ quality: 84', False),
 ('makeImage(title, String(it.image_prompt || "").trim() || prompt)',
  'makeImage(title, String(it.image_prompt || "").trim() ? String(it.image_prompt).trim() + ", photorealistic, cinematic lighting, ultra detailed, sharp focus, natural skin texture, 4k" : prompt)', True),
]
done = []
for old, new, must in R:
    if src.count(old) == 1: src = src.replace(old, new); done.append(old[:28])
    elif must: sys.exit("ERROR: not found: " + old[:50] + " - file not changed")
    else: print("skipped:", old[:30])
files["lib/generator.js"] = src.encode()
shutil.copy(ZIP, ZIP + ".bak4")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as o:
    for n, b in files.items(): o.writestr(n, b)
print("OK:", len(done), "changes applied")
