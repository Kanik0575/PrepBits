from __future__ import annotations

import asyncio
import os

import httpx
from dotenv import load_dotenv

from prepbits import agents, db


async def main() -> None:
    load_dotenv()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env")
    db.init_db()
    plan = await agents.daily_plan(75, "balanced")
    picks = "\n".join(f"- {p['slot']}: {p['problem']['title']} ({p['problem']['topic']})" for p in plan["picks"])
    text = f"PrepBits daily DSA plan\n\n{picks}\n\n{plan['coach_note'][:2600]}"
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text},
        )
        response.raise_for_status()
    print("Telegram plan sent.")


if __name__ == "__main__":
    asyncio.run(main())

