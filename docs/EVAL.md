# How pack-csv was checked

The expected answers on the example files are ordinary sums, which the unit tests recompute with `Decimal`.

- `examples/packing-clean.csv` has two cartons of WIDGET-A (6+4=10) matching `line_qty` and the invoice, and one carton of WIDGET-B. CI requires a clean report.
- `examples/packing.csv` is built so that WIDGET-A cartons sum to 9 against a line_qty and invoice of 10, WIDGET-B has gross below net, WIDGET-C is packed but not invoiced, and WIDGET-D is invoiced but not packed. CI diffs the full output.
- 5 tests on Python 3.10-3.13.

This is not a test against a live warehouse extract.
