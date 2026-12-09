from __future__ import annotations

import argparse
import json
import sys

from etl.generate import generate, sample_orders, write_jsonl
from etl.promote import build, promote
from etl.scan import format_report, scan_tree
from etl.settings import ROOT, load_config
from etl.transform import run


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m etl", description="Local ETL + promotion (no AWS apply)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    gen = sub.add_parser("generate", help="Write synthetic orders JSONL into the env raw prefix")
    gen.add_argument("--env", default="dev", choices=("dev", "prod"))
    gen.add_argument("--count", type=int, default=12)
    gen.add_argument("--sample", action="store_true", help="Also refresh data/samples/orders.jsonl")

    run_p = sub.add_parser("run", help="Transform raw -> curated for one environment")
    run_p.add_argument("--env", default="dev", choices=("dev", "prod"))

    build_p = sub.add_parser("build", help="Run + package dist/<env> after quality gates")
    build_p.add_argument("--env", default="dev", choices=("dev", "prod"))

    promo = sub.add_parser("promote", help="Promote the ETL script + curated data between envs")
    promo.add_argument("--from", dest="source", default="dev", choices=("dev", "prod"))
    promo.add_argument("--to", dest="target", default="prod", choices=("dev", "prod"))
    promo.add_argument(
        "--apply",
        action="store_true",
        help="Write dist/<target> and the prod lake mock. Default is dry-run (CI-safe).",
    )

    sub.add_parser("scan", help="Fail if secrets or committed .env / tfvars appear")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.cmd == "generate":
        cfg = load_config(args.env)
        path = generate(cfg, count=args.count)
        print(f"wrote {path}")
        if args.sample:
            sample = ROOT / "data" / "samples" / "orders.jsonl"
            write_jsonl(sample, sample_orders(args.count))
            print(f"wrote {sample}")
        return 0
    if args.cmd == "run":
        cfg = load_config(args.env)
        dest, stats = run(cfg)
        print(json.dumps({"curated": str(dest), "accepted": stats.accepted, "rejected": stats.rejected}))
        return 0
    if args.cmd == "build":
        result = build(args.env)
        print(json.dumps(result.manifest, indent=2))
        return 0 if result.passed else 2
    if args.cmd == "promote":
        result = promote(args.source, args.target, apply=bool(args.apply))
        print(json.dumps(result.manifest, indent=2))
        return 0 if result.passed else 2
    if args.cmd == "scan":
        report = scan_tree()
        print(format_report(report))
        return 0 if report.ok else 3
    raise AssertionError(args.cmd)


if __name__ == "__main__":
    sys.exit(main())
