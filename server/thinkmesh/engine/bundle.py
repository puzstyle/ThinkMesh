"""The fixed input of one run: the planning draft, the user's requirements and decisions, attachments.

Every reviewer gets the same bundle. Each piece of it is a segment with a location reference that
the models cite and the server checks:

    draft:L3            line 3 of the planning draft
    R2, UD1             a user requirement / a user decision from the registry
    design.md:L12       line 12 of a text attachment
    load.csv:R4         data row 4 of a table (the header row is not counted)
    spec.pdf:p2:L5      line 5 of page 2 of a PDF's extracted text

Nothing is cut silently: a file that cannot be read, an unsupported kind, or lines beyond a cap are
listed in the manifest with the reason, and the rendered bundle says so to the models.
"""
import csv
import hashlib
import io
import json
import secrets
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .quotes import contains
from .registry import Registry

TEXT_KINDS = {".md": "markdown", ".txt": "text", ".log": "text", ".json": "json", ".yaml": "text", ".yml": "text"}
TABLE_KINDS = {".csv": ",", ".tsv": "\t"}
IMAGE_KINDS = {".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif"}
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_LINES = 20_000
MAX_ROWS = 5_000
PDF_TIMEOUT_S = 60


class BundleError(ValueError):
    """The case cannot become a bundle (missing draft, unsafe path, header too large to split)."""


@dataclass
class Segment:
    ref: str
    source: str
    text: str


@dataclass
class Source:
    name: str
    role: str  # draft | attachment
    kind: str  # markdown, text, json, csv, tsv, pdf, image, unknown
    sha256: str
    size: int
    status: str = "ok"  # ok | partial | read_failed | omitted
    parser: str = ""
    segments: List[Segment] = field(default_factory=list)
    omitted: List[dict] = field(default_factory=list)
    columns: List[str] = field(default_factory=list)
    rows: List[dict] = field(default_factory=list)  # tables only: {"ref", "values": {column: text}}

    def manifest(self):
        return {"name": self.name, "role": self.role, "kind": self.kind, "sha256": self.sha256, "size": self.size,
                "status": self.status, "parser": self.parser, "segments": len(self.segments),
                "omitted": self.omitted, **({"columns": self.columns, "rows": len(self.rows)} if self.columns else {})}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _decode(data):
    for encoding in ("utf-8-sig", "cp949"):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return None, None


def _line_segments(source, text, prefix, max_lines=MAX_LINES):
    """One segment per non-blank line; numbering keeps blank lines so references match an editor."""
    lines = text.splitlines()
    for n, line in enumerate(lines[:max_lines], 1):
        if line.strip():
            source.segments.append(Segment(f"{prefix}:L{n}", source.name, line))
    if len(lines) > max_lines:
        source.status = "partial"
        source.omitted.append({"range": f"L{max_lines + 1}-L{len(lines)}", "reason": f"line cap {max_lines}"})


def _table(source, text, delimiter):
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [r for r in reader if any(cell.strip() for cell in r)]
    if not rows:
        source.status, source.omitted = "read_failed", [{"range": "all", "reason": "empty table"}]
        return
    header = [h.strip() for h in rows[0]]
    if len(set(header)) != len(header) or not all(header):
        source.status = "read_failed"
        source.omitted.append({"range": "all", "reason": "header needs distinct non-empty column names"})
        return
    source.columns = header
    for n, row in enumerate(rows[1:MAX_ROWS + 1], 1):
        ref = f"{source.name}:R{n}"
        values = {h: (row[i].strip() if i < len(row) else "") for i, h in enumerate(header)}
        if len(row) != len(header):
            source.status = "partial"
            source.omitted.append({"range": f"R{n}", "reason": f"{len(row)} cells for {len(header)} columns"})
        source.rows.append({"ref": ref, "values": values})
        source.segments.append(Segment(ref, source.name, " | ".join(f"{h}={v}" for h, v in values.items())))
    if len(rows) - 1 > MAX_ROWS:
        source.status = "partial"
        source.omitted.append({"range": f"R{MAX_ROWS + 1}-R{len(rows) - 1}", "reason": f"row cap {MAX_ROWS}"})


