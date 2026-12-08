#!/usr/bin/env python3
"""RR-1 §6 identity test, reproducible from the files as laid out (RV-18). Builds the old site (builder 0.2 +
renderer v0.5 on store v0.4) and the new one (builder 0.3 + renderer v0.6 on store v0.5) in a temporary folder, removes
the declared exceptions (footer fingerprint, Receipts hash items, BUILD.json), and compares every file. Also diffs
answer.render() (v0.5 vs v0.6) and the teaching renderer (v0.4 vs v0.4.1) for every claim.
  python3 -I identity_test.py STORE_V04 STORE_V05 [--counter URL]"""
import importlib.util, os, re, shutil, sqlite3, subprocess, sys, tarfile, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
V04, V05 = sys.argv[1], sys.argv[2]
ctr = sys.argv[sys.argv.index("--counter") + 1] if "--counter" in sys.argv else None
tmp = tempfile.mkdtemp(prefix="idt-")
old = os.path.join(tmp, "oldsite")
shutil.copytree(HERE, old, ignore=shutil.ignore_patterns("out", "__pycache__"))
shutil.copyfile(os.path.join(old, "build_site_v02.py"), os.path.join(old, "build_site.py"))
shutil.copyfile(os.path.join(old, "renderer", "answer_v05.py"), os.path.join(old, "renderer", "answer.py"))
c = ["--counter", ctr] if ctr else []
subprocess.run([sys.executable, "-I", os.path.join(old, "build_site.py"), V04, os.path.join(tmp, "old")] + c, check=True, capture_output=True)
r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "build_site.py"), V05, os.path.join(tmp, "new"), "--first-build"] + c, capture_output=True, text=True)
if r.returncode:
    sys.exit("new build failed: " + r.stderr[-400:])

def norm(t):
    t = re.sub(r"<p>Read-only view of store snapshot .*?</p>", "<p>FOOTER</p>", t, flags=re.S)
    t = re.sub(r"<li>(Store snapshot|Renderer \(answer\.py\)|Finding titles \(title_overrides\.json\)) sha256: <code>[0-9a-f]{64}</code></li>", r"<li>\1 HASH</li>", t)
    return re.sub(r"<li>All renderer files \(combined\) sha256: <code>[0-9a-f]{64}</code></li>", "", t)

a, b = os.path.join(tmp, "old"), os.path.join(tmp, "new")
fa = {os.path.relpath(os.path.join(p, f), a) for p, _, fs in os.walk(a) for f in fs}
fb = {os.path.relpath(os.path.join(p, f), b) for p, _, fs in os.walk(b) for f in fs}
diff = [f for f in sorted(fa & fb) if f != "BUILD.json" and norm(open(os.path.join(a, f), errors="replace").read()) != norm(open(os.path.join(b, f), errors="replace").read())]
print(f"site: {len(fa & fb) - 1} files compared, only-old {sorted(fa - fb)}, only-new {sorted(fb - fa)}, differ {len(diff)} {diff[:10]}")

def load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
sys.path.insert(0, os.path.join(HERE, "renderer"))
c4 = sqlite3.connect(f"file:{V04}?mode=ro", uri=True); c5 = sqlite3.connect(f"file:{V05}?mode=ro", uri=True)
ids = [x[0] for x in c4.execute("SELECT id FROM claims ORDER BY id")]
o, n = load("a05", os.path.join(HERE, "renderer", "answer_v05.py")), load("a06", os.path.join(HERE, "renderer", "answer.py"))
d1 = sum(o.render(c4, i) != n.render(c5, i) for i in ids)
T = os.path.join(os.path.dirname(HERE), "profiles")
sys.path.insert(0, os.path.join(T, "teaching_v041"))
o, n = load("t04", os.path.join(T, "answer.py")), load("t041", os.path.join(T, "teaching_v041", "answer.py"))
d2 = sum(o.render(c4, i) != n.render(c5, i) for i in ids)
print(f"answer.render v0.5 vs v0.6: {len(ids)} claims, {d1} differ; teaching v0.4 vs v0.4.1: {d2} differ")
shutil.rmtree(tmp)
ok = not diff and not (fa ^ fb) and d1 == 0 and d2 == 0
print("identity_test:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
