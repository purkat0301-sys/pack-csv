from decimal import Decimal
from pathlib import Path
from pack_csv.check import audit

EX = Path(__file__).resolve().parents[1] / "examples"


def codes(findings):
    return {f.code for f in findings}


def test_clean_and_invoice():
    findings, summary = audit(EX / "packing-clean.csv", EX / "invoice-clean.csv")
    assert findings == []
    assert summary["skus"] == 2


def test_messy():
    findings, _ = audit(EX / "packing.csv", EX / "invoice.csv")
    c = codes(findings)
    assert "carton-sum" in c
    assert "gross-lt-net" in c
    assert "invoice-qty-short" in c or "invoice-qty-over" in c
    assert "missing-on-invoice" in c or "missing-on-pack" in c
