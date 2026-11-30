> **Need to check a packing list against itself, and against an invoice, before the goods go out? Start here.**
> pack-csv adds up carton quantities per SKU, compares them with a `line_qty` column when one is present, flags a gross weight below net, and can match packed quantities to an invoice CSV.

<div align="center">

# pack-csv

**Do the cartons, weights and invoice quantities agree?**

[![CI](https://github.com/purkat0301-sys/pack-csv/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/pack-csv/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)

<img src="docs/messy.svg" alt="pack-csv reporting a carton total that does not match line_qty, a gross weight below net, and invoice quantity mismatches" width="900">

<sub>Real output on the fictional files in <a href="examples">examples/</a>. Made with <a href="https://github.com/purkat0301-sys/readme-shots">readme-shots</a>.</sub>

</div>

---

## Why

A packing list often has one row per carton. The line quantity can still be wrong, a carton can list a gross weight below the net, or the invoice can be for a different count. pack-csv is a local check on those CSVs. For purchase-order, receipt and invoice together, see [threeway-csv](https://github.com/purkat0301-sys/threeway-csv).

## Quick start

```bash
pip install git+https://github.com/purkat0301-sys/pack-csv

pack-csv packing.csv
pack-csv packing.csv --invoice invoice.csv
```

Default columns (with aliases): `sku`, `qty` (the quantity on this row), optional `line_qty`, `carton_id`, `net_weight`, `gross_weight`.

## What it checks

| Code | Meaning |
|---|---|
| `carton-sum` | The packed `qty` values for a SKU do not add up to that SKU's `line_qty` |
| `line-qty-disagree` | The same SKU has more than one distinct `line_qty` |
| `gross-lt-net` | A row's gross weight is below its net weight |
| `bad-qty`, `bad-weight` | Non-positive qty, or a negative weight |
| `carton-mixed` | Warning: the same carton id also holds another SKU |
| `invoice-qty-short` / `invoice-qty-over` | Packed total differs from the invoice (with `--invoice`) |
| `missing-on-invoice`, `missing-on-pack` | A SKU is on only one of the two files |

Exit codes: `0` clean, `1` errors (or warnings with `--strict`), `2` usage or read error.

## Use it in CI

```yaml
- run: pip install git+https://github.com/purkat0301-sys/pack-csv
- run: pack-csv packing.csv --invoice invoice.csv
```

## Limitations

- There is no unit conversion (kg vs lb) in 0.1.0; weights are compared as written.
- Split lines that should not be netted across the same SKU need a later line-number key, as in threeway-csv.
- Tested on made-up files, not on a live warehouse extract.

## Compared with other options

ERP packing-list screens do this inside their own ledgers. A GitHub search on 2026-12-01 found one 0-star Node matcher; pack-csv is a zero-dependency Python CLI that also checks carton totals and weights.

## Develop

```bash
python -m pip install -r requirements-dev.txt -e .
python -m pytest
```

Dependencies are pinned in `requirements-dev.txt`, and the workflow actions are pinned to commit SHAs. Plan: [ROADMAP.md](ROADMAP.md). Changes: [CHANGELOG.md](CHANGELOG.md). How it was checked: [docs/EVAL.md](docs/EVAL.md).

## License

MIT, see [LICENSE](LICENSE).
