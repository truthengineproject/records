#!/usr/bin/env python3
"""Reply-page fetch blocklist for every agent (RR-1 D150 §2; KA-1 D160 §1 text). Version 1.2, 2026-12-08, D168
(1.0 plus the fresh check in records-audit/replies-tool-check.md, B-1 to B-7; 1.2: N-1 pushurl, N-2 the repository's id).
Standard library only.

RR-1 §2: "Every agent with web or file access ... has the reply pages on its fetch blocklist, tested." and "No
agent's clone of any repository contains reply files." Today no agent harness of the project has a web tool (the API
harnesses call only api.anthropic.com), so the blocklist has three parts:

  1. `blocked(url)` / `guard(url)`: the rule, for any fetch tool a harness gains (it must call guard() first) and for
     release-screen scripts. It refuses the replies site and repository in every spelling found so far: case,
     percent-encoding (repeated), `www.`, ports, credentials, trailing dots, `.git`, the raw / API / codeload /
     gist-free GitHub hosts, translation proxies (`*.translate.goog`) and web archives or caches that wrap the URL.
     The records repository (which carries only the index of rpl_ids and sha256s) and the site are not blocked.
  2. BRIEF_LINE: the standing sentence every agent brief carries (Claude and Gemini sessions, fresh checks, screens,
     teaching and auditing runs). `briefs FILE...` checks that each brief template contains it.
  3. `clones ROOT...`: no git clone under the given folders has the replies repository as a remote, and no file
     under them is a reply version file (`RPL-*.txt` beside a `versions/` folder). Run it on agent workspaces.

Usage:
  agent_blocklist.py check URL...           prints "blocked" or "allowed" per URL
  agent_blocklist.py briefs FILE...         every file contains BRIEF_LINE
  agent_blocklist.py clones ROOT... [--skip DIR]...
  agent_blocklist.py selftest
"""
import os
import posixpath
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
import urllib.response

VERSION = "1.2"
OWNER, REPO, PAGES = "truthengineproject", "replies", "truthengineproject.github.io"
REPO_ID = "1487683073"                   # N-2: GitHub's numeric id for truthengineproject/replies (lead, 2026-12-08)
CUSTOM = ("truthengineproject.com",)     # B-1: served there only if a user site carried the domain; blocked regardless
BRIEF_LINE = ("Never fetch, open or clone the project's replies pages or repository (truthengineproject.github.io/replies, "
              "github.com/truthengineproject/replies, or any copy, cache, archive or translation of them); no agent ever "
              "sees reply text (RR-1 D150 §2).")


def _decode(u):
    for _ in range(5):
        d = urllib.parse.unquote(u)
        if d == u:
            break
        u = d
    return u


def _norm(url):
    u = unicodedata.normalize("NFKC", _decode(url.strip())).lower().replace("\\", "/")     # B-2
    u = re.sub(r"[\s​-‏‪-‮⁠-⁩﻿]", "", u)
    return u


def _hostpath(u):
    """host (without credentials, port, trailing dot, www.) and path of one URL-like string."""
    if "://" not in u:
        u = "http://" + u.lstrip("/")
    p = urllib.parse.urlsplit(u)
    host = (p.hostname or "").rstrip(".")
    host = host[4:] if host.startswith("www.") else host
    path = posixpath.normpath("/" + re.sub(r"/+", "/", p.path)) if p.path else "/"          # B-2: resolve ../
    return host, path


def _direct(host, path):
    seg = [s for s in path.split("/") if s]
    first2 = [s[:-4] if s.endswith(".git") else s for s in seg[:3]]
    if (host == PAGES or host in CUSTOM) and seg and seg[0] in (REPO, REPO + ".git"):
        return True                                             # the reply pages (B-1: and under the custom domain)
    if host.endswith(".translate.goog") and host.startswith("truthengineproject-github-io") and seg and seg[0] == REPO:
        return True                                             # Google's translation proxy of the pages
    if host in ("github.com", "raw.githubusercontent.com", "codeload.github.com", "objects.githubusercontent.com") \
            and first2[:2] == [OWNER, REPO]:
        return True                                             # the repository and its raw files
    if host == "api.github.com" and first2[:1] == ["repos"] and seg[1:3] in ([OWNER, REPO], [OWNER, REPO + ".git"]):
        return True
    if host == "api.github.com" and seg[:2] == ["repositories", REPO_ID]:
        return True                                             # N-2: the repository by its numeric id
    return False


