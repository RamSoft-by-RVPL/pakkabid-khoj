"""A seller often lists several products in one sentence: "we supply laboratory glassware and chemicals".
Param then matches the strongest word (here "laboratory", so Lab Furniture comes first). We split the
sentence at the word for "and" (or a comma) in each language and search each part too, blended with the
whole sentence so it keeps its context. The whole sentence still decides the first KEEP results; each
part's best match comes next, if it is not there already. No model here: plain string splitting and
vector arithmetic on Param's own vectors. Chosen on the two test sets; see eval/results-extra.md.
"""
import re

import numpy as np

AND = re.compile(r"\s*(?:,|&|\band\b|\baur\b|\bor\b|और|तथा|आणि|અને|আর|এবং|\bও\b|மற்றும்|మరియు|ಮತ್ತು|ਅਤੇ|\bଓ\b|ଏବଂ)\s*")
KEEP = 2
WEIGHT = 2.0  # the whole sentence counts twice against the part


def parts(q):
    """The pieces of a sentence that lists several things, or [] when it lists one."""
    ps = [p.strip() for p in AND.split(q) if len(p.strip()) >= 3]
    return ps if len(ps) > 1 else []


def blend(qv, pv):
    v = WEIGHT * qv + pv
    return v / np.linalg.norm(v)


def rank_items(vecs, qv, part_vecs, depth=400):
    """Item order for the evaluations, the same rule the server applies to tenders."""
    order = list(np.argsort(-(vecs @ qv))[:depth])
    top = order[:KEEP]
    for pv in part_vecs:
        best = int(np.argmax(vecs @ blend(qv, pv)))
        if best not in top:
            top.append(best)
    return np.array(top + [i for i in order if i not in top])
