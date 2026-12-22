"""Mark the zellij tab that holds this agent with " (!)" when it needs attention.

Usage: zellij_attn.py on|off
Used by Claude Code hooks and the OpenCode plugin opencode/plugins/zellij-attn/tui.ts.
"""

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import NoReturn

MARK = " (!)"


LOG = Path(tempfile.gettempdir()) / "zellij-attn.log"


def give_up(args: tuple[str, ...], reason: str) -> NoReturn:
    # A missed tab mark is harmless, so a zellij hiccup must not surface as a hook error; the log keeps the cause.
    with LOG.open("a", encoding="utf-8") as log:
        log.write(f"{datetime.now().astimezone().isoformat(timespec='seconds')} zellij action {' '.join(args)}: {reason}\n")
    sys.exit(0)


def zellij(*args: str) -> str:
    try:
        run = subprocess.run(
            ["zellij", "action", *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (subprocess.TimeoutExpired, OSError) as error:
        give_up(args, repr(error))
    if run.returncode != 0:
        give_up(args, f"exit {run.returncode}, stderr={run.stderr.strip()!r}")
    return run.stdout


def zellij_json(*args: str):
    out = zellij(*args, "-j")
    try:
        return json.loads(out)
    except json.JSONDecodeError as error:
        give_up(args, f"{error}, stdout={out[:200]!r}")


def main() -> None:
    pane = os.environ.get("ZELLIJ_PANE_ID", "").removeprefix("terminal_")
    if not pane or len(sys.argv) != 2 or sys.argv[1] not in ("on", "off"):
        return
    state = sys.argv[1]

    # "off" runs after every tool call, so skip the zellij round trip unless this pane marked its tab.
    flag = Path(tempfile.gettempdir()) / f"zellij-attn-{os.environ.get('ZELLIJ_SESSION_NAME', '')}-{pane}"
    if state == "off" and not flag.exists():
        return

    tab = next((p for p in zellij_json("list-panes", "-t") if not p["is_plugin"] and str(p["id"]) == pane), None)
    if tab is None:
        return

    if state == "on" and any(t["tab_id"] == tab["tab_id"] and t["active"] for t in zellij_json("list-tabs")):
        return

    name = tab["tab_name"]
    base = name.removesuffix(MARK)
    new = base + MARK if state == "on" else base
    if new != name:
        zellij("rename-tab", "-t", str(tab["tab_id"]), new)
    if state == "on":
        flag.touch()
    else:
        flag.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
