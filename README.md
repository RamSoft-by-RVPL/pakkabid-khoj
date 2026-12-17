# PakkaBid Khoj

Find the government tenders that want what you make, by describing your business in your own language.

**Try it:** https://khoj.ramyaventures.in

![The page in Hindi: steel utensils, with the checks behind one "can bid" verdict](demo/shots/hi-verdict.png)

**In 30 seconds:** a seller types what they make in any Indian language; Param 2 Embedding (the only AI model) finds the GeM tender items that mean the same thing among 41,895 item texts; PakkaBid's written rules say whether the firm can bid, and why, in the seller's language. Right item in the top 5 for 97% of 216 test searches in 9 languages (keyword search: 21%, and 0% in Indian scripts). Clone and run: the index is in the repo, no key needed, and it keeps working after the hackathon API closes. Slides, a demo video and a presenter's script are in [`demo/`](demo/).

India's Government e-Marketplace (GeM) posts thousands of tenders a week, and every one of them is written in English, in procurement words: "Stainless Steel Dining Table With Fixed Chair (Q2)", "Propeller Type AC Ventilating Fans - Exhaust Fans as per IS 2312". A steel-furniture maker in Ludhiana or a tailoring unit in Tiruppur describes the same goods in Punjabi, Tamil or Hinglish, and keyword search across that gap finds nothing. Small firms (MSEs) have a legal purchase preference on GeM, and the gap stops them from using it.

PakkaBid Khoj closes it in two steps:

1. **Find by meaning.** The seller writes what they make, in an Indian language, English or a mix (we tested 10 Indian languages plus English and Hinglish, below). Param 2 Embedding places their words and every item of every tender in the same meaning space, so "हम स्टील की अलमारियाँ बनाते हैं" lands among "Steel almirah", "Steel Almirah / Cabinets" and "Steel Locker" (all in its top 8). A tender that asks for many different things (one in this set lists 135) is matched item by item, and the card says which item matched and out of how many.
2. **Say whether they can bid.** For each match, PakkaBid's rules engine reads the tender's own terms (minimum turnover, years of experience, past performance, MSE and startup relaxations, OEM rules, EMD waivers) against the firm's figures (the seller sets them on the page: MSE, startup, makes it, turnover, years, most units supplied in a year, local content, BIS licence; the browser keeps them), and gives a verdict in plain words: can bid, can bid on a waiver, check first, or cannot bid, with the reason for each check. The page, the check names and the reasons are shown in the seller's language (11 languages): the rules write each reason in English, and [`static/reasons.js`](static/reasons.js) turns its common sentence shapes into the page language from fixed templates the team wrote, carrying the numbers across. No model translates anything. The templates cover 99.9% of the 35,289 reasons the rules give across all 7,552 tenders for the page's starting firm (MSE, makes it, 40 lakh, 2 years, 200 units, 60%, no BIS); the rare sentence they do not cover stays in English, with a note saying so.

"More like this" on any tender finds tenders that ask for the same things, using the tender's own item vectors.

Every search lives in the page address (`?q=...&lang=ta`), so a seller can bookmark it or send it on WhatsApp with one tap; the link opens with its results, in its language.

## Every call the product makes to a model

The only AI model anywhere in the product is **Param 2 Embedding** (`param2-embedding`), called through BharatGen's hackathon API at `https://api-3cf4b59f.bharatgen.com/v1/embeddings`. All calls go through one function, `param.embed()` in [`param.py`](param.py), which writes one line per request to `data/model_calls.log` (time, purpose, number of texts).

| When | Where | What is embedded | How often |
|---|---|---|---|
| Building the index (offline, once) | `build_index.py` | each distinct item text from the GeM tenders | once per distinct item; reused on rebuilds |
| A seller searches | `server.py`, `query_vector()` | the seller's own words, and each part when the sentence lists several products ("glassware and chemicals", split at the word for "and", a comma or "&" by [`parts.py`](parts.py)) | once per new text; a repeated search reuses its stored vectors |
| Running the evaluation (offline) | `eval/eval.py` | the 216 test descriptions and their parts | once per text; stored in `eval/query_vectors.npz` |
| Storing demo searches (offline, once) | `seed_cache.py` | 308 seller sentences in 12 languages (`demo/seed_queries.json`) and their parts | once per text; stored in `data/query_cache.npz` |
| Test set 3 (offline, once) | `eval/heldout.py` | 50 two-product sentences and their 100 parts | once per text; stored in `eval/heldout_vectors.npz` |
| Score bands (offline, once) | `eval/bands.py` | 7 searches for things GeM does not buy | twice (once while setting the bands, once for this script); stored in `eval/offtopic_vectors.npz` |

The log also holds calls made while building: `test` (398 texts in 22 requests, 21:08 to 21:19 on 16 December: first probes of the API before any product code used it) and `split-test` (the 786 part vectors embedded while choosing the split rule, then copied into the stored searches). The hosted copy's log adds `latency` (3 texts on 17 December: timing Param from inside the server).