def pdftotext_pages(path):
    """Extract PDF text page by page with poppler's pdftotext (no shell). Returns pages or raises."""
    binary = shutil.which("pdftotext")
    if not binary:
        raise OSError("pdftotext not installed")
    out = subprocess.run([binary, "-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True,
                         timeout=PDF_TIMEOUT_S, check=True, stdin=subprocess.DEVNULL)
    pages = out.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages


def load_source(path, name, role="attachment", pdf_pages: Callable = pdftotext_pages):
    data = Path(path).read_bytes()
    suffix = Path(name).suffix.lower()
    source = Source(name=name, role=role, kind="unknown", sha256=_sha(data), size=len(data))
    if len(data) > MAX_FILE_BYTES:
        source.status = "omitted"
        source.omitted.append({"range": "all", "reason": f"file larger than {MAX_FILE_BYTES} bytes"})
        return source
    if suffix in IMAGE_KINDS:
        source.kind, source.status = "image", "omitted"
        source.omitted.append({"range": "all", "reason": "image delivery is outside this engine version"})
        return source
    if suffix == ".pdf":
        source.kind, source.parser = "pdf", "pdftotext -layout"
        try:
            pages = pdf_pages(path)
        except (OSError, subprocess.SubprocessError) as exc:
            source.status = "read_failed"
            source.omitted.append({"range": "all", "reason": f"pdf text extraction failed: {type(exc).__name__}"})
            return source
        for p, page in enumerate(pages, 1):
            _line_segments(source, page, f"{name}:p{p}")
        if not source.segments:
            source.status = "read_failed"
            source.omitted.append({"range": "all", "reason": "no extractable text (scanned PDF needs OCR)"})
        return source
    text, encoding = _decode(data)
    if text is None:
        source.status = "read_failed"
        source.omitted.append({"range": "all", "reason": "not UTF-8 or CP949 text"})
        return source
    if suffix in TABLE_KINDS:
        source.kind, source.parser = suffix[1:], f"csv ({encoding})"
        _table(source, text, TABLE_KINDS[suffix])
    elif suffix in TEXT_KINDS or role == "draft":
        source.kind, source.parser = TEXT_KINDS.get(suffix, "text"), f"lines ({encoding})"
        if source.kind == "json":
            try:
                text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
                source.parser = f"json pretty-print ({encoding})"
            except ValueError:
                source.parser = f"lines, invalid JSON kept as text ({encoding})"
        _line_segments(source, text, "draft" if role == "draft" else name)
    else:
        source.status = "omitted"
        source.omitted.append({"range": "all", "reason": f"unsupported file type {suffix or '(none)'}"})
    return source


@dataclass
class Bundle:
    case_id: str
    draft: Source
    attachments: List[Source]
    registry: Registry
    options: dict = field(default_factory=dict)

    def __post_init__(self):
        self.by_ref: Dict[str, Segment] = {}
        for source in [self.draft, *self.attachments]:
            for seg in source.segments:
                self.by_ref[seg.ref] = seg
        self.tables = {s.name: s for s in self.attachments if s.columns}

    @property
    def draft_text(self):
        return "\n".join(seg.text for seg in self.draft.segments)

    def source_of(self, ref):
        seg = self.by_ref.get(ref)
        return seg.source if seg else None

    def check_ref(self, ref, quote):
        """Status of one citation: ok, quote_mismatch, unknown_ref (registry ids are checked by text)."""
        entry = self.registry.get(ref)
        if entry is not None:
            text = entry["text"]
        elif ref in self.by_ref:
            text = self.by_ref[ref].text
        else:
            return "unknown_ref"
        if not quote.strip():
            return "ok"
        return "ok" if contains(quote, text) else "quote_mismatch"

    def manifest(self):
        body = {"case": self.case_id, "draft": self.draft.manifest(),
                "attachments": [s.manifest() for s in self.attachments],
                "registry_sha256": self.registry.sha256, "options": self.options}
        body["bundle_sha256"] = _sha(json.dumps(body, ensure_ascii=False, sort_keys=True).encode())
        return body

    def coverage_problems(self):
        """Human-readable list of what the models will not see in full."""
        out = []
        for s in [self.draft, *self.attachments]:
            for o in s.omitted:
                out.append(f"{s.name} {o['range']}: {o['reason']} ({s.status})")
        return out

    # Rendering ------------------------------------------------------------------------------

    def header(self):
        """Draft, registry and what was not delivered: the part every prompt of the run shares."""
        lines = ["<draft>", *(f"[{seg.ref}] {seg.text}" for seg in self.draft.segments), "</draft>"]
        lines += ["", "<user_requirements>", *self.registry.lines("requirement"), "</user_requirements>",
                  "", "<user_decisions>", *self.registry.lines("decision"), "</user_decisions>"]
        problems = self.coverage_problems()
        if problems:
            lines += ["", "<not_delivered>", *(f"- {p}" for p in problems), "</not_delivered>"]
        return "\n".join(lines)

    @staticmethod
    def _open(source, part_note=""):
        cols = f' columns="{", ".join(source.columns)}"' if source.columns else ""
        return f'<attachment name="{source.name}" kind="{source.kind}" status="{source.status}"{cols}{part_note}>'

    def render_parts(self, max_chars, reserve=0):
        """Split the bundle into parts of at most max_chars - reserve characters each.

        The header (draft, registry, coverage notes) goes into every part; attachment segments are packed
        in order and never cut. Each part ends with its own BUNDLE_END marker. Returns a list of dicts:
        {"text", "marker", "refs": [segment refs in the part], "index", "count"}.
        """
        header = self.header()
        budget = max_chars - reserve
        base = len(header) + 64  # the BUNDLE_END line and blank lines
        if base > budget:
            raise BundleError(f"draft and registry alone ({len(header)} chars) exceed the per-call limit {budget}")
        parts, blocks, refs, used = [], [], [], base
        for source in self.attachments:
            if not source.segments:
                continue
            overhead = len(self._open(source)) + len("</attachment>") + 32  # room for the part="i/n" note
            lines = []
            for seg in source.segments:
                line = f"[{seg.ref}] {seg.text}"
                cost = len(line) + 1
                if base + overhead + cost > budget:
                    raise BundleError(f"segment {seg.ref} alone exceeds the per-call limit {budget}")
                extra = cost + (0 if lines else overhead)
                if used + extra > budget:
                    if lines:
                        blocks.append((source, lines))
                    parts.append((blocks, refs))
                    blocks, refs, lines, used = [], [], [], base
                    extra = cost + overhead
                lines.append(line)
                refs.append(seg.ref)
                used += extra
            if lines:
                blocks.append((source, lines))
        parts.append((blocks, refs))
        out = []
        for index, (blocks, part_refs) in enumerate(parts, 1):
            marker = f"BUNDLE_END {secrets.token_hex(8)}"
            note = f' part="{index}/{len(parts)}"' if len(parts) > 1 else ""
            body = [header]
            for source, lines in blocks:
                body += ["", self._open(source, note), *lines, "</attachment>"]
            body += ["", marker]
            out.append({"text": "\n".join(body), "marker": marker.split()[1], "refs": part_refs,
                        "index": index, "count": len(parts)})
        return out


def safe_name(name):
    """Attachment names stay plain relative file names inside the case directory."""
    p = Path(name)
    if p.is_absolute() or ".." in p.parts or not name.strip():
        raise BundleError(f"unsafe attachment path {name!r}")
    return p


def load_case(case_dir, pdf_pages: Optional[Callable] = None):
    """Load case.json and its files into a Bundle (see evaluation/phase1/README.md for the format)."""
    case_dir = Path(case_dir)
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    pdf = pdf_pages or pdftotext_pages
    draft_path = case_dir / safe_name(case["draft"])
    if not draft_path.is_file():
        raise BundleError("the planning draft is missing")
    draft = load_source(draft_path, "draft", role="draft", pdf_pages=pdf)
    if draft.status != "ok" or not draft.segments:
        raise BundleError(f"the planning draft could not be read in full ({draft.status})")
    attachments = []
    for rel in case.get("files", []):
        path = case_dir / safe_name(rel)
        name = Path(rel).name
        if any(a.name == name for a in attachments):
            raise BundleError(f"two attachments share the name {name}")
        if not path.is_file():
            missing = Source(name=name, role="attachment", kind="unknown", sha256="", size=0, status="read_failed")
            missing.omitted.append({"range": "all", "reason": "file missing"})
            attachments.append(missing)
            continue
        attachments.append(load_source(path, name, pdf_pages=pdf))
    registry = Registry(case.get("requirements", []), case.get("decisions", []))
    return Bundle(case_id=case["id"], draft=draft, attachments=attachments, registry=registry,
                  options=case.get("options", {}))
