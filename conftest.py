import pytest

from data_quality_checks.public_data import scan_dataset


@pytest.fixture
def public_air_scan(tmp_path):
    """Scan a small file with a missing reading, a valid zero, and a negative reading."""
    path = tmp_path / "beijing_pm25.csv"
    path.write_text(
        "No,year,month,day,hour,pm2.5\n"
        "1,2010,1,1,0,NA\n"
        "2,2010,1,1,1,0\n"
        "3,2010,1,1,2,-1\n",
        encoding="utf-8",
    )
    return scan_dataset(tmp_path, "beijing_pm25")
