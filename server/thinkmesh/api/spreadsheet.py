"""Bounded read-only projection of a synthetic xlsx attachment into cell evidence."""
import base64
import hashlib
from io import BytesIO
import json
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from defusedxml.ElementTree import fromstring
from openpyxl import load_workbook

from .store import Problem


def project(encoded):
    """Read static values only and reject archives outside the demo's small limits."""
    try:
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > 128000:
            raise ValueError()
        with ZipFile(BytesIO(raw)) as archive:
            entries = archive.infolist()
            if (len(entries) > 100 or len(set(archive.namelist())) != len(entries)
                    or sum(f.file_size for f in entries) > 2_000_000):
                raise ValueError()
            for entry in entries:
                if (entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                        or entry.flag_bits & 1 or entry.filename.lower().endswith(".bin")):
                    raise ValueError()
                if entry.filename.lower().endswith((".xml", ".rels")):
                    tree = fromstring(archive.read(entry), forbid_dtd=True)
                    if any(n.get("TargetMode") == "External" for n in tree.iter()):
                        raise ValueError()
        book = load_workbook(BytesIO(raw), read_only=True, keep_links=False, data_only=False)
        cells = {}
        try:
            if not 1 <= len(book.worksheets) <= 5:
                raise ValueError()
            for sheet in book.worksheets:
                if (sheet.max_row or 0) > 500 or (sheet.max_column or 0) > 64:
                    raise ValueError()
                for row in sheet.iter_rows(max_row=500, max_col=64):
                    for cell in row:
                        if cell.value is None or cell.data_type == "f":
                            continue
                        address = f"'{sheet.title.replace(chr(39), chr(39)*2)}'!{cell.coordinate}"
                        cells[address] = str(cell.value)
                        if len(cells) > 500:
                            raise ValueError()
        finally:
            book.close()
        if not cells or len(json.dumps(cells, ensure_ascii=False)) > 32000:
            raise ValueError()
        return {"cells": cells, "sha256": hashlib.sha256(raw).hexdigest()}
    except Exception as exc:
        raise Problem("invalid_workbook", 422) from exc
