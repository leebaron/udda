"""
format.py — CLI output formatters

Clean, stable output for query/replay/drift commands.
"""

from l2.query.types import LedgerEvent


def fmt_event(e: LedgerEvent, verbose: bool = False) -> str:
    """Format a single LedgerEvent for terminal display."""
    ts_str = _fmt_timestamp(e.timestamp)
    decision_color = _color_decision(e.decision)
    parts = [
        f"{ts_str}",
        f"{decision_color}{e.decision:<16}\033[0m",
        f"\033[90m{e.gate_id:<10}\033[0m",
        f"\033[90m{e.layer:<4}\033[0m",
        f"\033[90m{e.event_id[:8]}\033[0m",
    ]
    line = " │ ".join(parts)
    if verbose and e.input_hash:
        line += f"  \033[90m#{e.input_hash[:12]}\033[0m"
    return line


def fmt_decision_chain(chain: dict) -> str:
    """Format a replay decision chain."""
    lines = [
        f"\033[1;36mDecision Chain\033[0m  (\033[90m{chain['total_events']} events\033[0m)",
        "\033[90m" + "─" * 60 + "\033[0m",
    ]
    for step in chain["chain"]:
        arrow = "\033[90m◇\033[0m" if step["layer"] == "L2" else "\033[90m▸\033[0m"
        lines.append(
            f"  {arrow} {step['event_id'][:8]} "
            f"\033[93m{step['decision']:<14}\033[0m "
            f"\033[90m({step['layer']})\033[0m"
        )
    lines.append(
        f"\n\033[90mSummary: {chain['total_events']} events replayed\033[0m"
    )
    return "\n".join(lines)


def fmt_drift_report(drift: dict) -> str:
    """Format drift detection report."""
    if not drift:
        return "\033[92m✓ No decision drift detected\033[0m"
    lines = [
        f"\033[1;33m⚠ Decision Drift Detected\033[0m  (\033[90m{len(drift)} inputs\033[0m)",
        "\033[90m" + "─" * 60 + "\033[0m",
    ]
    for k, v in sorted(drift.items(), key=lambda x: x[1]["count"], reverse=True)[:10]:
        lines.append(
            f"  \033[33m{k[:12]}\033[0m  →  "
            f"{', '.join(v['decisions'])}  "
            f"\033[90m({v['count']} occurrences)\033[0m"
        )
    return "\n".join(lines)


def fmt_summary(stats: dict) -> str:
    """Format ledger summary."""
    lines = [f"\033[1;36mLedger Summary\033[0m"]
    lines.append(f"  Total events:  \033[93m{stats.get('total', 0)}\033[0m")
    for k, v in sorted(stats.items()):
        if k == "total":
            continue
        lines.append(f"  {k:<20}  \033[93m{v}\033[0m")
    return "\n".join(lines)


def _fmt_timestamp(ts_us: int) -> str:
    """Microsecond timestamp to readable time."""
    if ts_us == 0:
        return "\033[90m------\033[0m"
    from datetime import datetime
    dt = datetime.fromtimestamp(ts_us / 1_000_000)
    return dt.strftime("\033[90m%H:%M:%S\033[0m")


def _color_decision(decision: str) -> str:
    """ANSI color by decision type."""
    colors = {
        "approved": "\033[92m",
        "processed": "\033[94m",
        "ci_rejected": "\033[91m",
        "quarantined": "\033[91m",
        "observation_only": "\033[93m",
        "observed": "\033[93m",
        "rejected": "\033[91m",
        "unknown": "\033[90m",
    }
    return colors.get(decision, "\033[97m")