Nothing else is a model:

- **Matching** is cosine similarity between Param's unit vectors (a dot product in NumPy).
- **Splitting a sentence that lists several products** is a regular expression on the word for "and" in each language, a comma or "&"; each part's vector is blended with the whole sentence's (vector arithmetic). The whole sentence keeps the first two places, each part's best tender comes next.
- **"More like this"** reuses the tender's stored item vectors. No new call.
- **Eligibility** is PakkaBid's rules engine (`tender_agent/rules.py`, `atc.py`, `meaning.py`, `products.py`): fixed rules and word lists, no model.
- **Reading the bid PDFs** is PyMuPDF on the PDF's text layer (`tender_agent/parse.py`). There is no OCR: Tesseract is a neural network, so we took it out of PakkaBid's parser along with its attachment downloader. A scanned page (2 of 7,556 bids have any) is left unread: the card adds a "Scanned pages" check and never says "can bid" outright, only "check first" (tested).
- No LLM, no other embedding model and no reranker is installed, imported or called. `requirements.txt` is the complete list of libraries. `tests/test_khoj.py` checks this on every run: it fails if any file imports a model library or a network library (other than `param.py`), or names an outside program such as `tesseract` or `curl`; a planted-offender test shows the check can fail.

## Evaluation

[`eval/results.md`](eval/results.md) has the full tables. In short: 24 products that GeM buys often, each described the way a seller would say it, in 9 languages (English, Hinglish in Latin script, Hindi, Marathi, Gujarati, Bengali, Tamil, Telugu, Kannada): 216 searches against all 41,895 distinct tender item texts and item parts. A hit is a returned item that matches the product's pattern (a regex on the English item text, in [`eval/queries.json`](eval/queries.json)).

| Method | hit@1 | hit@5 | hit@10 | p@10 |
|---|---|---|---|---|
| **Param 2 Embedding** | **0.81** | **0.97** | **0.98** | **0.80** |
| Keyword search (BM25) | 0.19 | 0.21 | 0.22 | 0.17 |
| PakkaBid's word list (no AI) | 0.07 | 0.09 | 0.09 | 0.08 |

