"""PakkaBid Khoj: a seller describes what they make in their own language and sees the GeM tenders
that ask for it, each with PakkaBid's eligibility verdict.

Model calls at run time: param.embed(kind="query") once per new search text, on the seller's own words;
a search seen before reuses its stored vector. "More like this" and the eligibility verdict call no model.

    .venv/bin/python server.py [port]
"""
import gzip
import hashlib
import json
import os
import re
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

import param
from parts import KEEP, blend, parts
from parse_all import lines
from tender_agent.rules import evaluate

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
PDFS = ROOT / "data/gem/gem_live"
INDEX = Path(os.environ.get("KHOJ_INDEX") or (ROOT / "data/index" if (ROOT / "data/index").exists() else ROOT / "index"))

TENDERS = json.loads((INDEX / "tenders.json").read_text())
ITEMS = json.loads((INDEX / "items.json").read_text())
PARTS = [INDEX / "vectors.npy"] if (INDEX / "vectors.npy").exists() else sorted(INDEX.glob("vectors.*.npy"), key=lambda p: int(p.suffixes[0][1:]))
VECS = np.concatenate([np.load(p) for p in PARTS]).astype(np.float32)
BY_VEC = {}
for n, t in enumerate(TENDERS):
    for v in t["vecs"]:
        BY_VEC.setdefault(v, []).append(n)
PARSED = {}
PACKED = INDEX / "parsed.jsonl.gz"
for line in (gzip.open(PACKED, "rt") if PACKED.exists() else lines()):
    r = json.loads(line)
    if "parsed" in r:
        PARSED[r["file"]] = r["parsed"]

DEFAULT_PROFILE = {"is_mse": True, "is_startup": False, "is_oem": True, "avg_turnover_lakh": 40,
                   "experience_years": 2, "max_similar_qty_one_year": 200, "local_content_pct": 60,
                   "has_bis": False, "documents": ["Bidder Turnover", "Experience Criteria", "Past Performance"]}


def is_open(t, now):
    try:
        return datetime.fromisoformat(t["end_date"]) >= now
    except (TypeError, ValueError):
        return False


STRONG, LIKELY = 0.78, 0.72  # from the evaluation: right answers sit above 0.75, off-topic searches top out near 0.73


def band(score):
    return "strong" if score >= STRONG else "likely" if score >= LIKELY else "weak"


def card(n, score, item, profile, now):
    t = TENDERS[n]
    parsed = PARSED.get(t["file"])
    v = evaluate(parsed, profile, now) if parsed else {"verdict": "needs_review", "checks": []}
    if parsed and parsed.get("unread_pages"):
        n_unread = len(parsed["unread_pages"])
        v = {"verdict": "needs_review" if v["verdict"] in CAN_BID else v["verdict"],
             "checks": v["checks"] + [{"name": "Scanned pages", "status": "review", "reason":
                       f"Pages not read: {n_unread}. They are pictures in the PDF; check them before bidding."}]}
    return {**{k: t[k] for k in ("bid_no", "item", "ministry", "department", "organisation", "quantity",
                                 "end_date", "estimated_value")},
            "matched": ITEMS[item], "n_items": len(t["items"]),
            "score": round(float(score), 3), "band": band(score), "open": is_open(t, now), "id": n,
            "states": t.get("states", []),
            "pdf": f"/pdf/{t['file']}" if (PDFS / t["file"]).is_file() else None,
            "verdict": v["verdict"],
            "checks": [{"name": c["name"], "status": c["status"], "reason": c.get("reason", "")} for c in v["checks"]]}


CAN_BID = {"eligible", "eligible_with_exemption"}


def ranked(sims, body, k, skip=None):
    """Bids in order of their best-matching item, after the page's filters."""
    now = datetime.now()
    profile = {**DEFAULT_PROFILE, **(body.get("profile") or {})}
    only_open, state, can_bid = body.get("only_open", False), body.get("state", ""), body.get("can_bid", False)
    out, done = [], set(skip or ())
    for i in np.argsort(-sims)[:5000]:
        for n in BY_VEC.get(int(i), []):
            if n in done:
                continue
            done.add(n)
            t = TENDERS[n]
            if only_open and not is_open(t, now):
                continue
            if state and state not in t.get("states", ()):
                continue
            c = card(n, sims[i], int(i), profile, now)
            if can_bid and c["verdict"] not in CAN_BID:
                continue
            out.append(c)
            if len(out) >= k:
                return out
    return out


CACHE = ROOT / "data/query_cache.npz"
LOCK = threading.Lock()
QCACHE = {}
for p in (INDEX / "query_cache.npz", ROOT / "eval/query_vectors.npz", CACHE):
    if p.exists():
        QCACHE.update(np.load(p, allow_pickle=True)["v"].item())


class Closed(RuntimeError):
    """Param could not be reached; carries the stored searches closest in spelling."""
    def __init__(self, near):
        super().__init__("Param could not be reached (the hackathon API closes on 17 Dec at 6 pm), so only "
                         "searches stored before then can run. These stored searches are closest in spelling:")
        self.near = near


def grams(s):
    s = f" {s.lower()} "
    return {s[i:i + 3] for i in range(len(s) - 2)}


def nearest_stored(q, n=6):
    """Stored searches that share the most letter triples with q: plain string overlap, no model."""
    g = grams(q)
    score = {k: len(g & grams(k)) / len(g | grams(k)) for k in QCACHE}
    return [k for k in sorted(score, key=score.get, reverse=True)[:n] if score[k] > 0]


