#!/usr/bin/env python3
"""recap.py - your year with coding agents, across your machines.

    python3 recap.py                          this machine
    python3 recap.py my-laptop user@server    + machines you can ssh into (read only, nothing is installed there)
    python3 recap.py --year 2025
    python3 recap.py --names                  with your project names (without it: Project 1, Project 2, ...)

Writes wrapped.json, and wrapped.js for index.html. Python 3.9+, standard library only.
Reads the logs of Claude Code and Codex. No conversation text is kept: only times, models and token counts, and folder names when you ask with --names.
"""
import argparse
import collections
import glob
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path


# ---- 1. collect: one machine -> sessions. This same file runs on the other machines, through ssh and stdin.

KEEP = (b'"usage"', b'"role":"user"', b'"session_meta"', b'"turn_context"', b'"token_count"')      # the only lines worth parsing
SKIP = b'"tool_result"'


def lines(path, year):
    """JSON lines of a log (.jsonl, or .jsonl.zst when the zstd command is there)"""
    try:
        if datetime.fromtimestamp(os.path.getmtime(path)).year < year:
            return
        if path.endswith(".zst"):
            raw = subprocess.Popen(["zstd", "-dc", path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
        else:
            raw = open(path, "rb")
        for x in raw:
            if SKIP in x or not any(k in x for k in KEEP):
                continue
            try:
                d = json.loads(x)
            except ValueError:
                continue
            if isinstance(d, dict):
                yield d
    except OSError:
        return


NOTES = ("<", "# AGENTS.md", "[Request interrupted", "[SYSTEM NOTIFICATION", "Caveat:", "This session is being continued", "Another Claude session")


def typed(content):
    """Did a person type this message? (the notes that tools add do not count)"""
    if isinstance(content, list):
        parts = [c.get("text") for c in content if isinstance(c, dict) and c.get("type") in ("text", "input_text")]
    else:
        parts = [content]
    return any(str(t or "").strip() and not str(t).strip().startswith(NOTES) for t in parts)


def claude(home, year):
    seen = set()      # a resumed session repeats the old lines: count each message once
    for path in sorted(glob.glob(str(home / ".claude/projects/*/*.jsonl")) + glob.glob(str(home / ".claude/projects/*/*/subagents/*.jsonl"))):
        s, usage = {"id": "claude:" + Path(path).stem, "tool": "Claude Code", "project": "", "prompts": [], "models": {}}, {}
        for d in lines(path, year):
            m = d.get("message") if isinstance(d.get("message"), dict) else {}
            s["project"] = s["project"] or os.path.basename(str(d.get("cwd") or "").rstrip("/"))
            if d.get("type") == "user" and d.get("uuid") not in seen and not (d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary")) and typed(m.get("content")):
                seen.add(d.get("uuid"))
                s["prompts"].append(d.get("timestamp"))
            elif d.get("type") == "assistant" and m.get("usage") and m.get("model") != "<synthetic>":
                usage[m.get("id")] = (m.get("model"), str(d.get("timestamp")), sum(m["usage"].get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
        for i, (model, at, n) in usage.items():
            if i not in seen:
                seen.add(i)
                s["models"].setdefault(model, {}).setdefault(at[:10], 0)
                s["models"][model][at[:10]] += n
        yield s


def when(d):
    return datetime.fromisoformat(str(d.get("timestamp")).replace("Z", "+00:00"))


def codex(home, year):
    for path in sorted(glob.glob(str(home / ".codex/sessions/**/*.jsonl*"), recursive=True) + glob.glob(str(home / ".codex/archived_sessions/*.jsonl*"))):
        s, model, last, person, born = {"id": "codex:" + Path(path).name[:60], "tool": "Codex", "project": "", "prompts": [], "models": {}}, "?", 0, True, None
        for d in lines(path, year):
            p, kind = d.get("payload") if isinstance(d.get("payload"), dict) else {}, d.get("type")
            if kind == "session_meta" and not s["project"]:
                s["id"], s["project"] = "codex:" + str(p.get("id")), os.path.basename(str(p.get("cwd") or "").rstrip("/"))
                person = isinstance(p.get("source"), str) and p["source"] != "exec"       # not a script, not a subagent
                if p.get("forked_from_id") or p.get("parent_id"):       # a fork starts with a copy of its parent: those lines are not its own
                    born = when(d)
            elif kind == "turn_context":
                model = p.get("model") or model
            elif kind == "response_item" and p.get("type") == "message" and p.get("role") == "user" and person and typed(p.get("content")):
                s["prompts"].append(d.get("timestamp"))
            elif kind == "event_msg" and p.get("type") == "token_count" and isinstance(p.get("info"), dict):
                total, day = (p["info"].get("total_token_usage") or {}).get("total_tokens") or 0, str(d.get("timestamp"))[:10]
                if total > last and not (born and when(d) - born <= timedelta(seconds=2)):
                    s["models"].setdefault(model, {}).setdefault(day, 0)
                    s["models"][model][day] += total - last
                last = max(last, total)
        yield s


TOOLS = [claude, codex]       # add your own: a function (home, year) that yields {id, tool, project, prompts: [time], models: {name: {day: tokens}}}


def collect(year):
    return [s for tool in TOOLS for s in tool(Path.home(), year) if s["prompts"] or s["models"]]


# ---- 2. merge: the same session may be on two machines. Keep the longer copy.

def merge(machines):
    best = {}
    for sessions in machines:
        for s in sessions:
            size = (len(s["prompts"]), sum(sum(m.values()) for m in s["models"].values()))
            if s["id"] not in best or size > best[s["id"]][0]:
                best[s["id"]] = (size, s)
    return [s for _, s in best.values()]


# ---- 3. count: sessions -> one JSON

def count(sessions, year, n_machines, names=False):
    C = collections.Counter
    projects, models, tools, days, hours, weekdays, used = C(), C(), C(), C(), C(), C(), 0
    for s in sessions:
        here = False
        for t in s["prompts"]:
            try:
                at = datetime.fromisoformat(str(t).replace("Z", "+00:00")).astimezone()
            except ValueError:
                continue
            if at.year == year:
                here = True
                projects[s["project"] or "?"] += 1
                tools[s["tool"]] += 1
                days[at.date()] += 1
                hours[at.hour] += 1
                weekdays[at.strftime("%A")] += 1
        used += here
        for model, per_day in s["models"].items():
            models[model] += sum(n for day, n in per_day.items() if day.startswith(str(year)))
    streak = run = 0
    for d in sorted(days):
        run = run + 1 if d - timedelta(1) in days else 1
        streak = max(streak, run)
    top = lambda c, n=5: [[k, v] for k, v in c.most_common(n) if v]
    return {"year": year, "machines": n_machines, "sessions": used, "prompts": sum(days.values()), "days": len(days), "longest_streak": streak,
            "busiest_day": [[str(d), v] for d, v in days.most_common(1)], "peak_hour": top(hours, 1), "weekdays": top(weekdays, 7),
            "projects": [[k if names else "Project %d" % i, v] for i, (k, v) in enumerate(top(projects), 1)], "tools": top(tools), "models": top(models), "tokens": sum(models.values())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hosts", nargs="*")
    ap.add_argument("--year", type=int, default=datetime.now().year)
    ap.add_argument("--names", action="store_true", help="write project names (folder names) to the JSON")
    ap.add_argument("--collect", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.collect:
        return json.dump(collect(a.year), sys.stdout)
    machines, here = [collect(a.year)], Path(__file__).resolve().parent
    for h in a.hosts:
        if h.startswith("-"):
            sys.exit("not a host: " + h)
        r = subprocess.run(["ssh", h, "python3 - --collect --year %d" % a.year], input=Path(__file__).read_bytes(), capture_output=True)
        if r.returncode:
            print("skipped %s: %s" % (h, r.stderr.decode(errors="replace").strip()[-200:]), file=sys.stderr)
            continue
        machines.append(json.loads(r.stdout))
    w = count(merge(machines), a.year, len(machines), a.names)
    (here / "wrapped.json").write_text(json.dumps(w, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (here / "wrapped.js").write_text("window.WRAPPED = %s;\n" % json.dumps(w), encoding="utf-8")
    print("%(prompts)d prompts, %(days)d days, %(sessions)d sessions, %(machines)d machines -> wrapped.json. Now open index.html" % w)


if __name__ == "__main__":
    main()
