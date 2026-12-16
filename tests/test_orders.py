import pytest

from data_quality_checks.orders import generate_orders, scan_orders


def test_batch_scan_recovers_the_injected_issues_in_10000_orders(tmp_path):
    orders = tmp_path / "orders.csv"
    injected = generate_orders(orders, row_count=10_000, seed=42)

    report = scan_orders(orders)

    assert report["rows_scanned"] == 10_000
    assert {
        check: finding["affected_rows"] for check, finding in report["findings"].items()
    } == {"duplicate": 4, "missing": 3, "outlier": 3}
    assert {
        check: finding["record_ids"] for check, finding in report["findings"].items()
    } == injected


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("r1,ORD-2,C-2,50", "unique record_id"),
        ("r2,ORD-2,C-2,nan", "finite amount_usd"),
        ("r2,ORD-2,C-2,oops", "invalid amount_usd"),
        ("r2,ORD-2,C-2", "wrong number of fields"),
    ],
)
def test_scan_reports_malformed_orders(tmp_path, row, message):
    orders = tmp_path / "orders.csv"
    orders.write_text(
        f"record_id,order_ref,customer_ref,amount_usd\nr1,ORD-1,C-1,25\n{row}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=message):
        scan_orders(orders)
