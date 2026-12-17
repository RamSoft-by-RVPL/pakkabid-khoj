"""Where a tender's goods go: the delivery PIN codes in its consignee table, mapped to states.

No model: the PIN's leading digits name the postal circle (India Post), with the few circles that
split inside a range listed by their first three digits.
    .venv/bin/python location.py      # writes data/locations.json {file: {"pins": [...], "states": [...]}}
"""
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pymupdf

ROOT = Path(__file__).parent
OUT = ROOT / "data/locations.json"

THREE = {
    **{p: "Uttarakhand" for p in ("246", "247", "248", "249", "263")},
    "605": "Puducherry", "403": "Goa", "737": "Sikkim", "744": "Andaman & Nicobar", "194": "Ladakh",
    "160": "Chandigarh", "682": "Kerala",
    **{p: "Jharkhand" for p in ("813", "814", "815", "816", "822", "825", "826", "827", "828", "829",
                                "831", "832", "833", "834", "835")},
    "790": "Arunachal Pradesh", "791": "Arunachal Pradesh", "792": "Arunachal Pradesh",
    "793": "Meghalaya", "794": "Meghalaya", "795": "Manipur", "796": "Mizoram",
    "797": "Nagaland", "798": "Nagaland", "799": "Tripura",
}
TWO = {
    "11": "Delhi", "12": "Haryana", "13": "Haryana", "14": "Punjab", "15": "Punjab", "16": "Punjab",
    "17": "Himachal Pradesh", "18": "Jammu & Kashmir", "19": "Jammu & Kashmir",
    **{str(n): "Uttar Pradesh" for n in range(20, 29)},
    **{str(n): "Rajasthan" for n in range(30, 35)},
    **{str(n): "Gujarat" for n in range(36, 40)},
    **{str(n): "Maharashtra" for n in range(40, 45)},
    **{str(n): "Madhya Pradesh" for n in range(45, 49)},
    "49": "Chhattisgarh", "50": "Telangana", "51": "Andhra Pradesh", "52": "Andhra Pradesh",
    "53": "Andhra Pradesh", **{str(n): "Karnataka" for n in range(56, 60)},
    **{str(n): "Tamil Nadu" for n in range(60, 65)}, "67": "Kerala", "68": "Kerala", "69": "Kerala",
    **{str(n): "West Bengal" for n in range(70, 75)}, "75": "Odisha", "76": "Odisha", "77": "Odisha",
    "78": "Assam", **{str(n): "Bihar" for n in range(80, 86)},
}
STATES = sorted(set(THREE.values()) | set(TWO.values()))
PIN = re.compile(r"(?<!\d)([1-8]\d{5})(?!\d)")


def state_of(pin):
    return THREE.get(pin[:3]) or TWO.get(pin[:2])


def pins_of(path):
    try:
        doc = pymupdf.open(path)
    except Exception:
        return []
    text = "\n".join(page.get_text() for page in doc)
    out = []
    for block in re.split(r"Consignees/Reporting Officer", text)[1:]:
        block = re.split(r"Buyer Added|Buyer added|Disclaimer|अस्वीकरण", block)[0]
        out += [p for p in PIN.findall(block) if state_of(p)]
    return sorted(set(out))


def one(path):
    pins = pins_of(path)
    return path.name, {"pins": pins, "states": sorted({state_of(p) for p in pins})}


def main():
    pdfs = sorted((ROOT / "data/gem/gem_live").glob("*.pdf"))
    with ProcessPoolExecutor(8) as ex:
        found = dict(ex.map(one, pdfs, chunksize=32))
    OUT.write_text(json.dumps(found, ensure_ascii=False))
    print(f"{len(found)} bids, {sum(bool(v['states']) for v in found.values())} with a delivery state")


if __name__ == "__main__":
    main()
