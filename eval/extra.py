"""A second test set: 25 more products x 12 languages, adding Malayalam, Punjabi and Odia.

The sentences are demo/seed_queries.json's (stored ahead of time so the demo keeps working after the
API closes); the gold patterns sit beside them. Same metrics as eval.py, Param against BM25.
Model calls: none here; the vectors come from data/query_cache.npz (seed_cache.py made them).
    .venv/bin/python eval/extra.py
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(ROOT))
from eval import tokens, scores  # noqa: E402
from parts import parts, rank_items  # noqa: E402

NAMES = {"en": "English", "hinglish": "Hinglish", "hi": "Hindi", "mr": "Marathi", "gu": "Gujarati", "bn": "Bengali",
         "ta": "Tamil", "te": "Telugu", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi", "or": "Odia"}


def run(gold_of):
    items = json.loads((ROOT / "data/index/items.json").read_text())
    vecs = np.load(ROOT / "data/index/vectors.npy")
    seeds = json.loads((ROOT / "demo/seed_queries.json").read_text())
    cache = np.load(ROOT / "data/query_cache.npz", allow_pickle=True)["v"].item()
    low = [i.lower() for i in items]
    bm25 = BM25Okapi([tokens(i) for i in items])
    rows = []
    for c, texts in seeds["sellers"].items():
        rel = np.array([bool(re.search(seeds["gold"][gold_of(c)], s)) for s in low])
        for lang, q in zip(seeds["langs"], texts):
            b = bm25.get_scores(tokens(q))
            for m, rank, zero in (("param", np.argsort(-(vecs @ cache[q])), False),
                                  ("split", rank_items(vecs, cache[q], [cache[p] for p in parts(q)]), False),
                                  ("bm25", np.argsort(-b), not (b > 0).any())):
                hit1, _ = scores(rank, rel, 1)
                hit5, _ = scores(rank, rel, 5)
                _, p10 = scores(rank, rel, 10)
                rows.append({"concept": c, "lang": lang, "q": q, "method": m, "top": items[rank[0]],
                             "hit@1": 0.0 if zero else float(hit1), "hit@5": 0.0 if zero else float(hit5),
                             "p@10": 0.0 if zero else float(p10)})
    return rows


def main():
    rows = run(lambda c: c)
    names = list(json.loads((ROOT / "demo/seed_queries.json").read_text())["sellers"])
    shifted = run(lambda c: names[(names.index(c) + 1) % len(names)])
    sanity = np.mean([r["hit@5"] for r in shifted if r["method"] == "param"])
    mean = lambda sel, k: np.mean([r[k] for r in sel])  # noqa: E731
    out = ["# Second test set: 25 products x 12 languages", "",
           f"{len(rows) // 3} seller sentences from `demo/seed_queries.json`, gold patterns beside them. "
           "Written by us, not checked by native speakers.", "",
           "| | hit@1 | hit@5 | p@10 |", "|---|---|---|---|"]
    for m, name in (("param", "Param 2 Embedding"), ("split", "Param, split at \"and\" (the product)"),
                    ("bm25", "Keyword search (BM25)")):
        sel = [r for r in rows if r["method"] == m]
        out.append(f"| {name} | {mean(sel, 'hit@1'):.2f} | {mean(sel, 'hit@5'):.2f} | {mean(sel, 'p@10'):.2f} |")
    out += ["", "## hit@5 by language", "", "| | Param | Param, split | BM25 |", "|---|---|---|---|"]
    for lang, name in NAMES.items():
        cells = [mean([r for r in rows if r["lang"] == lang and r["method"] == m], "hit@5") for m in ("param", "split", "bm25")]
        out.append(f"| {name} | " + " | ".join(f"{c:.2f}" for c in cells) + " |")
    out += ["", f"Sanity check: scored against the next product's pattern, Param's hit@5 is {sanity:.2f}.", "",
            "## Misses of the product's ranking (no right item in the top 5)", "", "| product | language | search | Param's first item |",
            "|---|---|---|---|"]
    out += [f"| {r['concept']} | {NAMES[r['lang']]} | {r['q']} | {r['top']} |"
            for r in rows if r["method"] == "split" and not r["hit@5"]]
    (Path(__file__).parent / "results-extra.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