DOWN = {"until": 0.0}  # after a failed call, skip Param for a while so the fallback answers at once

MAX_Q, MAX_PARTS, MAX_K = 300, 4, 50
PER_IP, ALL = (20, 600), (300, 3600)  # new Param calls: 20 per visitor in 10 min, 300 for everyone in an hour
SEEN = {}  # visitor (or "*") -> times of their recent new Param calls
CLIENT = threading.local()


class Busy(RuntimeError):
    """Too many new searches; stored ones still answer."""


def spend():
    """Count one new Param call against this visitor and the whole site, or refuse it."""
    now = time.time()
    with LOCK:
        for who, (n, win) in ((getattr(CLIENT, "ip", "?"), PER_IP), ("*", ALL)):
            SEEN[who] = [t for t in SEEN.get(who, ()) if now - t < win]
            if len(SEEN[who]) >= n:
                raise Busy("Too many new searches in a short time. Please wait a few minutes; searches made "
                           "before still answer at once.")
        for who in (getattr(CLIENT, "ip", "?"), "*"):
            SEEN[who].append(now)


def query_vector(q):
    """Param's vector for the seller's words; a search seen before reuses its stored vector.
    A seller is waiting, so one quick retry and a 15 s timeout, not the build's patient retries."""
    if q in QCACHE:
        return QCACHE[q]
    if time.time() < DOWN["until"]:
        raise Closed(nearest_stored(q))
    spend()
    try:
        v = param.embed([q], kind="query", retries=2, timeout=15)[0]
    except Exception as e:
        DOWN["until"] = time.time() + 300
        raise Closed(nearest_stored(q)) from e
    with LOCK:
        QCACHE[q] = v
        np.savez(CACHE, v=np.array(QCACHE, dtype=object))
    return v


def search(body):
    q = (body.get("q") or "").strip()
    if not q:
        return {"results": []}
    if len(q) > MAX_Q:
        raise Busy(f"Please describe what you make in at most {MAX_Q} letters.")
    qv = query_vector(q)
    sims = VECS @ qv
    k = min(int(body.get("k", 20)), MAX_K)
    res = ranked(sims, body, k)
    head, seen = res[:KEEP], {c["id"] for c in res[:KEEP]}
    for p in parts(q)[:MAX_PARTS]:  # a sentence that lists several products: each one's best tender comes next
        try:
            pv = query_vector(p)
        except (Closed, Busy):
            continue
        best = ranked(VECS @ blend(qv, pv), body, 1)
        if best and best[0]["id"] not in seen:
            head.append({**best[0], "part": p})
            seen.add(best[0]["id"])
    res = (head + [c for c in res[KEEP:] if c["id"] not in seen])[:k]
    return {"q": q, "best": band(float(sims.max())), "results": res}


def similar(body):
    """Tenders that ask for the same things as this one: its item vectors, no new model call."""
    n = int(body["id"])
    sims = (VECS @ VECS[TENDERS[n]["vecs"]].T).max(axis=1)
    return {"results": ranked(sims, body, min(int(body.get("k", 10)), MAX_K), {n})}


def meta(body):
    """What the page shows about the index and the model calls made so far."""
    now = datetime.now()
    log = param.LOG
    calls = {}
    if log.exists():
        for line in log.read_text().splitlines():
            kind = line.split("\t")[1]
            calls[kind] = calls.get(kind, 0) + 1
    states = {}
    for t in TENDERS:
        for st in t.get("states", ()):
            states[st] = states.get(st, 0) + 1
    return {"tenders": len(TENDERS), "open": sum(is_open(t, now) for t in TENDERS), "items": len(ITEMS),
            "states": sorted(states), "model": param.MODEL, "calls": calls,
            "searches_cached": len(QCACHE)}


ROUTES = {"/api/search": search, "/api/similar": similar, "/api/meta": meta}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/pdf/"):
            f = (PDFS / self.path[5:].split("?")[0]).resolve()
            if f.parent != PDFS.resolve() or not f.is_file():
                return self._send(404, {"error": "not found"})
            return self._send(200, f.read_bytes(), "application/pdf")
        path = self.path.split("?")[0]
        name = "index.html" if path in ("/", "") else path.lstrip("/")
        f = (STATIC / name).resolve()
        if STATIC.resolve() not in f.parents or not f.is_file():
            return self._send(404, {"error": "not found"})
        kinds = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
                 ".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2"}
        body = f.read_bytes()
        if f.suffix == ".html":  # a changed script or style gets a new address, so no cache serves the old one
            body = re.sub(rb'(src|href)="/([\w/.-]+\.(?:js|css))"', lambda m: m.group(0)[:-1] + b"?v=" + hashlib.sha256(
                (STATIC / m.group(2).decode()).read_bytes()).hexdigest()[:10].encode() + b'"', body)
        self._send(200, body, kinds.get(f.suffix, "application/octet-stream"))

    def do_POST(self):
        fn = ROUTES.get(self.path)
        if not fn:
            return self._send(404, {"error": "not found"})
        CLIENT.ip = self.headers.get("CF-Connecting-IP") or self.client_address[0]
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            self._send(200, fn(body))
        except Closed as e:
            self._send(503, {"error": str(e), "near": e.near})
        except Busy as e:
            self._send(429, {"error": str(e)})
        except Exception as e:
            self._send(500, {"error": str(e) if isinstance(e, RuntimeError) else f"{type(e).__name__}: {e}"})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
    print(f"http://127.0.0.1:{port}  ({len(TENDERS)} tenders, {len(VECS)} item vectors)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
