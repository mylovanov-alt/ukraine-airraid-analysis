#!/usr/bin/env python3
"""Resumable, time-budgeted collector for the official Ukrainian air-raid alert
Telegram channel (@air_alert_ua, "Повітряна Тривога").

Self-contained credential loading (in priority order):
  1) env vars TG_API_ID / TG_API_HASH / TG_SESSION
  2) a .env file (TG_ENV_PATH, default: repo-root/.env) with those three keys
  3) optional fallback to a Telegram-nursery runners/_common.load_tg_creds (TG_RUNNERS)

Generate TG_SESSION once with a Telethon StringSession login (see README).
The sandbox kills background jobs, so this runs FOREGROUND for TG_MAX_SECONDS,
appends {id,date,text} JSONL, then exits. Re-run to resume from the oldest saved
id and walk back to TG_CUTOFF. TG_OFFSET_DATE starts a fresh walk at a past date.
"""
import sys, asyncio, json, os, time
from pathlib import Path
from datetime import datetime

def load_creds():
    aid, ah, sess = (os.environ.get("TG_API_ID"), os.environ.get("TG_API_HASH"),
                     os.environ.get("TG_SESSION"))
    if not (aid and ah and sess):
        env_path = os.environ.get("TG_ENV_PATH", str(Path(__file__).resolve().parent.parent/".env"))
        if os.path.exists(env_path):
            from dotenv import dotenv_values
            cfg = dotenv_values(env_path)
            aid = aid or cfg.get("TG_API_ID"); ah = ah or cfg.get("TG_API_HASH"); sess = sess or cfg.get("TG_SESSION")
    if not (aid and ah and sess) and os.environ.get("TG_RUNNERS"):
        sys.path.insert(0, os.environ["TG_RUNNERS"])
        from _common import load_tg_creds
        return load_tg_creds()
    if not (aid and ah and sess):
        raise SystemExit("Missing Telegram credentials. Set TG_API_ID/TG_API_HASH/TG_SESSION or a .env.")
    return int(aid), ah, sess

from telethon import TelegramClient
from telethon.sessions import StringSession

CH     = os.environ.get("TG_CHANNEL", "air_alert_ua")
CUTOFF = datetime.fromisoformat(os.environ.get("TG_CUTOFF", "2026-04-30T00:00:00+00:00"))
OFFSET = os.environ.get("TG_OFFSET_DATE")
OUT    = os.environ.get("TG_OUT", "data/raw/airalert_raw.jsonl")
PROG   = OUT + ".progress"
BUDGET = float(os.environ.get("TG_MAX_SECONDS", "38"))

def oldest_saved_id(path):
    mn=None
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            try: i=json.loads(line)["id"]
            except Exception: continue
            if mn is None or i<mn: mn=i
    return mn

async def main():
    api_id, api_hash, session = load_creds()
    c = TelegramClient(StringSession(session), api_id, api_hash); await c.connect()
    rb = oldest_saved_id(OUT); kwargs={}
    if rb: kwargs["offset_id"]=rb
    elif OFFSET: kwargs["offset_date"]=datetime.fromisoformat(OFFSET)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    existing = sum(1 for _ in open(OUT, encoding="utf-8")) if os.path.exists(OUT) else 0
    t0=time.time(); n=0; last=None; reached=False
    with open(OUT, "a", encoding="utf-8") as f:
        async for m in c.iter_messages(CH, **kwargs):
            if m.date < CUTOFF: reached=True; break
            f.write(json.dumps({"id":m.id,"date":m.date.isoformat(),"text":m.text or ""}, ensure_ascii=False)+"\n")
            n+=1; last=m.date
            if time.time()-t0 > BUDGET: break
    status="DONE" if reached else "PARTIAL"
    open(PROG,"w").write(f"{status} total={existing+n} added={n} last_date={last} secs={time.time()-t0:.1f}\n")
    await c.disconnect()
    print(f"{status} added={n} total={existing+n} last_date={last} in {time.time()-t0:.1f}s rate={n/max(time.time()-t0,1):.0f}/s")

asyncio.run(main())
