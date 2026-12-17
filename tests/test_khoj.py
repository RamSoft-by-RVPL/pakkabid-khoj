"""Tests that run offline: no request reaches Param. The server runs on a three-tender index with
hand-made vectors, so the ranking can be checked exactly."""
import ast
import io
import json
import os
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).parent.parent
FIX = Path(__file__).parent / "fixture_index"


def _fixture():
    FIX.mkdir(exist_ok=True)
    soon = (datetime.now() + timedelta(days=5)).isoformat(timespec="seconds")
    gone = (datetime.now() - timedelta(days=5)).isoformat(timespec="seconds")
    items = ["Steel almirah", "Office chair", "Steel tumbler", "Desktop computer"]
    vecs = np.eye(4, 8, dtype=np.float32)
    vecs[2] = np.array([0.8, 0, 0.6, 0, 0, 0, 0, 0], dtype=np.float32)  # tumbler sits near almirah
    base = {"ministry": "M", "department": "D", "organisation": "O", "quantity": 10, "estimated_value": 0}
    tenders = [
        {**base, "file": "a.pdf", "bid_no": "GEM/A", "item": "Steel almirah", "items": ["Steel almirah"],
         "vecs": [0], "end_date": soon, "states": ["Maharashtra"]},
        {**base, "file": "b.pdf", "bid_no": "GEM/B", "item": "Office chair, Steel tumbler",
         "items": ["Office chair", "Steel tumbler"], "vecs": [1, 2], "end_date": soon, "states": ["Gujarat"]},
        {**base, "file": "c.pdf", "bid_no": "GEM/C", "item": "Steel almirah", "items": ["Steel almirah"],
         "vecs": [0], "end_date": gone, "states": ["Maharashtra"]},
        {**base, "file": "d.pdf", "bid_no": "GEM/D", "item": "Desktop computer", "items": ["Desktop computer"],
         "vecs": [3], "end_date": soon, "states": []},
    ]
    (FIX / "tenders.json").write_text(json.dumps(tenders))
    (FIX / "items.json").write_text(json.dumps(items))
    np.save(FIX / "vectors.npy", vecs)


_fixture()
os.environ["KHOJ_INDEX"] = str(FIX)
import param  # noqa: E402
import server  # noqa: E402


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """Any real request fails the test; the cache and the call log go to a temp folder."""
    def no_net(*a, **k):
        raise AssertionError("a test tried to reach the network")
    monkeypatch.setattr(param, "_post", no_net)
    monkeypatch.setattr(param, "LOG", tmp_path / "calls.log")
    monkeypatch.setattr(server, "CACHE", tmp_path / "cache.npz")
    monkeypatch.setattr(server, "QCACHE", {})
    monkeypatch.setattr(server, "DOWN", {"until": 0.0})
    monkeypatch.setattr(server, "SEEN", {})


def fake_embed(vec):
    calls = []

    def embed(texts, kind="query", **opts):
        calls.append((texts, kind))
        return np.array([vec] * len(texts), dtype=np.float32)
    return embed, calls


# The rule: Param 2 Embedding is the only model, and param.py is the only file that talks to a server.

NET = {"urllib.request", "http.client", "requests", "httpx", "aiohttp", "socket", "urllib3"}
MODELS = {"torch", "transformers", "sentence_transformers", "openai", "anthropic", "google.generativeai",
          "cohere", "tensorflow", "keras", "sklearn", "onnxruntime", "llama_cpp", "ollama", "mistralai",
          "vertexai", "litellm", "langchain", "fastembed", "faiss"}


def imports_of(source):
    out = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module)
    return out


PROGRAMS = {"tesseract", "curl", "wget", "ollama", "llama-cli", "whisper"}  # OCR is a neural network too


def programs_run(source):
    """Outside programs a file names as a string: what subprocess would be asked to start."""
    return {node.value.rsplit("/", 1)[-1] for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and node.value.rsplit("/", 1)[-1] in PROGRAMS}


def offenders(files):
    """(file, module or program) pairs that break the rule."""
    bad = []
    for name, source in files:
        bad += [(name, prog) for prog in sorted(programs_run(source))]
        for mod in imports_of(source):
            top = {mod, mod.split(".")[0]}
            if top & MODELS:
                bad.append((name, mod))
            elif top & NET and name != "param.py":
                bad.append((name, mod))
    return bad


