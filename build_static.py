"""Static site generator for publishing ChurnLens on GitHub Pages."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from app import create_app


ROOT_DIR = Path(__file__).resolve().parent
STATIC_ROUTES: tuple[tuple[str, str, bool], ...] = (
    ("/", "index.html", False),
    ("/api/summary.json", "api/summary.json", True),
    ("/api/churn_by_rfm.json", "api/churn_by_rfm.json", True),
    ("/api/recency_hist.json", "api/recency_hist.json", True),
    ("/api/risk_summary.json", "api/risk_summary.json", True),
    ("/api/top_risk.json", "api/top_risk.json", True),
    ("/export/top_risk.csv", "export/top_risk.csv", False),
    ("/export/customers.csv", "export/customers.csv", False),
)


def build_site(output_dir: Path, cname: str | None = None) -> None:
    """Render static HTML, JSON, CSV, and assets into ``output_dir``."""
    output_dir = output_dir.resolve()
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    static_src = ROOT_DIR / "static"
    static_dst = output_dir / "static"
    if not static_src.is_dir():
        raise FileNotFoundError(f"Static directory not found: {static_src}")
    shutil.copytree(static_src, static_dst)

    app = create_app()
    written_files: list[Path] = []

    with app.test_client() as client:
        for route, rel_target, is_json in STATIC_ROUTES:
            response = client.get(route)
            if response.status_code != 200:
                raise RuntimeError(f"Route {route} returned HTTP {response.status_code}")

            payload = response.get_data(as_text=True)
            if is_json:
                json.loads(payload)

            target_path = output_dir / rel_target
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(payload, encoding="utf-8")
            written_files.append(target_path)

    for target_path in written_files:
        if not target_path.is_file() or target_path.stat().st_size == 0:
            raise RuntimeError(f"Generated file is empty or missing: {target_path}")

    for asset_rel in ("index.html", "static/js/dashboard.js"):
        content = (output_dir / asset_rel).read_text(encoding="utf-8")
        for forbidden in ("'/api/", '"/api/', '"/export/', "'/export/"):
            if forbidden in content:
                raise RuntimeError(f"Found absolute path {forbidden} in {asset_rel}")

    (output_dir / ".nojekyll").write_text("", encoding="utf-8")
    if cname and cname.strip():
        (output_dir / "CNAME").write_text(f"{cname.strip()}\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static ChurnLens site.")
    parser.add_argument("--output", type=Path, default=ROOT_DIR / "dist", help="Output directory")
    parser.add_argument("--cname", type=str, default=None, help="Optional custom domain for CNAME")
    args = parser.parse_args()
    build_site(args.output, cname=args.cname)
    print(f"Static site built at {args.output.resolve()}")


if __name__ == "__main__":
    main()