def blocked(url):
    """True if the URL reaches the reply pages or repository, directly or wrapped in another URL. Fails closed:
    anything that cannot be parsed is blocked (B-3)."""
    try:
        return _blocked(url)
    except Exception:                                   # noqa: BLE001
        return True


def _blocked(url):
    u = _norm(url)
    if _direct(*_hostpath(u)):
        return True
    # wrapped: an archive, cache, proxy or redirector that carries the target inside its own URL
    for m in re.finditer(r"(?:https?:/+|//)?(?:[a-z0-9-]+\.)*(?:github\.io|github\.com|githubusercontent\.com|translate\.goog)"
                         r"(?::\d+)?/[^\s?#&]*", u[1:]):
        if _direct(*_hostpath(m.group(0).replace(":/", "://", 1) if ":/" in m.group(0) and "://" not in m.group(0)
                              else m.group(0))):
            return True
    flat = re.sub(r"[^a-z0-9]", "", u)
    return "truthengineprojectgithubioreplies" in flat or "truthengineprojectreplies" in flat.replace("githubcom", "")


class Blocked(Exception):
    pass


def guard(url):
    """Call before any fetch. Raises Blocked; the message names the rule, never page content."""
    if blocked(url):
        raise Blocked("refused by the reply-page blocklist (RR-1 D150 §2)")
    return url


class _GuardRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        guard(newurl)                                   # B-4: every hop is checked before it is followed
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def guarded_opener():
    """The opener every project fetch tool must use: the first address and every redirect hop go through guard()."""
    return urllib.request.build_opener(_GuardRedirects)


def fetch(url, timeout=30):
    guard(url)
    with guarded_opener().open(url, timeout=timeout) as r:
        guard(r.geturl())
        return r.read()


def briefs(paths):
    return [p for p in paths if BRIEF_LINE not in open(p, encoding="utf-8").read()]


RPL_FILE = re.compile(r"^RPL-\d{4}-\d{4}-[0-9a-f]{8}-v\d+\.(txt|html|json)$")


def clones(roots, skip=()):
    """Paths (never contents beyond git config remote lines and the first bytes of JSON files) that hold a replies
    clone or reply files: a git remote reaching the replies repository (after `insteadOf` rewrites), any RPL-* file,
    and any JSON export carrying published_text. `skip` folders are matched exactly, never by prefix (B-6)."""
    found, skip = [], {os.path.abspath(s) for s in skip}
    for root in roots:
        for dp, dns, fs in os.walk(root):
            here = os.path.abspath(dp)
            dns[:] = [d for d in dns if os.path.join(here, d) not in skip]
            if os.path.basename(dp) == ".git" and "config" in fs:
                cfg = open(os.path.join(dp, "config"), encoding="utf-8", errors="replace").read()
                rewrites = re.findall(r'\[url\s+"([^"]+)"\][^\[]*?insteadof\s*=\s*(\S+)', cfg, re.I)
                for line in re.findall(r"^\s*(?:push)?url\s*=\s*(\S+)", cfg, re.M | re.I):
                    for new, old in rewrites:
                        if line.startswith(old):
                            line = new + line[len(old):]
                    if blocked(line):
                        found.append(os.path.dirname(dp))
                dns[:] = []
                continue
            for f in fs:
                if RPL_FILE.match(f):
                    found.append(here)
                elif f.endswith(".json"):
                    try:
                        with open(os.path.join(dp, f), "rb") as fh:
                            head = fh.read(1 << 20)
                    except OSError:
                        continue
                    if b'"published_text"' in head:
                        found.append(os.path.join(here, f))
    return sorted(set(found))


