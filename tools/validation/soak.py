"""Follow one real, normally timed LAN server through successive map changes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import time
import zipfile

import psutil

from report import audit, complete_navigation, write_csv
from run_matrix import VALID, waypoint_count


def read_plan(body):
    matches = re.findall(r'(?mi)^set sv_maprotation "([^"]+)"\s*$', body)
    if len(matches) != 1 or len(matches[0]) > 800:
        raise ValueError("Missing or oversized rotation")
    text = matches[0]
    items = re.findall(r"gametype (\w+) map (mp_[a-z0-9_]+)", text)
    if " ".join(f"gametype {g} map {m}" for g, m in items) != text:
        raise ValueError("Truncated rotation")
    if len(set(m for _, m in items)) != len(items) or any(g not in VALID for g, _ in items):
        raise ValueError("Invalid pair or duplicate map")
    return items


def inspect_root(root):
    if (root / "ready.txt").read_text().strip() != "Fresh isolated test instance":
        raise ValueError("An isolated test copy is required")
    if any(p.info["exe"] and Path(p.info["exe"]) == root / "iw4x.exe"
           for p in psutil.process_iter(["exe"])):
        raise ValueError("The test instance is already running")
    cfg = root / "userraw/serverbots.cfg"
    settings = dict(re.findall(r'(?m)^set (\w+) "([^"]*)"$', cfg.read_text()))
    required = dict(sv_hostname="Private test", net_ip="127.0.0.1", sv_lanonly="1",
                    bots_test_mode="1", bots_manage_fill="18", bots_manage_fill_mode="0")
    if any(settings.get(k) != v for k, v in required.items()):
        raise ValueError("Use the dedicated 18-bot test configuration")
    if not re.fullmatch(r"29[0-9]{3}", settings.get("net_port", "")):
        raise ValueError("Use a private port in the lab range")
    batch = (root / "DedicatedServerBots.bat").read_text().splitlines()
    for line in ("set LANMode=1", "set GamePort=" + settings["net_port"], "set ServerFilename=serverbots.cfg"):
        if line not in batch:
            raise ValueError("Inconsistent test launcher settings")
    mod = root / "mods/mp_bots"
    with zipfile.ZipFile(mod / "z_svr_bots.iwd") as package:
        members = set(package.namelist())
        if ("scripts/mp/bw_observer.gsc" not in members or
                members & {"scripts/mp/bw_scenario.gsc", "scripts/mp/bw_traverse.gsc"}):
            raise ValueError("Use the instrumented combat package")
    if (mod / "scriptdata/audit.log").exists():
        raise ValueError("Preserve earlier logs before starting")
    return mod


def summarize(rows, samples, waypoints, order):
    """Treat round restarts as part of the current map. Close only on next ready."""
    out = []
    for idx, (g, m) in enumerate(order):
        if idx + 1 >= len(order):
            break
        next_mode, following = order[idx + 1]
        chunk = [r for r in rows if r[:2] == [m, g]]
        if not any(r[:2] == [following, next_mode] and r[3] == "ready" for r in rows):
            break
        ends = [r for r in chunk if r[3] == "end"]
        collected = [s for s in samples if s["map"] == m and s["mode"] == g]
        if not collected:
            raise ValueError("No process samples")
        count = waypoint_count(waypoints / f"{m}_wp.csv")
        if (not ends or not complete_navigation(chunk, count) or not any(r[3] == "ready" for r in chunk)
                or len(ends) != sum(r[3] == "init" for r in chunk)):
            raise ValueError(f"Incomplete series on {m}/{g}")
        elapsed = collected[-1]["elapsed_s"] - collected[0]["elapsed_s"]
        cpu = collected[-1]["cpu_s"] - collected[0]["cpu_s"]
        out.append(dict(index=idx + 1, map=m, mode=g, next_map=following, next_mode=next_mode,
                        rounds=len(ends), min_end_players=min(int(r[4]) for r in ends),
                        waypoints=count, shots=sum(int(r[12]) for r in ends),
                        elapsed_s=round(elapsed, 2), cpu_s=round(cpu, 2),
                        core_pct=round(100 * cpu / max(0.01, elapsed), 2),
                        working_peak_mib=max(r["working_mib"] for r in collected),
                        private_peak_mib=max(r["private_mib"] for r in collected),
                        private_end_mib=collected[-1]["private_mib"]))
    return out


def follow(root, dest, mode, name, minimum, minutes, shell):
    root = root.resolve()
    if not re.fullmatch(r"mp_[a-z0-9_]+", name) or mode not in VALID:
        raise ValueError("Invalid opening pair")
    mod = inspect_root(root)
    dest.mkdir(parents=True, exist_ok=False)
    command = (f"$p = & .\\Start-Server.ps1 -FirstMode {mode} -FirstMap {name} -PassThru; "
               "if (!$p) {exit 1}; 'ChildId=' + $p.Id")
    result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", command],
                            cwd=root, creationflags=subprocess.CREATE_NO_WINDOW,
                            capture_output=True, timeout=90, check=True)
    pid = int(re.search(rb"ChildId=(\d+)", result.stdout)[1])
    process = psutil.Process(pid)
    if Path(process.exe()) != root / "iw4x.exe" or "-dedicated" not in process.cmdline():
        raise ValueError("Unexpected launch process")
    samples, observed = [], []
    path = mod / "scriptdata/audit.log"
    started = time.monotonic()
    changed = started
    position = 0
    data = b""
    complete = False
    try:
        process.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        order = read_plan((root / "userraw/bw_rotation.cfg").read_text())
        if order[0] != (mode, name) or len(order) <= minimum:
            raise ValueError("Unexpected rotation start or length")
        (dest / "order.json").write_text(json.dumps(order))
        while process.is_running():
            time.sleep(1)
            now = time.monotonic()
            if now - changed > 130 or now - started > max(7200, minutes * 90):
                raise TimeoutError("The map series did not finish")
            info = process.memory_info()
            cpu = process.cpu_times()
            if path.exists():
                with path.open("rb") as stream:
                    stream.seek(position)
                    block = stream.read()
                    position = stream.tell()
                if block:
                    data += block
                    changed = now
            while b"\n" in data:
                line, data = data.split(b"\n", 1)
                row = line.decode("ascii", "ignore").strip().split("|")
                if len(row) < 5 or row[3] != "ready":
                    continue
                pair = row[1], row[0]
                if not observed or pair != observed[-1]:
                    if len(observed) >= len(order) or pair != order[len(observed)]:
                        raise ValueError(f"Unexpected map or mode {pair}")
                    observed.append(pair)
                    print("Ready", len(observed), *pair, round(now - started), flush=True)
                    if len(observed) > minimum and (now - started >= minutes * 60 or
                                                    len(observed) == len(order)):
                        complete = True
            if observed:
                g, m = observed[-1]
                samples.append(dict(elapsed_s=round(now - started, 2), map=m, mode=g,
                                    cpu_s=round(cpu.user + cpu.system, 3),
                                    working_mib=round(info.rss / 2**20, 2),
                                    private_mib=round(info.private / 2**20, 2)))
            if complete:
                break
    finally:
        if process.is_running() and Path(process.exe()) == root / "iw4x.exe":
            process.terminate()
            process.wait(60)
        if samples:
            write_csv(samples, dest / "process.csv")
    if not complete:
        raise RuntimeError("The server exited before the required map changes")
    series = summarize(audit(path), samples, mod / "scriptdata/waypoints", order)
    write_csv(series, dest / "soak.csv")
    if len(series) < minimum or any(r["min_end_players"] != 18 for r in series):
        raise ValueError("Incomplete 18-player coverage")
    print("Completed transitions", len(series), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--mode", choices=VALID, required=True)
    parser.add_argument("--map", required=True)
    parser.add_argument("--transitions", type=int, default=10)
    parser.add_argument("--minutes", type=int, default=45)
    parser.add_argument("--shell", choices=("powershell.exe", "pwsh.exe"), default="powershell.exe")
    args = parser.parse_args()
    follow(args.root, args.dest, args.mode, args.map, args.transitions, args.minutes, args.shell)


if __name__ == "__main__":
    main()
