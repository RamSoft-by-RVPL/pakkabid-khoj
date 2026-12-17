# Presenting PakkaBid Khoj

What is here:

- `PakkaBid Khoj - Embeddathon.pptx` (and `.pdf`): 7 slides, about 3 minutes
- `PakkaBid Khoj - demo.mp4`: 97 s, silent with captions, so one of us can talk over it
- `shots/`: screenshots of the real page, for the slides or a backup if the laptop misbehaves
- `khoj-video/`: the video's source (HyperFrames); re-record with the scripts noted in the session log

## Before going on stage

1. Open https://khoj.ramyaventures.in (the hosted copy). If the venue network blocks it, run `cd ~/embeddathon && .venv/bin/python server.py` and open http://127.0.0.1:8790 instead
2. Click one example chip so the index is warm (first search loads the PDF verdict data)
3. After 6 pm on 17 Dec the API is closed: only stored searches run. Use the example chips, or type one of the sentences in `demo/seed_queries.json`. Anything else shows the "closest stored searches" message, which is itself worth showing once
4. Keep the video open in a second window in case the live page fails
5. The firm's figures stay in the browser between visits. Before going on, check they read MSE, makes it, 40 lakh, 2 years, 200 units, 60%, no BIS (the numbers the video and slides use), or open the page in a private window
6. Worth showing live if there is time: pick Tamil, open "Why" on a card (the checks read in Tamil), then raise "Most units supplied in a year" to 5000 and search again: the count of bids you can take goes up

## Three-minute script

**Slide 1 (20 s).** We built PakkaBid Khoj. A small manufacturer writes what they make, in their own language, and sees which government tenders ask for it and whether they can bid. Param 2 Embedding is the only AI model in it.

**Slide 2 (30 s).** GeM posts thousands of tenders, all in procurement English: "Stainless Steel Cooking Pot", or "Steel glass" as one line in a list of 92 items. A utensil maker in Ludhiana says it in Punjabi or Hinglish. Keyword search scored zero on every sentence we wrote in an Indian script. And finding the tender is half of it: turnover, experience and past-supply conditions decide whether you can bid at all.

**Slide 3 (30 s).** Param turns the seller's words into a meaning vector, once per search. Every item of every tender was embedded on its own, 41,895 item texts, so one line in a long list is found. Then PakkaBid's written rules, no model, check the firm against the tender's conditions. We even took OCR out of the parser, because Tesseract is a neural network.

**Live demo or video (60 s).** Hindi example, open "Why this verdict". Switch the page to Tamil, click the Tamil example. Tick "Only tenders I can bid on" and pick a state. "More like this" on one card.

**Slide 5 (20 s).** 216 test sentences in 9 languages: the right item in the top 5 for 97%. Keyword search 21%, and 0 in Indian scripts. A second set of 300 sentences in 12 languages, including Malayalam, Punjabi and Odia: 95%.

**Slides 6 and 7 (20 s).** A test fails the build if any file imports a model library; we showed it failing on the original code. The demo keeps working after the API closes. A sentence listing two products is split at the "and": on 50 new sentences we kept out of that choice, both products reach the top 5 in 74% instead of 56%. And our honest limits: a material word can still win ("cotton bedsheets" finds cotton cloth), and our sentences and templates are not yet native-checked.

## Questions we expect

- **Is BM25 an AI model ?** No, it is word counting; it is only in the evaluation, as the baseline, never in the product.
- **Why not translate the query to English first ?** That needs a translation model, which the rules do not allow, and it is the step that loses meaning for words like "almirah" or "dabba". Param maps both languages into one space directly.
- **How did you pick 0.78 and 0.72 ?** From the evaluation (`eval/results-bands.md`): right first answers have a median of 0.80, 75% are at 0.78 or above and 99% at 0.72 or above; seven searches for things GeM does not buy top out at 0.73.
- **What does it cost to keep current ?** Only new item texts need embedding, so a day of GeM is at most about 4,000 short texts (41,895 over the 11 days we fetched), about 250 requests; the rest is cached.
- **Why did lab glassware fail before ?** Our first build kept only the first 60 items of each tender; the big lab tenders list glassware later. Lifting the cap added 2,422 item texts and the glassware sentences now find it in all 12 languages.
- **Did you tune the split on your test sets ?** Yes, on the first two, so we wrote a third after fixing the rule: 50 sentences that each list two products, in 5 languages. Both products reach the top 5 in 74% of them with the split and 56% without; keyword search manages 22%. It is in `eval/results-heldout.md`.
- **Who wrote the test sentences ?** We did, with an AI coding assistant, and they are not yet checked by native speakers. We say so in the README.
- **What happens to scanned bids ?** The scanned pages are left unread, the card adds a "Scanned pages" check and the verdict can be at best "check first". 2 of 7,556 bids had scanned pages.
