"""How well a seller's own words find the tender items that ask for their product.

For each of 24 products x 9 languages, rank every distinct tender item in the index and check the
top of the list against the product's gold pattern (a regex on the English item text).

Methods compared:
  param   Param 2 Embedding, cosine similarity on the whole sentence
  split   the product's ranking: the whole sentence, then each listed product's best match (parts.py)
  bm25    keyword search over the item text (rank_bm25), the usual non-AI search
  rules   PakkaBid's own word-list matcher (tender_agent.products), no AI

Model calls: param.embed(kind="eval") once per query text, and per part of a sentence that lists several
products, not already in eval/query_vectors.npz.
    .venv/bin/python eval/eval.py
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import param  # noqa: E402
from tender_agent import products as P  # noqa: E402
from parts import parts, rank_items  # noqa: E402

HERE = Path(__file__).parent
INDEX = ROOT / "data/index"
LANGS = ["en", "hinglish", "hi", "mr", "gu", "bn", "ta", "te", "kn"]
NAMES = {"en": "English", "hinglish": "Hinglish (Latin script)", "hi": "Hindi", "mr": "Marathi", "gu": "Gujarati",
         "bn": "Bengali", "ta": "Tamil", "te": "Telugu", "kn": "Kannada"}
KS = (1, 5, 10)


def tokens(s):
    return re.findall(r"\w+", s.lower())


def query_vectors(texts):
    cache = HERE / "query_vectors.npz"
    have = dict(np.load(cache, allow_pickle=True)["v"].item()) if cache.exists() else {}
    new = [t for t in texts if t not in have]
    if new:
        for t, v in zip(new, param.embed(new, kind="eval")):
            have[t] = v
        np.savez(cache, v=np.array(have, dtype=object))
    return np.vstack([have[t] for t in texts])


def scores(rank, rel, k):
    top = rel[rank[:k]]
    return top.any(), top.mean()


def mrr(rank, rel, cut=100):
    hits = np.flatnonzero(rel[rank[:cut]])
    return 1 / (hits[0] + 1) if len(hits) else 0.0


def main():
    items = json.loads((INDEX / "items.json").read_text())
    vecs = np.load(INDEX / "vectors.npy")[:len(items)]
    concepts = json.loads((HERE / "queries.json").read_text())["concepts"]
    low = [i.lower() for i in items]
    rel = {c: np.array([bool(re.search(d["gold"], s)) for s in low]) for c, d in concepts.items()}
    bm25 = BM25Okapi([tokens(i) for i in items])

    queries = [(c, l, d["q"][l]) for c, d in concepts.items() for l in LANGS if l in d["q"]]
    qv = query_vectors([q for _, _, q in queries])
    pieces = sorted({p for _, _, q in queries for p in parts(q)})
    pv = dict(zip(pieces, query_vectors(pieces))) if pieces else {}

    names = list(concepts)
    shifted = [scores(np.argsort(-(vecs @ v)), rel[names[(names.index(c) + 1) % len(names)]], 5)[0]
               for (c, _, _), v in zip(queries, qv)]
    rows = []
    for (c, lang, q), v in zip(queries, qv):
        r = rel[c]
        if not r.any():
            continue
        prods = P.describe(q).get("products") or []
        rule = np.array([P.match(prods, it)["score"] if prods else 0.0 for it in items])
        ranks = {"param": np.argsort(-(vecs @ v)),
                 "split": rank_items(vecs, v, [pv[p] for p in parts(q)]),
                 "bm25": np.argsort(-bm25.get_scores(tokens(q))),
                 "rules": np.argsort(-rule)}
        # a method that scores nothing above zero has found nothing: rank 0 hits only by luck
        zero = {"bm25": not (bm25.get_scores(tokens(q)) > 0).any(), "rules": not (rule > 0).any()}
        for m, rank in ranks.items():
            row = {"concept": c, "lang": lang, "q": q, "method": m}
            for k in KS:
                hit, prec = scores(rank, r, k)
                row[f"hit@{k}"] = 0.0 if zero.get(m) else float(hit)
                row[f"p@{k}"] = 0.0 if zero.get(m) else float(prec)
            row["mrr"] = 0.0 if zero.get(m) else mrr(rank, r)
            row["top"] = items[rank[0]] if not zero.get(m) else ""
            rows.append(row)
    (HERE / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    write_report(rows, items, rel, concepts, float(np.mean(shifted)))


def table(rows, key, labels, metric_cols):
    out = ["| " + " | ".join(["", *metric_cols]) + " |", "|" + "---|" * (len(metric_cols) + 1)]
    for k in labels:
        sel = [r for r in rows if r[key] == k]
        if sel:
            out.append(f"| {labels[k]} | " + " | ".join(f"{np.mean([r[c] for r in sel]):.2f}" for c in metric_cols) + " |")
    return out


def write_report(rows, items, rel, concepts, sanity):
    methods = {"param": "Param 2 Embedding", "split": "Param, split at \"and\" (the product)",
               "bm25": "Keyword search (BM25)", "rules": "PakkaBid word list"}
    cols = ["hit@1", "hit@5", "hit@10", "p@10", "mrr"]
    n_q = len({(r["concept"], r["lang"]) for r in rows})
    lines = ["# Evaluation", "",
             f"{n_q} seller descriptions ({len({r['concept'] for r in rows})} products x {len(LANGS)} languages) "
             f"searched against {len(items):,} distinct items from GeM tenders. A hit is a tender item matching the "
             "product's pattern in `queries.json`.", "",
             "hit@k: share of searches with a right item in the top k. p@10: share of the top 10 that are right. "
             "mrr: mean of 1 / rank of the first right item (top 100).", "",
             "## All languages", "", *table(rows, "method", methods, cols), ""]
    lines += ["## Param 2 Embedding by language", ""]
    lines += table([r for r in rows if r["method"] == "param"], "lang", NAMES, cols) + [""]
    lines += ["## hit@5 by language and method", "",
              "| | " + " | ".join(methods.values()) + " |", "|---|" + "---|" * len(methods)]
    for l in LANGS:
        cells = [np.mean([r["hit@5"] for r in rows if r["lang"] == l and r["method"] == m] or [0]) for m in methods]
        lines.append(f"| {NAMES[l]} | " + " | ".join(f"{c:.2f}" for c in cells) + " |")
    lines += ["", f"Sanity check: scored against the next product's pattern, Param's hit@5 is {sanity:.2f} "
              "(a few neighbours are related, such as desktop and laptop).", ""]
    lines += ["## Param misses (no right item in the top 5)", "", "| product | language | search | Param's first item |",
              "|---|---|---|---|"]
    for r in rows:
        if r["method"] == "param" and not r["hit@5"]:
            lines.append(f"| {r['concept']} | {NAMES[r['lang']]} | {r['q']} | {r['top']} |")
    lines += ["", "## Gold items per product", "", "| product | right items in the index |", "|---|---|"]
    lines += [f"| {c} | {int(rel[c].sum())} |" for c in concepts]
    (HERE / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:30]))


if __name__ == "__main__":
    main()
