"""The only model call in the product: Param 2 Embedding, through BharatGen's hackathon API.

embed(texts, kind) returns one unit-length vector per text. Every call is appended to
data/model_calls.log (time, kind, count) so the README's list of model calls can be checked.
"""
import json
import os
import ssl
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import certifi
import numpy as np

ROOT = Path(__file__).parent
LOG = ROOT / "data/model_calls.log"


def _env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() and v.strip():
                os.environ.setdefault(k.strip(), v.strip())


_env()
BASE = os.environ.get("PARAM_BASE", "https://api-3cf4b59f.bharatgen.com/v1")
MODEL = os.environ.get("PARAM_MODEL", "param2-embedding")
KEY = os.environ.get("PARAM_API_KEY", "")
TLS = ssl.create_default_context(cafile=certifi.where())


def _post(path, body, timeout=120):
    req = urllib.request.Request(
        f"{BASE}{path}", data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                 "User-Agent": "pakkabid-khoj/1.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=TLS) as r:
        return json.loads(r.read())


def _one(chunk, kind, retries, timeout=120):
    for attempt in range(retries):
        try:
            data = _post("/embeddings", {"model": MODEL, "input": chunk}, timeout)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == retries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries - 1:
                raise
        time.sleep(2 ** attempt)
    with LOG.open("a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')}\t{kind}\t{len(chunk)}\n")
    return [r["embedding"] for r in sorted(data["data"], key=lambda d: d["index"])]


def embed(texts, kind="query", batch=16, workers=3, retries=5, timeout=120):
    if not texts:
        return np.zeros((0, 0), dtype=np.float32)
    chunks = [texts[i:i + batch] for i in range(0, len(texts), batch)]
    with ThreadPoolExecutor(min(workers, len(chunks))) as pool:
        out = [v for part in pool.map(lambda c: _one(c, kind, retries, timeout), chunks) for v in part]
    v = np.asarray(out, dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)
