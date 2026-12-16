# CSV data quality checks with pytest

[![Data quality tests](https://github.com/stefan151/data-quality-pytest-tests/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/stefan151/data-quality-pytest-tests/actions/workflows/tests.yml?query=branch%3Amain)

A scanner can find the right number of defects and still flag the wrong orders. The [batch test](tests/test_orders.py) generates 10,000 orders, records which rows it changes and compares those IDs with the scanner’s findings. Two public datasets exercise different rules for hourly observations and rental totals.

## Results

[GitHub Actions run on 16 December 2026](https://github.com/stefan151/data-quality-pytest-tests/actions/runs/49801499028) · **15 tests passed** on both Python 3.10 and 3.12 · **92.8% combined statement and branch coverage** for `data_quality_checks`.

| Input | Rows scanned | Findings |
| --- | ---: | --- |
| Generated orders, seed 42 | 10,000 | Four rows in two duplicate pairs, three blank customer references and three amounts outside the allowed range. All affected IDs matched the injected IDs. |
| [UCI Beijing PM2.5](https://doi.org/10.24432/C5JS49) | 43,824 | 2,067 missing readings, zero negative readings and zero repeated timestamps. |
| [UCI Bike Sharing](https://doi.org/10.24432/C5W894) | 17,379 | Zero repeated timestamps and zero mismatches among complete rental totals. |

The two UCI results come from separate live scans on 16 December 2026. Both files matched their pinned SHA-256 digests. CI uses small local CSVs and simulated HTTP responses so it can run offline.

## Run the tests

From the repository root, activate a Python 3.10 or newer virtual environment and run the following commands.

```sh
python -m pip install -e ".[test]"
python -m pytest -q
python -m pytest -q tests/test_orders.py -k 10000
```

To repeat the [CI checks](.github/workflows/tests.yml) with coverage, run these commands.

```sh
python -m pip check
python -m ruff check .
python -m mypy
python -m coverage run -m pytest
python -m coverage report -m
```

## How the checks work

- **Orders.** [orders.py](src/data_quality_checks/orders.py) generates the CSV, validates its structure and checks the parsed records. An order reference can repeat across records, but each `record_id` must be unique. Amounts of USD 0 and USD 500 are valid. A blank customer reference counts as missing even if it contains spaces.
- **Public datasets.** [public_data.py](src/data_quality_checks/public_data.py) reads the CSV, normalizes timestamps and missing values, then applies the [versioned rules](src/data_quality_checks/requirements.v1.json). A duplicate timestamp flags every row in the group. For bike rentals, the check compares `casual + registered` with `cnt` only when all three counts are present. A missing count and a zero have different meanings.
- **Failure handling.** [Public data tests](tests/test_public_data.py) check malformed rows, repeated headers, non-finite measurements and unexpected download links. A malformed file stops the scan. A valid file with quality issues produces findings.

## Reproduce the public scans

```sh
python -m data_quality_checks.public_data beijing_pm25
python -m data_quality_checks.public_data bike_hourly
```

The scanner checks the URL returned by UCI, verifies the downloaded bytes and processes the data in memory. If the checksum changes, inspect the upstream file before updating the expected digest.

To check a local copy, put `beijing_pm25.csv` or `bike_hourly.csv` in the ignored `reports/public/` folder.

```sh
python -m data_quality_checks.public_data bike_hourly --data-dir reports/public
```

Local mode uses the supplied file without checking it against the UCI digest. The CLI prints counts. For row-level investigation, `scan_dataset` returns the digest and affected record IDs per rule. The scanner holds the selected CSV in memory and checks repeated timestamps. It does not detect gaps in the hourly sequence.