def project_sources():
    skip = {".venv", "tests", "data", "__pycache__"}
    for f in ROOT.rglob("*.py"):
        if not skip & set(f.relative_to(ROOT).parts):
            yield str(f.relative_to(ROOT)), f.read_text()


def test_param_is_the_only_model_and_the_only_network_call():
    files = list(project_sources())
    assert len(files) > 10, "the scan found too few files to mean anything"
    assert offenders(files) == []


def test_the_model_guard_can_fail():
    planted = [("server.py", "import openai\n"), ("eval/x.py", "from sentence_transformers import X\n"),
               ("build_index.py", "import urllib.request\n"), ("param.py", "import urllib.request\n"),
               ("tender_agent/parse.py", "subprocess.run([shutil.which('tesseract'), png])\n"),
               ("tender_agent/attachments.py", "subprocess.run(['/usr/bin/curl', '-sL', uri])\n")]
    assert offenders(planted) == [("server.py", "openai"), ("eval/x.py", "sentence_transformers"),
                                  ("build_index.py", "urllib.request"), ("tender_agent/parse.py", "tesseract"),
                                  ("tender_agent/attachments.py", "curl")]


def test_requirements_hold_no_model_library():
    reqs = {line.split("#")[0].split("=")[0].split("<")[0].split(">")[0].strip().lower()
            for line in (ROOT / "requirements.txt").read_text().split("\n") if line.split("#")[0].strip()}
    assert reqs & {m.replace("_", "-") for m in MODELS} == set()


# param.embed

def test_embed_returns_unit_vectors_in_input_order_and_logs_each_request(monkeypatch):
    def post(path, body, timeout=120):
        n = len(body["input"])
        rows = [{"index": i, "embedding": [float(i + 1), 2.0, 0.0]} for i in range(n)]
        return {"data": rows[::-1]}
    monkeypatch.setattr(param, "_post", post)
    v = param.embed([f"t{i}" for i in range(20)], kind="query", batch=16)
    assert v.shape == (20, 3)
    assert np.allclose(np.linalg.norm(v, axis=1), 1)
    assert v[0, 0] < v[15, 0]  # order follows "index", not the order the server sent
    log = param.LOG.read_text().splitlines()
    assert sorted(line.split("\t")[2] for line in log) == ["16", "4"]
    assert {line.split("\t")[1] for line in log} == {"query"}


def test_embed_retries_a_rate_limit_then_succeeds(monkeypatch):
    tries = []

    def post(path, body, timeout=120):
        tries.append(1)
        if len(tries) == 1:
            raise urllib.error.HTTPError("u", 429, "slow down", {}, io.BytesIO())
        return {"data": [{"index": 0, "embedding": [3.0, 4.0]}]}
    monkeypatch.setattr(param, "_post", post)
    monkeypatch.setattr(param.time, "sleep", lambda s: None)
    assert np.allclose(param.embed(["x"]), [[0.6, 0.8]])
    assert len(tries) == 2


def test_embed_does_not_retry_a_bad_key(monkeypatch):
    def post(path, body, timeout=120):
        raise urllib.error.HTTPError("u", 401, "bad key", {}, io.BytesIO())
    monkeypatch.setattr(param, "_post", post)
    with pytest.raises(urllib.error.HTTPError):
        param.embed(["x"])
    assert not param.LOG.exists()


def test_embed_of_nothing_makes_no_request():
    assert param.embed([]).shape[0] == 0


# Search and ranking

def test_search_ranks_by_the_best_matching_item(monkeypatch):
    embed, calls = fake_embed([0.8, 0, 0.6, 0, 0, 0, 0, 0])  # "tumbler"
    monkeypatch.setattr(param, "embed", embed)
    r = server.search({"q": "steel glass", "only_open": True})["results"]
    assert [x["bid_no"] for x in r][:2] == ["GEM/B", "GEM/A"]
    assert r[0]["matched"] == "Steel tumbler" and r[0]["n_items"] == 2
    assert r[0]["band"] == "strong" and r[0]["score"] == 1.0
    assert calls == [(["steel glass"], "query")]


