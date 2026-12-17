"""Read every GeM bid PDF in data/gem/gem_live once and keep the fields in data/bids.jsonl.

No model is called here: PakkaBid's parser reads the PDF's text layer.
"""
import json
import sys
from pathlib import Path

from tender_agent.parse import parse

ROOT = Path(__file__).parent
PDFS = ROOT / "data/gem/gem_live"
OUT = ROOT / "data/bids.jsonl"


def one(path):
    try:
        p = parse(str(path))
        return {"file": path.name, "bid_no": p.get("bid_no"), "recognised": p.get("recognised"),
                "fields": p.get("fields", {}), "parsed": p}
    except Exception as e:
        return {"file": path.name, "error": f"{type(e).__name__}: {e}"}


def shard(k, n):
    out = OUT.with_suffix(f".{k}.part")
    done = {json.loads(l)["file"] for l in out.open()} if out.exists() else set()
    todo = [p for p in sorted(PDFS.glob("*.pdf"))[k::n] if p.name not in done]
    with out.open("a") as f:
        for p in todo:
            f.write(json.dumps(one(p), ensure_ascii=False, default=str) + "\n")
            f.flush()


def lines():
    """The parsed bids so far: the merged file, else the shards still being written."""
    files = [OUT] if OUT.exists() else sorted(OUT.parent.glob("bids.*.part"))
    for f in files:
        for l in f.open():
            if l.endswith("\n"):
                yield l


def merge():
    rows = [json.loads(l) for part in sorted(OUT.parent.glob("bids.*.part")) for l in part.open()]
    with OUT.open("w") as f:
        for r in sorted(rows, key=lambda r: r["file"]):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    bad = sum("error" in r for r in rows)
    cat = sum(bool(r.get("fields", {}).get("item_category")) for r in rows)
    print(f"total {len(rows)}, errors {bad}, with item_category {cat}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["merge"]:
        merge()
    else:
        shard(int(sys.argv[1]), int(sys.argv[2]))
