"""Tests for static GitHub Pages build generation."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from app.services.data_service import data_service
from build_static import build_site


def test_build_site_generates_static_dashboard_and_assets(monkeypatch, tmp_path: Path):
    customers = pd.DataFrame(
        {
            "customer_id": ["c1", "c2", "c3", "c4"],
            "customer_unique_id": ["u1", "u2", "u3", "u1"],
        }
    )
    orders = pd.DataFrame(
        {
            "order_id": ["o1", "o2", "o3", "o4"],
            "customer_id": ["c1", "c2", "c3", "c4"],
            "order_status": ["delivered", "delivered", "delivered", "delivered"],
            "order_purchase_timestamp": pd.to_datetime(
                ["2018-01-01", "2018-04-01", "2018-08-01", "2018-09-01"]
            ),
        }
    )
    payments = pd.DataFrame(
        {
            "order_id": ["o1", "o2", "o3", "o4"],
            "payment_type": ["credit_card", "boleto", "credit_card", "voucher"],
            "payment_value": [120.0, 250.0, 90.0, 310.0],
        }
    )

    monkeypatch.setattr(data_service, "_features", None)
    monkeypatch.setattr(data_service, "_as_of_date", None)
    monkeypatch.setattr(data_service, "load_raw_data", lambda: (customers, orders, payments))

    out_dir = tmp_path / "dist"
    build_site(out_dir)

    expected_files = [
        "index.html",
        ".nojekyll",
        "static/css/app.css",
        "static/js/dashboard.js",
        "api/summary.json",
        "api/churn_by_rfm.json",
        "api/recency_hist.json",
        "api/risk_summary.json",
        "api/top_risk.json",
        "export/top_risk.csv",
        "export/customers.csv",
    ]
    for rel_path in expected_files:
        file_path = out_dir / rel_path
        assert file_path.is_file(), f"Missing {rel_path}"

    summary = json.loads((out_dir / "api/summary.json").read_text(encoding="utf-8"))
    assert summary["total_customers"] == 3

    index_html = (out_dir / "index.html").read_text(encoding="utf-8")
    assert "static/js/dashboard.js" in index_html
    assert "api/churn_by_rfm.json" in index_html
    assert "'/api/" not in index_html
    assert '"/export/' not in index_html