def test_closed_tenders_drop_out_only_when_asked(monkeypatch):
    monkeypatch.setattr(param, "embed", fake_embed([1, 0, 0, 0, 0, 0, 0, 0])[0])
    open_only = {x["bid_no"] for x in server.search({"q": "almirah", "only_open": True})["results"]}
    every = {x["bid_no"] for x in server.search({"q": "almirah", "only_open": False})["results"]}
    assert "GEM/C" not in open_only and "GEM/C" in every


def test_state_filter_keeps_only_that_state(monkeypatch):
    monkeypatch.setattr(param, "embed", fake_embed([1, 0, 0.6, 0, 0, 0, 0, 0])[0])
    r = server.search({"q": "steel", "state": "Gujarat"})["results"]
    assert [x["bid_no"] for x in r] == ["GEM/B"]


def test_a_search_seen_before_makes_no_model_call(monkeypatch):
    embed, calls = fake_embed([1, 0, 0, 0, 0, 0, 0, 0])
    monkeypatch.setattr(param, "embed", embed)
    server.search({"q": "almirah"})
    server.search({"q": "almirah"})
    assert len(calls) == 1
    assert server.CACHE.exists()


def test_param_down_gives_a_plain_message_and_cached_searches_still_work(monkeypatch):
    monkeypatch.setattr(param, "embed", fake_embed([1, 0, 0, 0, 0, 0, 0, 0])[0])
    server.search({"q": "almirah"})

    tries = []

    def down(texts, kind="query", **opts):
        tries.append(opts)
        raise urllib.error.URLError("api closed")
    monkeypatch.setattr(param, "embed", down)
    assert server.search({"q": "almirah"})["results"]
    with pytest.raises(server.Closed, match="Param could not be reached") as e:
        server.search({"q": "almirahs"})
    assert e.value.near == ["almirah"]  # the closest stored search, by spelling
    assert tries == [{"retries": 2, "timeout": 15}]  # a seller waits: short timeout, one retry
    with pytest.raises(server.Closed):
        server.search({"q": "another new one"})
    assert len(tries) == 1  # Param is skipped for a while after it failed, so the fallback is instant


def test_one_visitor_cannot_spend_the_key_but_stored_searches_still_answer(monkeypatch):
    embed, calls = fake_embed([1, 0, 0, 0, 0, 0, 0, 0])
    monkeypatch.setattr(param, "embed", embed)
    server.CLIENT.ip = "1.1.1.1"
    for i in range(server.PER_IP[0]):
        server.search({"q": f"almirah {i}"})
    with pytest.raises(server.Busy):
        server.search({"q": "one more"})
    assert len(calls) == server.PER_IP[0]
    assert server.search({"q": "almirah 0"})["results"]  # stored: no call, no limit
    server.CLIENT.ip = "2.2.2.2"
    server.search({"q": "someone else"})  # another visitor is not blocked
    assert len(calls) == server.PER_IP[0] + 1


def test_the_whole_site_has_a_ceiling_too(monkeypatch):
    monkeypatch.setattr(param, "embed", fake_embed([1, 0, 0, 0, 0, 0, 0, 0])[0])
    monkeypatch.setattr(server, "ALL", (3, 3600))
    for i in range(3):
        server.CLIENT.ip = f"10.0.0.{i}"
        server.search({"q": f"item {i}"})
    server.CLIENT.ip = "10.0.0.99"
    with pytest.raises(server.Busy):
        server.search({"q": "item new"})


def test_long_text_and_long_lists_are_capped(monkeypatch):
    embed, calls = fake_embed([1, 0, 0, 0, 0, 0, 0, 0])
    monkeypatch.setattr(param, "embed", embed)
    with pytest.raises(server.Busy):
        server.search({"q": "x" * (server.MAX_Q + 1)})
    assert not calls
    server.search({"q": "chairs, tables, desks, almirahs, lockers, racks, beds and sofas", "k": 10**6})
    assert len(calls) == 1 + server.MAX_PARTS


def test_off_topic_search_is_flagged_weak(monkeypatch):
    monkeypatch.setattr(param, "embed", fake_embed([0, 0, 0, 0, 0.6, 0.8, 0, 0])[0])
    assert server.search({"q": "goat feed"})["best"] == "weak"


def test_band_thresholds():
    assert [server.band(s) for s in (0.80, 0.78, 0.75, 0.72, 0.70)] == ["strong", "strong", "likely", "likely", "weak"]


