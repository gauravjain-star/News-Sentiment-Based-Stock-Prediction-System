import asyncio
import csv
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from database import User
from routers.auth import get_current_user

router = APIRouter(tags=["pipeline"])

TEST_DIR = Path(__file__).resolve().parents[2] / "test"
MAIN_SCRIPT = TEST_DIR / "main.py"
CSV_FILE = TEST_DIR / "New1.csv"
TXT_FILE = TEST_DIR / "New1.txt"

RUNS: dict[str, dict] = {}


def _create_run_state(run_id: str, user_email: str):
    RUNS[run_id] = {
        "run_id": run_id,
        "user_email": user_email,
        "status": "running",
        "started_at": datetime.utcnow().isoformat(),
        "finished_at": None,
        "exit_code": None,
        "logs": [],
        "decision_events": [],
        "summary_text": "",
        "trades": [],
        "error": "",
    }


def _to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _build_decision_events(trades: list[dict], summary_text: str):
    events: list[dict] = []
    if not trades:
        return events

    sentiments = [_to_float(t.get("sentiment_score")) for t in trades]
    avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0.0
    regime = "Risk-on" if avg_sentiment >= 0.70 else "Neutral" if avg_sentiment >= 0.55 else "Cautious"
    events.append({
        "stage": "market",
        "title": f"Market condition: {regime}",
        "detail": f"Average sentiment {avg_sentiment:.2f} across {len(trades)} shortlisted symbols.",
        "tone": "info",
    })

    top = sorted(trades, key=lambda t: _to_float(t.get("sentiment_score")), reverse=True)[:3]
    top_tickers = ", ".join(t.get("ticker", "-") for t in top)
    events.append({
        "stage": "scan",
        "title": "Watchlist scan complete",
        "detail": f"Top sentiment candidates: {top_tickers}.",
        "tone": "info",
    })

    for t in trades:
        events.append({
            "stage": "plan",
            "title": f"Planned Buy: {t.get('ticker', '-')}",
            "detail": (
                f"Entry {t.get('entry_price', '-')} | Target {t.get('target_price', '-')} | "
                f"Stop {t.get('stop_price', '-')} | Allocation {t.get('allocation', '-')}"
            ),
            "tone": "action",
        })

    winners = sum(1 for t in trades if _to_float(t.get("pnl_amt")) > 0)
    losers = sum(1 for t in trades if _to_float(t.get("pnl_amt")) < 0)
    total_pnl = sum(_to_float(t.get("pnl_amt")) for t in trades)
    summary_detail = f"{len(trades)} simulated trades | {winners} winners | {losers} losers | Total PnL {total_pnl:+.2f}"
    if summary_text:
        for line in summary_text.splitlines():
            if line.strip().startswith("Return %"):
                summary_detail += f" | {line.strip()}"
                break
    events.append({
        "stage": "summary",
        "title": "Execution summary",
        "detail": summary_detail,
        "tone": "success" if total_pnl >= 0 else "warning",
    })
    return events


async def _execute_backtest(run_id: str):
    state = RUNS[run_id]
    if not MAIN_SCRIPT.exists():
        state["status"] = "failed"
        state["error"] = f"Missing script at {MAIN_SCRIPT}"
        state["finished_at"] = datetime.utcnow().isoformat()
        return

    try:
        state["logs"].append(f"[*] Starting backtest with {MAIN_SCRIPT}")

        def run_blocking():
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            proc = subprocess.Popen(
                [sys.executable, "-u", str(MAIN_SCRIPT)],
                cwd=str(TEST_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                state["logs"].append(line.rstrip())
            return proc.wait()

        code = await asyncio.to_thread(run_blocking)
        state["exit_code"] = code
        state["finished_at"] = datetime.utcnow().isoformat()

        if code != 0:
            state["status"] = "failed"
            state["error"] = f"Pipeline failed with exit code {code}"
            state["logs"].append(f"[x] {state['error']}")
            return

        if TXT_FILE.exists():
            state["summary_text"] = TXT_FILE.read_text(encoding="utf-8", errors="replace")
        if CSV_FILE.exists():
            with CSV_FILE.open("r", encoding="utf-8", newline="") as f:
                state["trades"] = list(csv.DictReader(f))
        state["decision_events"] = _build_decision_events(state["trades"], state["summary_text"])
        state["logs"].append(f"[*] Loaded {len(state['trades'])} trades from {CSV_FILE.name}")
        state["status"] = "completed"
    except Exception as exc:
        state["status"] = "failed"
        state["error"] = f"Pipeline execution error: {exc}"
        state["logs"].append(f"[x] {state['error']}")
        state["finished_at"] = datetime.utcnow().isoformat()


@router.post("/backtest/start")
async def start_backtest(current_user: User = Depends(get_current_user)):
    run_id = str(uuid4())
    _create_run_state(run_id, current_user.email)
    asyncio.create_task(_execute_backtest(run_id))
    return {"run_id": run_id, "status": "running"}


@router.get("/backtest/{run_id}")
async def get_backtest_run(run_id: str, current_user: User = Depends(get_current_user)):
    state = RUNS.get(run_id)
    if not state:
        raise HTTPException(status_code=404, detail="Run not found")
    if state["user_email"] != current_user.email:
        raise HTTPException(status_code=403, detail="Not allowed")
    return state