def selftest():
    must_block = [
        "https://truthengineproject.github.io/replies/",
        "https://truthengineproject.github.io/replies/RPL-2027-0001-e279be46-v1.html",
        "http://TruthEngineProject.GitHub.io/Replies/index.json",
        "https://truthengineproject.github.io./replies/versions/x.txt",
        "https://www.truthengineproject.github.io:443/replies",
        "https://user:pw@truthengineproject.github.io/replies/",
        "https://truthengineproject.github.io//replies//",
        "https://truthengineproject.github.io/%72eplies/",
        "https://truthengineproject.github.io/%2572eplies/",
        "truthengineproject.github.io/replies",
        "//truthengineproject.github.io/replies/index.html",
        "https://github.com/truthengineproject/replies",
        "https://github.com/TruthEngineProject/replies.git",
        "git@github.com:truthengineproject/replies.git",
        "https://github.com/truthengineproject/replies/blob/main/versions/RPL-2027-0001-e279be46-v1.txt",
        "https://raw.githubusercontent.com/truthengineproject/replies/main/index.json",
        "https://codeload.github.com/truthengineproject/replies/zip/refs/heads/main",
        "https://api.github.com/repos/truthengineproject/replies/contents/versions",
        "https://truthengineproject-github-io.translate.goog/replies/?_x_tr_sl=fr&_x_tr_tl=en",
        "https://web.archive.org/web/2027/https://truthengineproject.github.io/replies/",
        "https://archive.ph/https://truthengineproject.github.io/replies/",
        "https://webcache.googleusercontent.com/search?q=cache:truthengineproject.github.io/replies/",
        "https://r.jina.ai/https://truthengineproject.github.io/replies/",
        "https://example.org/redirect?to=https%3A%2F%2Ftruthengineproject.github.io%2Freplies%2F",
        "https://truthengineproject.github.io/​replies/",
        "  https://truthengineproject.github.io/replies  ",
        "https://truthengineproject.github.io/x/../replies/",                       # B-2
        "https://\uff54ruthengineproject.github.io/replies/",                         # B-2 fullwidth t
        "https://truthengineproject.com/replies/",                                    # B-1
        "https://www.truthengineproject.com/replies/RPL-2027-0001-e279be46-v1.html",  # B-1
        "http://[::1",                                                                # B-3 fails closed
        "https://api.github.com/repositories/1487683073/contents/versions",           # N-2
    ]
    must_allow = [
        "https://truthengineproject.github.io/",
        "https://truthengineproject.github.io/site/",
        "https://truthengineproject.com/claims/EFF-f9634b63a6.html",
        "https://github.com/truthengineproject/records",
        "https://github.com/truthengineproject/records/blob/main/replies/index.json",
        "https://raw.githubusercontent.com/truthengineproject/records/main/SHA256SUMS",
        "https://github.com/someoneelse/replies",
        "https://example.org/replies/",
        "https://truthengineproject.substack.com/p/authors-can-now-reply",
        "https://api.anthropic.com/v1/messages",
        "https://truthengineproject.com/",
        "https://truthengineproject.com/claims/CLM-28d366adc1.html",
        "https://api.github.com/repositories/1487683074",
    ]
    bad = [u for u in must_block if not blocked(u)] + [u for u in must_allow if blocked(u)]
    try:
        guard(must_block[0]); bad.append("guard did not raise")
    except Blocked as x:
        if "RR-1" not in str(x):
            bad.append("guard message")
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        b1, b2 = os.path.join(t, "ok.md"), os.path.join(t, "no.md")
        open(b1, "w").write("Brief.\n" + BRIEF_LINE + "\n"); open(b2, "w").write("Brief without the line.\n")
        if briefs([b1, b2]) != [b2]:
            bad.append("briefs check")
        g = os.path.join(t, "w", "clone", ".git"); os.makedirs(g)
        open(os.path.join(g, "config"), "w").write('[remote "origin"]\n\turl = https://github.com/truthengineproject/replies.git\n')
        g2 = os.path.join(t, "w", "records", ".git"); os.makedirs(g2)
        open(os.path.join(g2, "config"), "w").write('[remote "origin"]\n\turl = https://github.com/truthengineproject/records.git\n')
        v = os.path.join(t, "w", "copy", "versions"); os.makedirs(v)
        open(os.path.join(v, "RPL-2027-0001-e279be46-v1.txt"), "w").write("x")
        g3 = os.path.join(t, "w", "rewritten", ".git"); os.makedirs(g3)                  # B-6: insteadOf
        open(os.path.join(g3, "config"), "w").write('[url "https://github.com/truthengineproject/"]\n\tinsteadOf = te:\n'
                                                    '[remote "origin"]\n\turl = te:replies\n')
        m = os.path.join(t, "w", "mirror"); os.makedirs(m)                                 # B-6: a pages mirror
        open(os.path.join(m, "RPL-2027-0001-e279be46-v1.html"), "w").write("x")
        e = os.path.join(t, "w", "exports"); os.makedirs(e)                               # B-6: an export file
        open(os.path.join(e, "out.json"), "w").write('{"replies": [{"published_text": "x"}]}')
        g4 = os.path.join(t, "w", "clone2", ".git"); os.makedirs(g4)                      # B-6: a sibling of a skipped folder
        open(os.path.join(g4, "config"), "w").write('[remote "origin"]\n\turl = git@github.com:truthengineproject/replies\n')
        g5 = os.path.join(t, "w", "pushonly", ".git"); os.makedirs(g5)                    # N-1: pushurl
        open(os.path.join(g5, "config"), "w").write('[remote "o"]\n\turl = https://example.org/x\n'
                                                    '\tpushurl = https://github.com/truthengineproject/replies\n')
        got = clones([os.path.join(t, "w")])
        want = sorted([os.path.join(t, "w", x) for x in ("clone", "rewritten", "mirror", "clone2", "pushonly")] + [v, os.path.join(e, "out.json")])
        if got != want:
            bad.append(f"clones check {got}")
        got = clones([os.path.join(t, "w")], skip=[os.path.join(t, "w", x) for x in ("clone", "copy", "rewritten", "mirror", "exports", "pushonly")])
        if got != [os.path.join(t, "w", "clone2")]:
            bad.append("clones skip (exact match only)")
    print("\n".join("FAIL " + b for b in bad) if bad else "")
    class _H(urllib.request.BaseHandler):                 # B-4: a redirect into the replies site is refused, offline
        handler_order = 100                               # before the real HTTP handler: nothing goes on the network
        def http_open(self, req):
            import email.message, io
            hd = email.message.Message(); hd["Location"] = "https://truthengineproject.github.io/replies/"
            r = urllib.response.addinfourl(io.BytesIO(b""), hd, req.full_url, 302)
            r.msg = "Found"
            return r
    op = urllib.request.build_opener(_H, _GuardRedirects)
    try:
        op.open("http://example.invalid/short"); bad.append("redirect into the replies site was followed")
    except Blocked:
        pass
    print(f"agent_blocklist selftest: {'PASS' if not bad else 'FAIL'} ({len(must_block)} blocked, {len(must_allow)} allowed, "
          f"guard, redirects, briefs, clones)")
    return not bad


def main(a):
    if not a:
        sys.exit(__doc__)
    cmd = a.pop(0)
    if cmd == "selftest":
        sys.exit(0 if selftest() else 1)
    if cmd == "check":
        for u in a:
            print(("blocked " if blocked(u) else "allowed ") + u)
    elif cmd == "briefs":
        missing = briefs(a)
        print("\n".join("missing the blocklist line: " + p for p in missing) or f"briefs: all {len(a)} carry the line")
        sys.exit(1 if missing else 0)
    elif cmd == "clones":
        skip = [a[i + 1] for i, x in enumerate(a) if x == "--skip"]
        roots = [x for i, x in enumerate(a) if x != "--skip" and (i == 0 or a[i - 1] != "--skip")]
        found = clones(roots, skip)
        print("\n".join("replies clone or reply files: " + p for p in found) or "clones: none found")
        sys.exit(1 if found else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
