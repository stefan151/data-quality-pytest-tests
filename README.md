# LLM QA Evals

Use pytest to check a data-quality scanner and measure how a model handles the alerts it produces. A live test sends an alert to the workflow and grades the reply against the expected severity, evidence, and rule citation. [Model workflow](https://github.com/stefan151/llm-alert-workflow)

## Run the tests

Use Python 3.10 or newer in a virtual environment. Installing this project also installs the workflow version pinned in `pyproject.toml`.

```text
python -m pip install -e .
python -m pytest
```

The default suite runs offline. To ask a real model about the Beijing PM2.5 alerts, start your model server and run the following command. The data comes from UCI.

```text
python -m pytest -m live --dataset beijing_pm25
```

In PyCharm, choose the project's virtual environment and click Run next to the test in `evals/test_live.py`. With no dataset option, it uses your public scan report if present and the bundled alerts otherwise. [Live setup and flags](docs/running.md#live-evals)

## Add an eval

Add the alert and its expected answer to [`cases/alerts.json`](cases/alerts.json). [`conftest.py`](conftest.py) loads the cases. [`grading.py`](src/llm_data_quality_evals/grading.py) checks the returned result.

See a real run and the cases Qwen missed in the [eval report](docs/eval-report.md).
