from __future__ import annotations

import json
import os
from dataclasses import dataclass

import httpx


@dataclass
class LLMResult:
    provider: str
    text: str


SYSTEM_STYLE = """You are PrepBits, a senior DSA mentor.
Be precise, practical, and interview-like. Prefer invariants, edge cases,
complexity, and hints before full solutions. Never pretend to know private user data."""


async def generate(prompt: str, system: str = SYSTEM_STYLE) -> LLMResult:
    provider = os.getenv("PREPBITS_PROVIDER", "mock").lower().strip()
    if provider == "ollama":
        return await _ollama(prompt, system)
    if provider == "gemini":
        return await _gemini(prompt, system)
    if provider == "anthropic":
        return await _anthropic(prompt, system)
    return LLMResult(provider="mock", text=_mock_response(prompt))


async def _ollama(prompt: str, system: str) -> LLMResult:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            f"{base_url}/api/chat",
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "stream": False,
            },
        )
        response.raise_for_status()
        data = response.json()
    return LLMResult(provider=f"ollama:{model}", text=data["message"]["content"])


async def _gemini(prompt: str, system: str) -> LLMResult:
    key = os.getenv("GOOGLE_API_KEY", "")
    if not key:
        return LLMResult(provider="gemini", text="Set GOOGLE_API_KEY in .env to enable Gemini.")
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            url,
            json={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            },
        )
        response.raise_for_status()
        data = response.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return LLMResult(provider=f"gemini:{model}", text=text)


async def _anthropic(prompt: str, system: str) -> LLMResult:
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if not key:
        return LLMResult(provider="anthropic", text="Set ANTHROPIC_API_KEY in .env to enable Claude API.")
    model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "system": system,
                "max_tokens": 1500,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        response.raise_for_status()
        data = response.json()
    text = "".join(part.get("text", "") for part in data.get("content", []))
    return LLMResult(provider=f"anthropic:{model}", text=text)


def _mock_response(prompt: str) -> str:
    lowered = prompt.lower()
    if "create a sharp dsa study plan" in lowered or "today's plan" in lowered or "study plan" in lowered:
        return """### Today
- Start with the due warm-up and write the invariant before coding.
- Spend the deep-work block on the selected medium problem without looking at solutions for 25 minutes.
- Finish by explaining the optimized approach out loud in 90 seconds.

### What To Log
- Quality 0-5
- Missed edge case
- Pattern trigger you should recognize next time

### Coach Note
Do not chase volume today. One clean medium with a remembered invariant beats five shallow attempts."""
    if "review this" in lowered or "code:" in lowered or "```" in lowered:
        return """### Review
- First state the invariant your code maintains.
- Check empty input, single element, duplicate-heavy input, and max constraints.
- Confirm time complexity from every nested loop and data-structure operation.

### Interview Push
Can you reduce either memory or branch complexity? If using sorting, explain why O(n log n) is acceptable or propose a linear alternative.

### Next Step
Paste a concrete failing case or your full code and switch `PREPBITS_PROVIDER=ollama` or `gemini` for deeper model feedback."""
    if "run a mock interview" in lowered or "quiz" in lowered:
        return """1. Tell me the brute force approach and its complexity.
2. What invariant lets the optimized approach avoid rework?
3. Walk through `[2, 1, 5, 6, 2, 3]` by hand.
4. What edge case would break a careless implementation?
5. Can you explain the solution in 60 seconds like a real interview?"""
    return """Think in this order:
1. Restate the problem and constraints.
2. Identify the pattern: two pointers, prefix, stack, graph, DP, etc.
3. Define the invariant or DP state.
4. Prove why it covers edge cases.
5. Only then code.

For a deeper answer, enable a local or hosted model in `.env`."""


def provider_status() -> dict:
    return {
        "active": os.getenv("PREPBITS_PROVIDER", "mock"),
        "ollama": {
            "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            "model": os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
        },
        "gemini_configured": bool(os.getenv("GOOGLE_API_KEY")),
        "anthropic_configured": bool(os.getenv("ANTHROPIC_API_KEY")),
        "raw": json.dumps({"mock": True}),
    }
