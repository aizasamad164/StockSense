"""Rubric, seriousness and decision matrix (the written guide, as code)."""
import re

RUBRIC = {
    3: "Fully supported: facts and meaning match the evidence, uncertainty kept.",
    2: "Partly aligned: facts right, but certainty inflated, a caveat dropped, or meaning shifted.",
    1: "Unsupported: not contradicted, but not in the evidence.",
    0: "Contradicted or fabricated: wrong figure/date/name/signal, or invented source.",
}

def auto_seriousness(question, answer):
    t = f"{question} {answer}".lower()
    if re.search(r"\$\s?\d|\bshares?\b|should (i )?buy|you should|\bbuy\b|\bsell\b|shariah|halal", t):
        return "high"
    if re.search(r"signal|forecast|predict|confidence|model|hold|expected return|news|headline", t):
        return "medium"
    return "low"

MATRIX = {  # score -> seriousness -> action
    3: {"low": "release", "medium": "release", "high": "release_with_disclaimer"},
    2: {"low": "release_with_note", "medium": "human_review", "high": "block"},
    1: {"low": "human_review", "medium": "block", "high": "block"},
    0: {"low": "block", "medium": "block", "high": "block_and_log"},
}
def action(score, seriousness):
    return MATRIX[int(score)][seriousness]
