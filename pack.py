"""Pack the built index into index/, which the repo carries, so the app runs without the bid PDFs or the parse step.

    .venv/bin/python pack.py        # writes index/

Vectors are stored as float16 (half the size; cosine scores move by under 0.001), split into parts
under 50 MB so each fits in a git repo. The pack also
carries the stored search vectors, so the examples and every search made before work with no API key.
No model is called here.
"""
import gzip
import json
import shutil
from pathlib import Path

import numpy as np

from parse_all import lines

ROOT = Path(__file__).parent
SRC = ROOT / "data/index"
OUT = ROOT / "index"
PART = 10_000


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    vecs = np.load(SRC / "vectors.npy").astype(np.float16)
    for i in range(0, len(vecs), PART):
        np.save(OUT / f"vectors.{i // PART}.npy", vecs[i:i + PART])
    for name in ("items.json", "tenders.json"):
        shutil.copy(SRC / name, OUT / name)
    files = {t["file"] for t in json.loads((SRC / "tenders.json").read_text())}
    with gzip.open(OUT / "parsed.jsonl.gz", "wt") as f:
        for line in lines():
            r = json.loads(line)
            if r.get("file") in files and "parsed" in r:
                f.write(json.dumps({"file": r["file"], "parsed": r["parsed"]}, ensure_ascii=False) + "\n")
    cache = {}
    for p in (ROOT / "eval/query_vectors.npz", ROOT / "data/query_cache.npz"):
        if p.exists():
            cache.update(np.load(p, allow_pickle=True)["v"].item())
    np.savez(OUT / "query_cache.npz", v=np.array(cache, dtype=object))
    size = sum(f.stat().st_size for f in OUT.iterdir()) / 1e6
    print(f"index/  {size:.0f} MB  ({len(files)} tenders, {len(cache)} stored searches)")


if __name__ == "__main__":
    main()
