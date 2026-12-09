from __future__ import annotations

from dataclasses import dataclass, field

from etl.settings import EnvConfig
from etl.transform import TransformStats


@dataclass
class GateResult:
    passed: bool
    environment: str
    accepted: int
    rejected: int
    reject_rate: float
    missing_columns: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "environment": self.environment,
            "accepted": self.accepted,
            "rejected": self.rejected,
            "reject_rate": self.reject_rate,
            "missing_columns": self.missing_columns,
            "reasons": self.reasons,
        }


def evaluate(
    rows: list[dict[str, object]],
    stats: TransformStats,
    config: EnvConfig,
) -> GateResult:
    reasons: list[str] = []
    missing: list[str] = []
    if stats.accepted < config.min_rows:
        reasons.append(f"accepted {stats.accepted} < min_rows {config.min_rows}")
    if stats.reject_rate > config.max_reject_rate:
        reasons.append(
            f"reject_rate {stats.reject_rate:.3f} > max_reject_rate {config.max_reject_rate:.3f}"
        )
    if rows:
        present = set(rows[0].keys())
        missing = [col for col in config.required_columns if col not in present]
        if missing:
            reasons.append(f"missing columns: {', '.join(missing)}")
        for row in rows:
            if row.get("order_id") in (None, ""):
                reasons.append("curated row missing order_id")
                break
            if row.get("line_total") is None:
                reasons.append("curated row missing line_total")
                break
    elif config.min_rows > 0:
        reasons.append("no curated rows")
    return GateResult(
        passed=not reasons,
        environment=config.environment,
        accepted=stats.accepted,
        rejected=stats.rejected,
        reject_rate=stats.reject_rate,
        missing_columns=missing,
        reasons=reasons,
    )
