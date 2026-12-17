# How the evaluation was made

- `queries.json`: 24 products that GeM buys often, chosen from the tenders in the index, each with a regex that marks a tender item asking for it, and one seller-style description in each of 9 languages.
- The descriptions were written by the team with an AI coding assistant, in the words a small firm would use ("we make", "we supply", "we install"), not copied from any tender.
- Native-speaker check: NOT DONE YET. Rows checked by a native speaker will be listed here, language by language.
- `eval.py` ranks all distinct tender items for each description with three methods (Param 2 Embedding, BM25 keyword search, PakkaBid's word-list matcher) and writes `results.md` and `results.json`.
- Sanity check: scoring each search against the next product's pattern gives hit@5 = 0.05 (a few neighbours are related, such as desktop and laptop); `eval.py` prints it in `results.md`.

- `heldout.json` (test set 3): 10 sellers who list two products in one sentence, in 5 languages, 50 sentences, written on 17 Dec after the split rule in `parts.py` was fixed and never used to tune it. `heldout.py` writes `results-heldout.md`; a sentence counts as found at k when the top k items match both products' patterns.

Query vectors are kept in `query_vectors.npz`, so the evaluation reruns without the API; test set 3's are in `heldout_vectors.npz`.
