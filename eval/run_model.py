"""Run a model over a test set through any OpenAI-compatible chat endpoint.

Examples:
  # fine-tuned model on the laptop (llama-server)
  python3 eval/run_model.py --base-url http://localhost:8080/v1 --model fl200 --out eval/preds/student.jsonl
  # base model via Ollama
  python3 eval/run_model.py --base-url http://localhost:11434/v1 --model qwen3:4b --out eval/preds/base.jsonl
  # cloud comparison via Gemini's OpenAI-compatible endpoint
  python3 eval/run_model.py --base-url https://generativelanguage.googleapis.com/v1beta/openai \
      --model gemini-2.5-flash --api-key-env GEMINI_API_KEY --out eval/preds/gemini.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def chat(base_url: str, model: str, system: str, user: str, api_key: str | None, timeout: float,
         no_think: bool = False, json_mode: bool = False) -> str:
    body = {
        "model": model,
        "temperature": 0,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    if no_think:  # thinking models (Qwen3.5): answer directly, as the fine-tuned student is served
        body["reasoning_effort"] = "none"
        body["chat_template_kwargs"] = {"enable_thinking": False}  # llama-server's switch
    if json_mode:  # as distil's model_client.py and platform evaluation
        body["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if api_key else {})},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"] or ""


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=str(ROOT / "data" / "test.jsonl"))
    p.add_argument("--system-prompt", default=str(ROOT / "data" / "system_prompt.txt"))
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--api-key-env", help="name of the env var holding the API key")
    p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--limit", type=int)
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--no-think", action="store_true", help="disable reasoning for thinking models (Qwen3/3.5)")
    p.add_argument("--json-mode", action="store_true", help="request JSON output (response_format json_object)")
    a = p.parse_args()

    system = Path(a.system_prompt).read_text().strip()
    rows = [json.loads(l) for l in open(a.data, encoding="utf-8")][: a.limit]
    key = os.environ.get(a.api_key_env) if a.api_key_env else None

    def one(i_row):
        i, row = i_row
        t0 = time.time()
        try:
            raw = chat(a.base_url, a.model, system, row["question"], key, a.timeout, a.no_think, a.json_mode)
            err = None
        except Exception as e:  # keep going; the scorer counts it as invalid
            raw, err = "", repr(e)
        return {"id": i, "raw": raw, "error": err, "latency_s": round(time.time() - t0, 3)}

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(a.workers) as ex, open(a.out, "w", encoding="utf-8") as f:
        for n, res in enumerate(ex.map(one, enumerate(rows)), 1):
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            if n % 10 == 0 or n == len(rows):
                print(f"{n}/{len(rows)}", flush=True)


if __name__ == "__main__":
    main()
