"""Test set 3: sentences that list two products, written after parts.py's rule was fixed.

Asks whether the split rule helps on sentences it was not chosen on. A sentence is found at k when the
top k items hold a match for each of its two products. Param alone, Param split at "and", BM25.
Model calls: param.embed(kind="heldout") once per sentence or part not yet in eval/heldout_vectors.npz;
a second run makes none.
    .venv/bin/python eval/heldout.py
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
from eval import tokens  # noqa: E402
from parts import parts, rank_items  # noqa: E402

HERE = Path(__file__).parent
STORE = HERE / "heldout_vectors.npz"
NAMES = {"en": "English", "hinglish": "Hinglish", "hi": "Hindi", "ta": "Tamil", "bn": "Bengali"}
METHODS = (("param", "Param, whole sentence"), ("split", 'Param, split at "and" (the product)'), ("bm25", "BM25"))


def vectors(texts):
    store = dict(np.load(STORE, allow_pickle=True)["v"].item()) if STORE.exists() else {}
    new = [t for t in dict.fromkeys(texts) if t not in store]
    if new:
        import param
        store.update(zip(new, param.embed(new, kind="heldout")))
        np.savez(STORE, v=np.array(store, dtype=object))
    print(f"{len(new)} texts embedded, {len(store)} stored")
    return store


def found(order, rel, k):
    top = order[:k]
    return all(r[top].any() for r in rel)


def main():
    items = json.loads((ROOT / "data/index/items.json").read_text())
    vecs = np.load(ROOT / "data/index/vectors.npy")
    low = [i.lower() for i in items]
    data = json.loads((HERE / "heldout.json").read_text())
    texts = [t for s in data["sellers"] for t in s["texts"]]
    vec = vectors(texts + [p for t in texts for p in parts(t)])
    bm25 = BM25Okapi([tokens(i) for i in items])
    rows = []
    for s in data["sellers"]:
        rel = [np.array([bool(re.search(g, x)) for x in low]) for g in s["gold"]]
        for lang, q in zip(data["langs"], s["texts"]):
            b = bm25.get_scores(tokens(q))
            orders = {"param": np.argsort(-(vecs @ vec[q])),
                      "split": rank_items(vecs, vec[q], [vec[p] for p in parts(q)]),
                      "bm25": np.argsort(-b) if (b > 0).any() else None}
            for m, order in orders.items():
                rows.append({"lang": lang, "q": q, "m": m,
                             **{f"at{k}": order is not None and found(order, rel, k) for k in (2, 5, 10)}})

    def mean(rs, key):
        return sum(r[key] for r in rs) / len(rs)

    out = [f"# Test set 3: two products in one sentence ({len(texts)} sentences)", "",
           "Written after the split rule was chosen; not used to tune it. Found at k: the top k items hold both products.", "",
           "| Method | both in top 2 | both in top 5 | both in top 10 |", "|---|---|---|---|"]
    for m, name in METHODS:
        rs = [r for r in rows if r["m"] == m]
        out.append(f"| {name} | {mean(rs, 'at2'):.2f} | {mean(rs, 'at5'):.2f} | {mean(rs, 'at10'):.2f} |")
    out += ["", "Both in top 5, by language:", "", "| Language | Param | Split | BM25 |", "|---|---|---|---|"]
    for lang in data["langs"]:
        cells = [f"{mean([r for r in rows if r['m'] == m and r['lang'] == lang], 'at5'):.2f}" for m, _ in METHODS]
        out.append(f"| {NAMES[lang]} | " + " | ".join(cells) + " |")
    miss = [r["q"] for r in rows if r["m"] == "split" and not r["at5"]]
    out += ["", f"Split misses at 5 ({len(miss)}):", ""] + [f"- {q}" for q in miss]
    (HERE / "results-heldout.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
