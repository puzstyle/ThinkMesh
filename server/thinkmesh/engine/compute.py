"""Reproducible table computations the server runs for the models (DETERMINISTIC_COMPUTATION).

A reviewer that wants a number from an attached table asks for it as a data check instead of
working it out; the server computes it from the parsed table and records the rows it used.

    {"file": "load.csv", "op": "max", "column": "평균_응답_ms",
     "rows": [], "where": [{"column": "동시_사용자", "cmp": "ge", "value": "100"}]}

op: value (exactly one row), list, count, sum, mean, min, max. rows: row references to use (empty:
all rows), where: conditions that every used row meets.
"""
import re

OPS = ("value", "list", "count", "sum", "mean", "min", "max")
CMPS = ("eq", "ne", "gt", "ge", "lt", "le")
NUMBER = re.compile(r"^-?\d+(?:\.\d+)?$")
LIST_CAP = 50


def number(text):
    t = (text or "").replace(",", "").strip()
    return float(t) if NUMBER.match(t) else None


def _matches(values, cond):
    have = values.get(cond["column"])
    if have is None:
        raise KeyError(cond["column"])
    want = cond["value"]
    a, b = number(have), number(want)
    if cond["cmp"] in ("eq", "ne"):
        same = (a == b) if a is not None and b is not None else have.strip() == want.strip()
        return same if cond["cmp"] == "eq" else not same
    if a is None or b is None:
        raise ValueError(f"{cond['column']} compares non-numbers")
    return {"gt": a > b, "ge": a >= b, "lt": a < b, "le": a <= b}[cond["cmp"]]


def describe(spec):
    """Render the calculation and its row filters as an evidence key."""
    where = " AND ".join(f"{c['column']} {c['cmp']} {c['value']}" for c in spec.get("where", []))
    rows = ",".join(spec.get("rows", [])) or "all rows"
    return f"{spec['op']}({spec['file']}.{spec['column']}; {rows}{'; ' + where if where else ''})"


def compute(tables, spec):
    """Run one data check against the bundle's tables. Never raises for a bad spec; reports it."""
    table = tables.get(spec.get("file"))
    if table is not None and spec.get("rows"):
        refs = (f"{table.name}:{ref}" if re.fullmatch(r"R[1-9][0-9]*", ref) else ref for ref in spec["rows"])
        spec = dict(spec, rows=list(dict.fromkeys(refs)))
    out = {"spec": spec, "expr": describe(spec), "ok": False, "value": None, "rows_used": [], "error": None}
    if table is None:
        out["error"] = f"no table named {spec.get('file')!r}"
        return out
    if spec.get("op") not in OPS:
        out["error"] = f"unknown op {spec.get('op')!r}"
        return out
    column = spec.get("column", "")
    if column not in table.columns:
        out["error"] = f"column {column!r} not in {table.name} (columns: {', '.join(table.columns)})"
        return out
    wanted = set(spec.get("rows") or [])
    unknown = wanted - {r["ref"] for r in table.rows}
    if unknown:
        out["error"] = f"unknown rows {sorted(unknown)}"
        return out
    try:
        used = [r for r in table.rows if (not wanted or r["ref"] in wanted)
                and all(_matches(r["values"], c) for c in spec.get("where", []))]
    except KeyError as exc:
        out["error"] = f"condition column {exc.args[0]!r} not in {table.name}"
        return out
    except ValueError as exc:
        out["error"] = str(exc)
        return out
    out["rows_used"] = [r["ref"] for r in used]
    cells = [r["values"][column] for r in used]
    op = spec["op"]
    if op == "value":
        if len(used) != 1:
            out["error"] = f"value needs exactly one row, {len(used)} matched"
            return out
        out.update(ok=True, value=cells[0])
        return out
    if op == "list":
        out.update(ok=True, value=cells[:LIST_CAP])
        if len(cells) > LIST_CAP:
            out["error"] = f"list capped at {LIST_CAP} of {len(cells)}"
        return out
    if op == "count":
        out.update(ok=True, value=len(used))
        return out
    nums = [number(c) for c in cells]
    if not used:
        out["error"] = "no row matched"
        return out
    if any(n is None for n in nums):
        bad = [r["ref"] for r, n in zip(used, nums) if n is None]
        out["error"] = f"non-numeric cells in {column}: {bad[:10]}"
        return out
    value = {"sum": sum(nums), "mean": sum(nums) / len(nums), "min": min(nums), "max": max(nums)}[op]
    out.update(ok=True, value=round(value, 6))
    return out