hit@k is the share of searches with a right item in the top k; p@10 is the share of the top 10 that are right. In English, keyword search is close (hit@5 0.92 against Param's 1.00), and in Hinglish, which is Latin script and shares GeM's English words, it does better (1.00 against 0.96). In the seven Indian scripts it finds nothing at all (0.00), while Param stays between 0.92 (Tamil) and 1.00 (Hindi, Kannada). That gap is the reason this product needs Param.

Three changes were measured on the way. Splitting multi-item tenders into one vector per item. Embedding the short parts of long service names as well ("Unarmed Security Guard" out of "Security Manpower Service (Version 2.0) - ...; Unarmed Security Guard"), which moved hit@5 from 0.94 to 0.97, mostly on service searches (`eval/results-before-parts.md` keeps the earlier run). And, on 17 December, lifting a cap of 60 items per tender that the first build had: 136 tenders list more (one lists 135), so 2,422 item texts were never searched. Embedding them moved the second set's hit@5 from 0.90 to 0.94 and left this set's at 0.97 (hit@1 0.82 to 0.81). Most of the gain was laboratory glassware: the big lab tenders list it after their 60th item, so before the fix a glassware seller's sentence found "Lab Furniture" first (7 of the 12 languages missed glassware in the top 5 even with the split); now all 12 find "Laboratory Glassware". Seven searches still miss; they are listed at the end of `eval/results.md` with what Param returned instead.

A sanity check: scoring every search against the next product's pattern gives hit@5 = 0.05 (a few neighbours are related, such as desktop and laptop), so the metric does not pass by itself. Where the page's bands come from is in [`eval/results-bands.md`](eval/results-bands.md): Param's right first answers have a median score of 0.80, 75% are at 0.78 or above and 99% at 0.72 or above, while seven searches for things GeM does not buy (yoga classes, Bollywood films, "asdf qwerty") top out at 0.73.

**A second test set** ([`eval/results-extra.md`](eval/results-extra.md)): 25 more products in 12 languages, adding Malayalam, Punjabi and Odia, 300 sentences. Param on the whole sentence: hit@1 0.84, hit@5 0.94, against BM25's 0.13 and 0.15. BM25 again scores 0.00 in every Indian script, but in Hinglish it does better than Param here (hit@5 0.92 against 0.84). Its sanity check gives 0.01.

Many of Param's misses had one cause: a sentence that lists two products, where Param matches the stronger word. The product splits such a sentence at the word for "and" in each language, or at a comma or "&" ([`parts.py`](parts.py)), and gives each listed product's best tender a place right after the whole sentence's top two. On this set that lifts hit@5 from 0.94 to 0.95 (Hinglish 0.84 to 0.88, Odia 0.84 to 0.88), leaves hit@1 at 0.84 and leaves the first set unchanged. We tried five ways of using the parts on these same two sets and kept the one that lowered hit@1 on neither; plainer versions (best match of any part) did worse, because a fragment without its sentence loses its context. Since the rule was chosen on these sets, take that gain as optimistic; the third set below tests it on sentences it was not chosen on. The evaluation ranks items; the page ranks tenders by their best item, with the same rule. What still misses is a material word winning over the product: "cotton bedsheets and blankets" finds cotton cloth in 5 of 12 languages, "foam mattresses and pillows" misses in 5 of 12 (foam tape, fabric or a broom comes first); we report this rather than tune the patterns around it.

**A third test set, kept out of the choice** ([`eval/results-heldout.md`](eval/results-heldout.md)): after the rule was fixed we wrote 50 new sentences, ten sellers who each list two products (office chairs and steel tables, CCTV cameras and biometric attendance machines, ...) in English, Hinglish, Hindi, Tamil and Bengali, and counted a sentence found when the top 5 items hold both products. The split rule raises this from 0.56 to 0.74 (top 10: 0.70 to 0.76) and changes nothing in the top 2; BM25 finds 0.22. Nothing was tuned on this set; its 13 misses are listed, mostly rare pairs such as bandages and syringes, which have about 25 items each in the index.

What this does not show: the test descriptions were written by us with an AI coding assistant, not collected from real sellers, and none has been checked by a native speaker yet (checked rows will be listed in `eval/README.md`). The gold patterns are regexes, so a right item worded unusually counts as a miss and a pattern word used in another sense can count as a hit. The tenders are the ones PakkaBid fetched from GeM between 6 and 16 December 2026, a snapshot: on the morning of 17 December 5,501 of the 7,552 were still open, and the number falls each day until the index is refreshed.

## Run it

The repo carries the packed index in `index/` (202 MB: float16 vectors in five parts under 50 MB, the parsed tender terms, and the 523 stored searches with their parts), so a clone runs with no API key and no PDFs; every example and stored search works:

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python server.py                                # http://127.0.0.1:8790
```

We checked this on a copy holding only the repo's files, and all tests pass. Against the full float32 index, the float16 copy gives the same top 20 tenders in the same order for 519 of the 523 stored searches and the same 20 for 521, with scores within 0.001. The "tender document" link appears only where the bid PDF is on disk.

From the bid PDFs, with a key (any new search then works too):

```
echo "PARAM_API_KEY=<your key>" > .env
.venv/bin/python parse_all.py 0 1 && .venv/bin/python parse_all.py merge   # read the bid PDFs
.venv/bin/python build_index.py                                            # embed every tender item
.venv/bin/python seed_cache.py                                             # store the demo searches
.venv/bin/python server.py                                                 # http://127.0.0.1:8790
.venv/bin/python eval/eval.py && .venv/bin/python eval/extra.py            # test sets 1 and 2
.venv/bin/python eval/heldout.py && .venv/bin/python eval/bands.py         # test set 3, score bands
.venv/bin/python pack.py                                                   # index/
.venv/bin/python -m pytest tests                                           # 36 tests, offline
```

**The hosted copy** at https://khoj.ramyaventures.in is this repo in a container ([`deploy/`](deploy/)) behind a Cloudflare tunnel, with the key in an env file on the server. Because every new search spends the key, the server allows each visitor 20 new searches in 10 minutes and the whole site 300 in an hour, takes at most 300 letters and embeds at most 4 parts of one sentence; stored searches are never limited.

**After the API closes** (17 Dec, 6 pm) a new search cannot be embedded. The page then says so in the seller's language and offers the stored searches closest in spelling (letter-triple overlap, no model), each one click away. Every example, every sentence of test sets 1 and 2 and every demo sentence is stored.

## Data and credits

- **Tenders:** 7,556 public bid documents from GeM (bidplus.gem.gov.in), fetched by PakkaBid between 6 and 16 December 2026; 7,552 are in the index (4 list no item we could read). Public documents, used for search only.
- **PakkaBid** (`tender_agent/`): our own earlier project, built by this team and two classmates for the IIM Mumbai Buildathon (6 December 2026) and published at github.com/RamSoft-by-RVPL/pakkabid. Khoj reuses its PDF parser and its rules engine, with OCR and the attachment downloader removed, and drops its other modules. Everything Param does here (the multilingual search, item-level matching, "more like this", the query cache and the evaluation) was built during the Embeddathon, from 6 pm on 16 December 2026.
- **Libraries:** NumPy, PyMuPDF, rank-bm25 (evaluation baseline only), certifi; pytest for the tests. Font: IBM Plex Sans (SIL Open Font License).

Team Vagabonds: Harsh Bajpai, Manas Bharadia (IIM Mumbai).
