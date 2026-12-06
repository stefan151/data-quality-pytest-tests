# Data Quality Pytest Tests

Check CSV data for duplicate order references or hours, missing readings, out-of-range amounts, and rental totals that do not add up. The tests use small fixtures and a repeatable 10,000-row orders file. They run locally with Python and pytest.

## Run the tests

Use Python 3.10 or newer in a virtual environment.

```text
python -m pip install -e ".[test]"
python -m pytest
```

`tests/` contains the pytest suite. The root `conftest.py` holds the sample air-quality fixture.

## Scan a public dataset

```text
python -m data_quality_checks.public_data beijing_pm25
python -m data_quality_checks.public_data bike_hourly
```

These commands fetch the CSV through UCI, check the file's checksum, and print the finding counts. Use `--data-dir reports/public` to scan CSVs already in that folder. Pytest uses local fixtures and a fake HTTP response for the API check.

Rules live in [`requirements.v1.json`](src/data_quality_checks/requirements.v1.json). The [LLM evaluation repo](https://github.com/stefan151/llm-evaluation-tests) uses the scanner to build model inputs.
