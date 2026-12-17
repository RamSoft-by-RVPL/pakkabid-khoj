"""Where the page's bands (strong >= 0.78, likely >= 0.72) come from: the score of Param's first answer when it
is right (test set 1), against seven searches for things GeM does not buy.
Model calls: param.embed(kind="calibration") once for the seven off-topic searches, stored in
eval/offtopic_vectors.npz; a second run makes none.
    .venv/bin/python eval/bands.py
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
STORE = HERE / "offtopic_vectors.npz"
OFF = ["मैं बच्चों को योग सिखाता हूँ", "We make Bollywood films", "I am a wedding photographer in Jaipur",
       "hum shaadi mein dhol bajaate hain", "நான் பரதநாட்டியம் கற்பிக்கிறேன்", "We grow organic mangoes", "asdf qwerty"]


def main():
    items = json.loads((ROOT / "data/index/items.json").read_text())
    vecs = np.load(ROOT / "data/index/vectors.npy")
    low = [i.lower() for i in items]
    qv = np.load(HERE / "query_vectors.npz", allow_pickle=True)["v"].item()
    right, wrong = [], []
    for d in json.loads((HERE / "queries.json").read_text())["concepts"].values():
        rel = np.array([bool(re.search(d["gold"], s)) for s in low])
        for q in d["q"].values():
            s = vecs @ qv[q]
            i = int(np.argmax(s))
            (right if rel[i] else wrong).append(float(s[i]))
    if STORE.exists():
        off = np.load(STORE)["v"]
    else:
        import param
        off = param.embed(OFF, kind="calibration")
        np.savez(STORE, v=off)
    right = np.array(right)
    out = ["# Score bands", "",
           f"Param's first answer on test set 1, when right ({len(right)} searches): median {np.median(right):.2f}, "
           f"{(right >= .78).mean():.0%} at 0.78 or above, {(right >= .72).mean():.0%} at 0.72 or above, lowest {right.min():.2f}.",
           f"When wrong ({len(wrong)}): " + ", ".join(f"{x:.2f}" for x in sorted(wrong)) + ".", "",
           "Searches for things GeM does not buy, and their best score:", "",
           "| search | best score | item |", "|---|---|---|"]
    for q, v in zip(OFF, off):
        s = vecs @ v
        i = int(np.argmax(s))
        out.append(f"| {q} | {s[i]:.2f} | {items[i][:60]} |")
    (HERE / "results-bands.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
