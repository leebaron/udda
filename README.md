# UDDA — Unified Data Domain Architecture

**CSCO / GSAI / OpenClaw — Event-Sourced Control System**

A post-execution observability system: decisions are traceable, history is replayable, truth is auditable.

## Architecture

```
L1 (Truth)   → Notion — canonical fact source
L2 (History) → Ledger — append-only event log
L3 (Runtime) → OpenClaw / GSAI — execution only

TAL          → Source classifier + truth arbiter (gate)
CI Guard     → Compile-time import/access policy
Drift Monitor → Cross-layer consistency check
```

## Quick Start

```bash
# System status
python -m udda.ctl status

# Query ledger
python -m udda.ctl query --decision approved
python -m udda.ctl query drift

# Generate reports
python -m udda.ctl gen sil

# Open in browser
python -m udda.ctl report sil

# System snapshot
python -m udda.ctl snapshot
```

## CLI Reference (`uddactl`)

| Command | Description |
|---------|-------------|
| `status` | System health: L1/L2/L3/TAL + components |
| `query`  | Ledger query (proxy to l2-cli) |
| `report` | Open HTML dashboard in browser |
| `snapshot` | Export full system state |
| `gen`    | Run generator script |

## Reports

| Report | What | How to open |
|--------|------|-------------|
| `trace_graph.html` | Causal trace graph (D3) | `python -m udda.ctl report trace` |
| `analysis_report.html` | PnL + Replay + Anomaly | `python -m udda.ctl report analysis` |
| `sil_report.html` | Strategy Intelligence | `python -m udda.ctl report sil` |
| `csl_report.html` | Closed-loop Strategy | `python -m udda.ctl report csl` |

## GitHub as Control Plane

- **`main` branch** = production truth
- **PR** = controlled state mutation
- **Commit** = system snapshot point-in-time
- **Tag** = frozen, verifiable world state
- **CI/CD** = TAL enforcement + drift detection + integrity verification

## License

Private — leebaron/private-secretary
