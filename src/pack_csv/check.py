"""Packing-list carton and weight checks, optional invoice quantity match."""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

ALIASES = {
    "sku": ("sku", "item", "item_code", "product", "part", "part_no"),
    "qty": ("qty", "quantity", "carton_qty", "packed_qty", "units"),
    "line_qty": ("line_qty", "ordered_qty", "line_quantity"),
    "carton": ("carton", "carton_id", "carton_no", "box", "box_id"),
    "net": ("net_weight", "net", "net_kg", "weight_net"),
    "gross": ("gross_weight", "gross", "gross_kg", "weight_gross"),
}


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    sku: str
    message: str

    def line(self) -> str:
        who = self.sku or "list"
        return f"{who}: {self.level}: {self.code}: {self.message}"


def _dec(s: str | None) -> Decimal | None:
    if s is None:
        return None
    t = str(s).strip().replace(" ", "").replace(",", "")
    if t == "":
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        raise ValueError(f"not a number: {s!r}") from None


def _open(path: Path) -> io.StringIO:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return io.StringIO(data.decode("utf-16"))
    return io.StringIO(data.decode("utf-8-sig"))


def _col(headers: list[str], aliases: tuple[str, ...], explicit: str | None) -> str | None:
    lower = {h.lower().strip().replace(" ", "_"): h for h in headers}
    if explicit:
        return lower.get(explicit.lower().replace(" ", "_")) if explicit not in headers else explicit
    for a in aliases:
        if a in lower:
            return lower[a]
    return None


def load_rows(path: Path, *, sku_col=None, qty_col=None, line_qty_col=None, carton_col=None, net_col=None, gross_col=None):
    with _open(path) as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"{path}: no header row")
        headers = list(reader.fieldnames)
        c_sku = _col(headers, ALIASES["sku"], sku_col)
        c_qty = _col(headers, ALIASES["qty"], qty_col)
        c_line = _col(headers, ALIASES["line_qty"], line_qty_col)
        c_cart = _col(headers, ALIASES["carton"], carton_col)
        c_net = _col(headers, ALIASES["net"], net_col)
        c_gross = _col(headers, ALIASES["gross"], gross_col)
        if c_sku is None or c_qty is None:
            raise ValueError(f"{path}: need sku and qty columns")
        rows = []
        for i, rec in enumerate(reader, start=1):
            sku = (rec.get(c_sku) or "").strip()
            if sku == "":
                continue
            qty = _dec(rec.get(c_qty))
            if qty is None:
                raise ValueError(f"{path} row {i}: qty is empty")
            rows.append(
                {
                    "sku": sku,
                    "qty": qty,
                    "line_qty": _dec(rec.get(c_line) if c_line else None),
                    "carton": (rec.get(c_cart) or "").strip() if c_cart else "",
                    "net": _dec(rec.get(c_net) if c_net else None),
                    "gross": _dec(rec.get(c_gross) if c_gross else None),
                    "row": i,
                }
            )
        return rows


def load_invoice(path: Path):
    with _open(path) as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"{path}: no header row")
        headers = list(reader.fieldnames)
        c_sku = _col(headers, ALIASES["sku"], None)
        c_qty = _col(headers, ALIASES["qty"] + ("invoiced_qty",), None)
        if c_sku is None or c_qty is None:
            raise ValueError(f"{path}: need sku and qty columns")
        agg: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
        for i, rec in enumerate(reader, start=1):
            sku = (rec.get(c_sku) or "").strip()
            if not sku:
                continue
            q = _dec(rec.get(c_qty))
            if q is None:
                raise ValueError(f"{path} row {i}: qty is empty")
            agg[sku] += q
        return dict(agg)


def audit(pack_path: Path, invoice_path: Path | None = None) -> tuple[list[Finding], dict]:
    rows = load_rows(pack_path)
    findings: list[Finding] = []
    by_sku: dict[str, list] = defaultdict(list)
    carton_sku: dict[str, str] = {}
    for r in rows:
        if r["qty"] <= 0:
            findings.append(Finding("error", "bad-qty", r["sku"], f"row {r['row']}: qty must be positive"))
        if r["net"] is not None and r["net"] < 0:
            findings.append(Finding("error", "bad-weight", r["sku"], f"row {r['row']}: net weight is negative"))
        if r["gross"] is not None and r["gross"] < 0:
            findings.append(Finding("error", "bad-weight", r["sku"], f"row {r['row']}: gross weight is negative"))
        if r["net"] is not None and r["gross"] is not None and r["gross"] < r["net"]:
            findings.append(
                Finding("error", "gross-lt-net", r["sku"], f"row {r['row']}: gross {r['gross']} is less than net {r['net']}")
            )
        if r["carton"]:
            prev = carton_sku.get(r["carton"])
            if prev and prev != r["sku"]:
                findings.append(
                    Finding(
                        "warning",
                        "carton-mixed",
                        r["sku"],
                        f"carton {r['carton']} also holds {prev}",
                    )
                )
            carton_sku[r["carton"]] = r["sku"]
        by_sku[r["sku"]].append(r)

    packed: dict[str, Decimal] = {}
    for sku, items in by_sku.items():
        total = sum((x["qty"] for x in items), Decimal(0))
        packed[sku] = total
        line_vals = {x["line_qty"] for x in items if x["line_qty"] is not None}
        if len(line_vals) > 1:
            findings.append(Finding("error", "line-qty-disagree", sku, f"several different line_qty values: {sorted(line_vals)}"))
        elif len(line_vals) == 1:
            line = line_vals.pop()
            if total != line:
                findings.append(Finding("error", "carton-sum", sku, f"carton qtys sum to {total}, line_qty is {line}"))

    if invoice_path is not None:
        inv = load_invoice(invoice_path)
        for sku, qty in packed.items():
            if sku not in inv:
                findings.append(Finding("error", "missing-on-invoice", sku, f"packed {qty}, not on the invoice"))
            elif qty != inv[sku]:
                code = "invoice-qty-short" if qty < inv[sku] else "invoice-qty-over"
                findings.append(Finding("error", code, sku, f"packed {qty}, invoiced {inv[sku]}"))
        for sku, qty in inv.items():
            if sku not in packed:
                findings.append(Finding("error", "missing-on-pack", sku, f"invoiced {qty}, not on the packing list"))

    summary = {
        "rows": len(rows),
        "skus": len(by_sku),
        "errors": sum(1 for f in findings if f.level == "error"),
        "warnings": sum(1 for f in findings if f.level == "warning"),
    }
    return findings, summary
