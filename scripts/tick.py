#!/usr/bin/env python3
"""Hourly dispatcher. Started by an external timer (cron-job.org) because GitHub's own schedule
is unreliable for new accounts. Decides what is due this hour (UTC) and starts those workflows,
skipping any that already ran recently, so a double tick never runs a job twice.

Needs: gh CLI. GH_TOKEN (this repo) and DISPATCH_TOKEN (fine-grained token with Actions read/write on
academiclane/rbk-email-automation) in the environment.
"""
import datetime as dt, json, os, subprocess, sys

PUBLIC = "academiclane/rbk-blog"
PRIVATE = "academiclane/rbk-email-automation"
now = dt.datetime.now(dt.timezone.utc)
H, DOW = now.hour, now.isoweekday()  # DOW 1=Mon..7=Sun


def gh(args, token):
    env = dict(os.environ, GH_TOKEN=token)
    return subprocess.run(["gh"] + args, capture_output=True, text=True, env=env)


def ran_recently(repo, wf, token, minutes):
    r = gh(["run", "list", "-R", repo, "--workflow", wf, "--limit", "5", "--json", "createdAt"], token)
    if r.returncode != 0:
        print(f"  could not list runs of {wf}: {r.stderr.strip()[:200]}")
        return False
    for run in json.loads(r.stdout or "[]"):
        t = dt.datetime.fromisoformat(run["createdAt"].replace("Z", "+00:00"))
        if (now - t).total_seconds() < minutes * 60:
            return True
    return False


def start(repo, wf, token, fields=(), window=45):
    if not token:
        print(f"skip {repo}/{wf}: no token for that repo")
        return
    if ran_recently(repo, wf, token, window):
        print(f"skip {repo}/{wf}: already ran in the last {window} min")
        return
    args = ["workflow", "run", wf, "-R", repo, "--ref", "main"]
    for f in fields:
        args += ["-f", f]
    r = gh(args, token)
    print(("started " if r.returncode == 0 else "FAILED to start ") + f"{repo}/{wf}" + ("" if r.returncode == 0 else ": " + r.stderr.strip()[:300]))


pub, priv = os.environ.get("GH_TOKEN", ""), os.environ.get("DISPATCH_TOKEN", "")
print(f"tick at {now:%Y-%m-%d %H:%M} UTC (weekday {DOW})")
start(PRIVATE, "inbox.yml", priv)                                      # every hour
if H == 6:
    start(PUBLIC, "daily-post.yml", pub, window=90)                    # 07:xx Rome
if H >= 11 or H <= 5:
    start(PUBLIC, "pin-release.yml", pub, window=40)                   # releases pins in US peak hours (ET)
if H in (7, 11, 16):
    start(PUBLIC, "linkedin.yml", pub, ["force=false"], window=120)     # 3 slots, plan picks 1-2
if DOW <= 5 and H == 13:
    start(PRIVATE, "outreach.yml", priv, window=90)                    # weekdays 14:xx Rome
if H == 19:
    start(PUBLIC, "content-review.yml", pub, window=90)                # 20:xx Rome, daily
    start(PRIVATE, "ceo.yml", priv, window=90)                         # 20:xx Rome, daily
