"""Performance report over recorded signals and simulated trades."""

from __future__ import annotations

from pathlib import Path

from .storage import CsvAppender, Recorder


def _f(row: dict, key: str) -> float | None:
    v = row.get(key, "")
    if v in ("", None):
        return None
    return float(v)


def build_report(data_dir: str | Path) -> str:
    rec = Recorder(data_dir)
    signals = rec.signals.read_all()
    trades = rec.trades.read_all()

    lines: list[str] = ["=== Paper-trading performance report ===", ""]
    lines.append(f"signals flagged:        {len(signals)}")
    lines.append(f"trades attempted:       {len(trades)}")

    if not trades:
        lines.append("")
        lines.append("No simulated trades recorded yet.")
        return "\n".join(lines)

    by_status: dict[str, int] = {}
    for t in trades:
        by_status[t["status"]] = by_status.get(t["status"], 0) + 1
    for status in ("filled", "partial", "missed"):
        lines.append(f"  {status:<8}              {by_status.get(status, 0)}")

    attempted = len(trades)
    got_fill = sum(1 for t in trades if t["status"] in ("filled", "partial"))
    lines.append(f"fill rate:              {got_fill / attempted:.1%}")

    resolved = [t for t in trades if _f(t, "pnl") is not None]
    lines.append(f"resolved trades:        {len(resolved)}")
    if resolved:
        pnls = [_f(t, "pnl") for t in resolved]
        total = sum(pnls)
        wins = sum(1 for p in pnls if p > 0)
        costs = [_f(t, "cost") or 0.0 for t in resolved]
        lines.append(f"total simulated PnL:    {total:+.2f} USD")
        lines.append(f"win rate:               {wins / len(resolved):.1%}")
        lines.append(f"avg PnL per trade:      {total / len(resolved):+.4f} USD")
        deployed = sum(costs)
        if deployed > 0:
            lines.append(f"return on deployed:     {total / deployed:+.2%}")
        # Brier score: how honest were the model probabilities?
        pairs = [
            (_f(t, "fair_prob"), _f(t, "resolution"))
            for t in resolved
            if _f(t, "fair_prob") is not None and _f(t, "resolution") is not None
        ]
        if pairs:
            brier = sum((p - o) ** 2 for p, o in pairs) / len(pairs)
            lines.append(f"Brier score (fair vs outcome): {brier:.4f}  (0=perfect, 0.25=coin flip)")
        # Predicted vs realized edge.
        edges = [_f(t, "net_edge") for t in resolved if _f(t, "net_edge") is not None]
        realized = []
        for t in resolved:
            cost, filled, pnl = _f(t, "cost"), _f(t, "filled_size"), _f(t, "pnl")
            if cost and filled and pnl is not None and filled > 0:
                realized.append(pnl / filled)
        if edges and realized:
            lines.append(f"avg predicted net edge: {sum(edges) / len(edges):+.4f}")
            lines.append(f"avg realized edge:      {sum(realized) / len(realized):+.4f}")
            lines.append("(realized far below predicted => costs/fills are modeled too kindly)")

    lines.append("")
    lines.append("Reminder: simulated results. No real orders were placed.")
    return "\n".join(lines)