def test_more_like_this_skips_itself_and_calls_no_model(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("similar() called the model")
    monkeypatch.setattr(param, "embed", boom)
    r = server.similar({"id": 0, "only_open": False})["results"]
    assert "GEM/A" not in [x["bid_no"] for x in r]
    assert r[0]["bid_no"] == "GEM/C"  # the same item, another buyer


def test_every_result_carries_a_verdict_and_links_only_a_pdf_it_has(monkeypatch):
    monkeypatch.setattr(param, "embed", fake_embed([1, 0, 0, 0, 0, 0, 0, 0])[0])
    for x in server.search({"q": "almirah"})["results"]:
        assert x["verdict"] in {"eligible", "eligible_with_exemption", "needs_review", "not_eligible"}
        assert x["pdf"] is None  # the fixture's bids have no PDF on disk


def test_meta_counts_calls_from_the_log():
    param.LOG.write_text("t\tquery\t1\nt\tquery\t1\nt\tdocument\t16\n")
    m = server.meta({})
    assert m["tenders"] == 4 and m["items"] == 4 and m["model"] == param.MODEL
    assert m["states"] == ["Gujarat", "Maharashtra"]
    assert m["calls"] == {"query": 2, "document": 1}


# The HTTP layer

@pytest.fixture
def http():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@pytest.mark.parametrize("path", ["/pdf/../../.env", "/pdf/%2e%2e/%2e%2e/.env", "/pdf/..%2F..%2F.env",
                                  "/../.env", "/../server.py", "/pdf/", "/nothing.js"])
def test_paths_outside_the_served_folders_are_refused(http, path):
    code, body = get(http + path)
    assert code == 404 and b"PARAM_API_KEY" not in body


def test_page_and_scripts_are_served(http):
    for path, needle in (("/", b"ask-form"), ("/?q=steel%20almirah&lang=hi", b"ask-form"), ("/app.js", b"/api/search"),
                         ("/i18n.js", b"I18N"), ("/reasons.js", b"reasonIn")):
        code, body = get(http + path)
        assert code == 200 and needle in body


def test_every_script_and_style_on_the_page_carries_its_own_content_hash(http):
    import hashlib
    import re
    page = get(http + "/")[1].decode()
    refs = re.findall(r'(?:src|href)="/([\w/.-]+\.(?:js|css))(?:\?v=(\w+))?"', page)
    assert len(refs) == 4
    for name, v in refs:
        assert v == hashlib.sha256((server.STATIC / name).read_bytes()).hexdigest()[:10], name


def test_a_closed_api_answers_503_with_stored_searches(http, monkeypatch):
    server.QCACHE["steel almirah"] = np.eye(1, 8, dtype=np.float32)[0]

    def down(texts, kind="query", **opts):
        raise urllib.error.URLError("api closed")
    monkeypatch.setattr(param, "embed", down)
    req = urllib.request.Request(http + "/api/search", data=json.dumps({"q": "steel almira"}).encode(), method="POST")
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req, timeout=10)
    assert e.value.code == 503 and json.loads(e.value.read())["near"] == ["steel almirah"]


def test_api_errors_come_back_as_json(http):
    req = urllib.request.Request(http + "/api/similar", data=b"{}", method="POST")
    try:
        urllib.request.urlopen(req, timeout=10)
    except urllib.error.HTTPError as e:
        assert e.code == 500 and "error" in json.loads(e.read())


def test_can_bid_filter_keeps_only_tenders_the_firm_qualifies_for(monkeypatch):
    monkeypatch.setattr(param, "embed", fake_embed([1, 0, 0, 0, 0, 0, 0, 0])[0])
    assert server.search({"q": "almirah"})["results"]  # the fixture's bids have no parsed terms: "check first"
    assert server.search({"q": "almirah", "can_bid": True})["results"] == []


REASONS_JS = Path(__file__).resolve().parents[1] / "static" / "reasons.js"
REASONS_CHECK = """
const fs = require("fs");
eval(fs.readFileSync(process.argv[1], "utf8") + "\\nglobalThis.R=R;globalThis.NAMES=NAMES;globalThis.REASONS=REASONS;globalThis.reasonIn=reasonIn;globalThis.checkNameIn=checkNameIn;");
const out = {};
for (const lang of Object.keys(R)) out[lang] = {
  names: R[lang].names.length === NAMES.length,
  missing: REASONS.map(([k]) => k).filter((k) => !R[lang][k]),
  lakh: reasonIn(lang, "37 lakh is below the 120 lakh asked, and this bid gives no relaxation that covers this firm."),
  name: checkNameIn(lang, "Past experience"),
  unknown: reasonIn(lang, "A sentence no template knows."),
};
console.log(JSON.stringify({ count: NAMES.length, out }));
"""


