"""Quote location and qualifier checks (master §11.3), shared by every stage that cites text.

Taken from the Phase 0C claim checks (tools/phase0c/claims.py, kept unchanged as that study's
record). A flag means a rule saw a difference worth a second look, not that the text is wrong.
"""
import re
import unicodedata

QUOTE_EDGES = " \t\r\n.。…\"'“”‘’`「」『』"
PATTERNS = {
    "negation": r"않|못|없|아니|안\s*(?:된|되|돼|됨)|금지|불가|\bnot\b|\bno\b|\bnever\b|n't",
    "modality": r"수\s*있|수\s*도|수\s*없|일\s*수|가능|아마|듯|것\s*같|권장|좋다|좋은|하기도|\bmay\b|\bmight\b|\bcould\b|\bshould\b|\blikely\b",
    "condition": r"라면|이면|으면|하면|되면|다면|려면|이라도|경우|만약|단,|\bif\b|\bunless\b|\bwhen\b",
    "scope": r"일부|대부분|대체로|보통|항상|모든|모두|누구|언제든|반드시|전혀|완전히|최소|최대|이상|이하|이내|미만|초과|거의|기본적으로|\balways\b|\ball\b|\bsome\b|\bmost\b|\bevery\b",
    "temporal": r"\d{4}\s*년|\d+\s*월|부터|까지|이후|이전|현재|기준|\bsince\b|\buntil\b|\bas of\b",
}
COMPILED = {name: re.compile(rx, re.I) for name, rx in PATTERNS.items()}
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
# A number with the unit written right after it: "100명", "200 ms", "초당 50건" keeps "50건".
NUMBER_UNIT = re.compile(r"(\d+(?:[.,]\d+)*)\s*(%|ms|s|초|분|시간|명|건|회|개|MB|GB|KB|MiB|GiB|rps|RPS|qps|원|달러)?")


def _normalized_with_map(text):
    """Collapse whitespace runs and NFC-normalize, keeping each output index's source index."""
    out, index = [], []
    space = False
    for i, ch in enumerate(text):
        for c in unicodedata.normalize("NFC", ch):
            if c.isspace():
                if not space and out:
                    out.append(" ")
                    index.append(i)
                space = True
            else:
                out.append(c)
                index.append(i)
                space = False
    return "".join(out), index


def normalize(text):
    """Return the comparison form of a quote: NFC, single spaces, no surrounding quotes or periods."""
    return _normalized_with_map(text)[0].strip(QUOTE_EDGES)


def locate(quote, text):
    """Find a quote in its source text. Returns (start, end, mode) with mode exact or normalized, or None."""
    if not isinstance(quote, str) or not quote.strip(QUOTE_EDGES):
        return None
    if text.count(quote) == 1:
        start = text.index(quote)
        return start, start + len(quote), "exact"
    needle = normalize(quote)
    haystack, index = _normalized_with_map(text)
    at = haystack.find(needle)
    if at < 0 or haystack.find(needle, at + 1) >= 0:
        return None
    return index[at], index[at + len(needle) - 1] + 1, "normalized"


def contains(quote, text):
    """True when the quote occurs in the text at least once (normalized), even if more than once."""
    if not isinstance(quote, str) or not quote.strip(QUOTE_EDGES):
        return False
    return quote in text or normalize(quote) in _normalized_with_map(text)[0]


def present(text):
    """Return which qualifier categories a text contains."""
    found = {name for name, rx in COMPILED.items() if rx.search(text or "")}
    if NUMBER.search(text or ""):
        found.add("number")
    return found


def numbers_with_units(text):
    """The set of number strings with their unit (if written right after) in the text."""
    return {(m.group(1).replace(",", ""), m.group(2) or "") for m in NUMBER_UNIT.finditer(text or "")}


def semantic_flags(source, rewritten, only=None):
    """Flag qualifiers in the source that the rewritten text dropped, and numbers or units that changed.

    only limits the categories checked.
    """
    flags = []
    source_has, rewritten_has = present(source), present(rewritten)
    for name in COMPILED:
        if (only is None or name in only) and name in source_has and name not in rewritten_has:
            flags.append(f"{name.upper()}_DROPPED")
    if only is None or "number" in only:
        before, after = numbers_with_units(source), numbers_with_units(rewritten)
        if {n for n, _ in before} - {n for n, _ in after}:
            flags.append("NUMBER_CHANGED")
        elif any(u and (n, u) not in after and any(n == m and v and v != u for m, v in after) for n, u in before):
            flags.append("UNIT_CHANGED")
    return flags
