"""Turn the parsed GeM bids into the search index: one Param vector per distinct item a tender asks for.

A GeM bid lists its items in one line separated by " , " (one bid in this set asks for 135 things),
so each item is embedded on its own and a bid scores as its best-matching item.

Model calls: param.embed(kind="tender") once per distinct item text, in batches. Nothing else.
Writes data/index/tenders.json, data/index/items.json and data/index/vectors.npy (row i = item i).
A rebuild keeps every stored vector and row number and embeds only texts it has not seen.
"""
import json
import os
import re
from pathlib import Path

import numpy as np

import param
from parse_all import lines

ROOT = Path(__file__).parent
OUT = Path(os.environ.get("KHOJ_INDEX", ROOT / "data/index"))
RUNS = ROOT / "data/gem/gem_runs"

CODES = re.compile(r"\((?:Q\d|V\d+)\)|\(\s*PAC Only\s*\)|\bAs per SOW\b", re.I)


def clean(s):
    s = CODES.sub("", s or "")
    s = re.sub(r"[_]{2,}|\s_\s", " ", s)
    return re.sub(r"\s+", " ", s).strip(" ,.;-")


def items_of(category):
    parts = [clean(p) for p in re.split(r"\s,\s", category or "")]
    out, seen = [], set()
    for p in parts:
        if len(p) > 2 and p.lower() not in seen:
            seen.add(p.lower())
            out.append(p[:300])
    return out


def phrases_of(item):
    """A long GeM service name ("Security Manpower Service (Version 2.0) - Office/...; Unarmed Security
    Guard") also gets its short parts, so a seller's few words are not drowned by the rest."""
    parts = [clean(p) for p in re.split(r"\s-\s|;", item)]
    return [item] + [p for p in parts if len(p) > 3 and p != item and not re.fullmatch(r"[\d\s./%-]+", p)][:6]


def bid_ids():
    """GeM's internal id per bid number, from PakkaBid's search runs, for the document link."""
    ids = {}
    for f in RUNS.glob("*.json"):
        for r in json.loads(f.read_text()).get("results", []):
            ids[r.get("bid_number")] = r.get("bid_id")
    return ids


def main():
    from location import STATES
    locs = json.loads((ROOT / "data/locations.json").read_text()) if (ROOT / "data/locations.json").exists() else {}
    ids = bid_ids()
    rows, texts, seen = [], [], {}
    for line in lines():
        r = json.loads(line)
        f = r.get("fields") or {}
        items = items_of(f.get("item_category"))
        if "error" in r or not items:
            continue
        vecs = []
        for it in items:
            for ph in phrases_of(it):
                if ph not in seen:
                    seen[ph] = len(texts)
                    texts.append(ph)
                vecs.append(seen[ph])
        rows.append({"file": r["file"], "bid_no": r["bid_no"], "item": clean(f["item_category"])[:400],
                     "items": items, "vecs": vecs, "ministry": f.get("ministry"),
                     "department": f.get("department"), "organisation": f.get("organisation"),
                     "quantity": f.get("quantity"), "end_date": f.get("end_date"),
                     "estimated_value": f.get("estimated_value"), "bid_id": ids.get(r["bid_no"]),
                     "states": sorted(set(locs.get(r["file"], {}).get("states", []))
                                      | ({f["ministry"]} if f.get("ministry") in STATES else set()))})
    OUT.mkdir(parents=True, exist_ok=True)
    have = json.loads((OUT / "items.json").read_text()) if (OUT / "items.json").exists() else []
    vecs = list(np.load(OUT / "vectors.npy")) if have else []
    known = {t: i for i, t in enumerate(have)}
    new = [t for t in texts if t not in known]
    for i in range(0, len(new), 256):
        part = param.embed(new[i:i + 256], kind="tender")
        for t, v in zip(new[i:i + 256], part):
            known[t] = len(have)
            have.append(t)
            vecs.append(v)
        np.save(OUT / "vectors.npy", np.vstack(vecs))
        (OUT / "items.json").write_text(json.dumps(have, ensure_ascii=False))
        print(f"{min(i + 256, len(new))}/{len(new)} new items", flush=True)
    for r in rows:
        r["vecs"] = [known[texts[v]] for v in r["vecs"]]
    (OUT / "tenders.json").write_text(json.dumps(rows, ensure_ascii=False))
    print(f"{len(rows)} bids, {len(texts)} distinct item texts and parts, {len(have)} vectors kept")


if __name__ == "__main__":
    main()