@pytest.mark.skipif(not __import__("shutil").which("node"), reason="needs node to run the page's script")
def test_every_page_language_has_every_reason_template():
    import subprocess
    run = subprocess.run(["node", "-e", REASONS_CHECK, str(REASONS_JS)], capture_output=True, text=True, check=True)
    res = json.loads(run.stdout)["out"]
    assert sorted(res) == ["bn", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te"]
    for lang, r in res.items():
        assert r["names"] and r["missing"] == [], lang
        assert "37" in r["lakh"] and "120" in r["lakh"] and "{" not in r["lakh"], lang
        assert r["name"] != "Past experience" and r["unknown"] is None, lang


def test_a_sentence_listing_two_products_is_split_at_the_word_for_and():
    from parts import parts
    assert parts("We supply laboratory glassware and chemicals") == ["We supply laboratory glassware", "chemicals"]
    assert parts("हम खेती के औज़ार और स्प्रेयर बनाते हैं") == ["हम खेती के औज़ार", "स्प्रेयर बनाते हैं"]
    assert parts("ଆମେ ଲ୍ୟାବ କାଚ ସାମଗ୍ରୀ ଓ ରାସାୟନିକ ଯୋଗାଉ") == ["ଆମେ ଲ୍ୟାବ କାଚ ସାମଗ୍ରୀ", "ରାସାୟନିକ ଯୋଗାଉ"]
    assert parts("We make steel almirahs") == []


def test_each_listed_product_gets_its_best_tender_after_the_sentence_top_two(monkeypatch):
    # the sentence leans to almirahs (A, C), then the tumbler (B); its part "desktop computers" points at D
    vec = {"we make almirahs and desktop computers": [0.857, 0, 0, 0.514, 0, 0, 0, 0],
           "we make almirahs": [1, 0, 0, 0, 0, 0, 0, 0], "desktop computers": [0, 0, 0, 1, 0, 0, 0, 0]}
    calls = []

    def embed(texts, kind="query", **opts):
        calls.append(texts)
        return np.array([vec[t] for t in texts], dtype=np.float32)
    monkeypatch.setattr(param, "embed", embed)
    q = "we make almirahs and desktop computers"
    whole = server.ranked(server.VECS @ np.array(vec[q], dtype=np.float32), {}, 4)
    assert [r["bid_no"] for r in whole] == ["GEM/A", "GEM/C", "GEM/B", "GEM/D"]
    res = server.search({"q": q})["results"]
    assert [r["bid_no"] for r in res] == ["GEM/A", "GEM/C", "GEM/D", "GEM/B"]
    assert res[2]["part"] == "desktop computers" and ["desktop computers"] in calls


def test_a_part_the_closed_api_cannot_embed_is_skipped(monkeypatch):
    server.QCACHE["we make almirahs and desktop computers"] = np.eye(1, 8, dtype=np.float32)[0]
    monkeypatch.setattr(param, "embed", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("closed")))
    res = server.search({"q": "we make almirahs and desktop computers"})["results"]
    assert res and all("part" not in r for r in res)


def test_a_bid_with_unread_scanned_pages_is_never_a_plain_can_bid(monkeypatch):
    t = server.TENDERS[0]
    monkeypatch.setattr(server, "evaluate", lambda p, prof, now: {"verdict": "eligible", "checks": []})
    monkeypatch.setattr(server, "PARSED", {t["file"]: {"unread_pages": [5, 6]}})
    c = server.card(0, 0.8, t["vecs"][0], server.DEFAULT_PROFILE, server.datetime.now())
    assert c["verdict"] == "needs_review"
    assert c["checks"][-1]["name"] == "Scanned pages" and "Pages not read: 2." in c["checks"][-1]["reason"]
    monkeypatch.setattr(server, "PARSED", {t["file"]: {"unread_pages": []}})
    assert server.card(0, 0.8, t["vecs"][0], server.DEFAULT_PROFILE, server.datetime.now())["verdict"] == "eligible"
