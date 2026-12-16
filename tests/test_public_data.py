import json
import sys
from hashlib import sha256
from io import BytesIO

import pytest

from data_quality_checks import public_data
from data_quality_checks.public_data import scan_dataset


def test_public_scan_separates_missing_values_and_invalid_numbers(public_air_scan):
    findings = public_air_scan["findings"]

    assert findings["AIR-HOUR-001"]["record_ids"] == []
    assert findings["AIR-MISSING-001"]["record_ids"] == ["r000001"]
    assert findings["AIR-RANGE-001"]["record_ids"] == ["r000003"]


def test_uci_api_scan_checks_the_csv_and_normalizes_missing_values(monkeypatch):
    metadata_url = "https://archive.ics.uci.edu/api/dataset?id=381"
    csv_url = "https://archive.ics.uci.edu/static/public/381/data.csv"
    contents = b"year,month,day,hour,pm2.5\n2010,1,1,0,NaN\n2010,1,1,1,0\n"
    responses = {
        metadata_url: json.dumps({"data": {"data_url": csv_url}}).encode(),
        csv_url: contents,
    }
    requested = []

    def fetch(url, *, timeout):
        requested.append(url)
        return BytesIO(responses[url])

    source = public_data.SOURCES["beijing_pm25"].copy()
    source["api_sha256"] = sha256(contents).hexdigest()
    monkeypatch.setitem(public_data.SOURCES, "beijing_pm25", source)
    monkeypatch.setattr(public_data, "urlopen", fetch)

    scan = public_data.scan_api_dataset("beijing_pm25")

    assert requested == [metadata_url, csv_url]
    assert scan["rows_scanned"] == 2
    assert scan["findings"]["AIR-MISSING-001"]["record_ids"] == ["r000001"]

    source["api_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="checksum changed"):
        public_data.scan_api_dataset("beijing_pm25")


def test_bike_scan_checks_unique_hours_and_reconciles_rentals(tmp_path):
    path = tmp_path / "bike_hourly.csv"
    path.write_text(
        "dteday,hr,casual,registered,cnt\n"
        "2011-01-01,0,3,13,16\n"
        "2011-01-01,0,4,14,17\n"
        "2011-01-01,1,0,0,0\n",
        encoding="utf-8",
    )

    findings = scan_dataset(tmp_path, "bike_hourly")["findings"]

    assert findings["BIKE-HOUR-001"]["record_ids"] == ["r000001", "r000002"]
    assert findings["BIKE-TOTAL-001"]["record_ids"] == ["r000002"]


def test_unexpected_uci_link_stops_before_downloading_csv(monkeypatch):
    requests = []

    def fetch(url, *, timeout):
        requests.append(url)
        return BytesIO(b'{"data":{"data_url":"https://example.invalid/other.csv"}}')

    monkeypatch.setattr(public_data, "urlopen", fetch)
    with pytest.raises(ValueError, match="expected CSV link"):
        public_data.scan_api_dataset("bike_hourly")
    assert requests == ["https://archive.ics.uci.edu/api/dataset?id=275"]


def test_incomplete_rental_counts_are_excluded_from_reconciliation(tmp_path):
    (tmp_path / "bike_hourly.csv").write_text(
        "dteday,hr,casual,registered,cnt\n"
        "2011-01-01,0,NA,5,9\n"
        "2011-01-01,1,3,5,\n"
        "2011-01-01,2,0,5,9\n",
        encoding="utf-8",
    )
    findings = scan_dataset(tmp_path, "bike_hourly")["findings"]
    assert findings["BIKE-TOTAL-001"]["record_ids"] == ["r000003"]


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        ("year,month,day,hour,pm2.5,pm2.5\n", "repeated headers"),
        ("year,month,day,hour,pm2.5\n", "no observations"),
        ("year,month,day,hour,pm2.5\n2010,1,1,1\n", "line 2 has the wrong number"),
        ("year,month,day,hour,pm2.5\n2010,1,1,1,inf\n", "line 2: Expected a finite number"),
    ],
)
def test_local_cli_rejects_bad_input_without_printing_counts(tmp_path, monkeypatch, capsys, contents, message):
    (tmp_path / "beijing_pm25.csv").write_text(contents, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["public_data", "beijing_pm25", "--data-dir", str(tmp_path)])
    with pytest.raises(SystemExit) as error:
        public_data.main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert message in captured.err
    assert captured.out == ""


def test_local_cli_reports_counts_without_dumping_rows(tmp_path, monkeypatch, capsys):
    (tmp_path / "beijing_pm25.csv").write_text(
        "year,month,day,hour,pm2.5\n2010,1,1,0,NA\n2010,1,1,0,0\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["public_data", "beijing_pm25", "--data-dir", str(tmp_path)])
    public_data.main()
    assert capsys.readouterr().out.splitlines() == [
        "Scanned 2 rows from beijing_pm25.",
        "AIR-HOUR-001: 2 affected rows",
        "AIR-MISSING-001: 1 affected rows",
        "AIR-RANGE-001: 0 affected rows",
    ]
