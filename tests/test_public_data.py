import json
from hashlib import sha256
from io import BytesIO

import pytest

from data_quality_checks import public_data
from data_quality_checks.public_data import scan_dataset


@pytest.fixture
def public_air_scan(tmp_path):
    path = tmp_path / "beijing_pm25.csv"
    path.write_text(
        "No,year,month,day,hour,pm2.5\n"
        "1,2010,1,1,0,NA\n"
        "2,2010,1,1,1,0\n"
        "3,2010,1,1,2,-1\n",
        encoding="utf-8",
    )
    return scan_dataset(tmp_path, "beijing_pm25")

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

    source = {**public_data.SOURCES["beijing_pm25"], "api_sha256": sha256(contents).hexdigest()}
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
