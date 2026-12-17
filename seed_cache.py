"""Embed the seller sentences in demo/seed_queries.json ahead of time, so they keep working after
the hackathon API closes, with the parts of each sentence that lists several products (parts.py).
Model calls: param.embed(kind="seed"), once per sentence or part not yet stored.

    .venv/bin/python seed_cache.py
"""
import json
from pathlib import Path

import numpy as np

import param
from parts import parts

ROOT = Path(__file__).parent
CACHE = ROOT / "data/query_cache.npz"


def main():
    seeds = json.loads((ROOT / "demo/seed_queries.json").read_text())
    texts = list(dict.fromkeys(seeds["examples"] + [t for group in seeds["sellers"].values() for t in group]))
    texts = list(dict.fromkeys(texts + [p for t in texts for p in parts(t)]))
    cache = dict(np.load(CACHE, allow_pickle=True)["v"].item()) if CACHE.exists() else {}
    for p in (ROOT / "eval/query_vectors.npz",):
        if p.exists():
            cache.update({k: v for k, v in np.load(p, allow_pickle=True)["v"].item().items() if k not in cache})
    new = [t for t in texts if t not in cache]
    if new:
        cache.update(zip(new, param.embed(new, kind="seed")))
        np.savez(CACHE, v=np.array(cache, dtype=object))
    print(f"{len(texts)} seed sentences, {len(new)} embedded now, {len(cache)} stored searches in all")


if __name__ == "__main__":
    main()
