"""One runner: 3 models x 5 arms x 5 runs x 10 turns. Raw JSONL -> data/raw.jsonl. Hard stop at $3."""
import json, os, time, threading, uuid, urllib.request
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ["OPENROUTER_API_KEY"]; BUDGET = 3.0; spent = 0.0; lock = threading.Lock()
MODELS = {"openai/gpt-4.1-nano": "openai", "deepseek/deepseek-chat-v3.1": None, "anthropic/claude-haiku-5.5": "anthropic"}
EXPLICIT = {"anthropic/claude-haiku-5.5"}
ARMS = ["baseline", "timestamp", "early_tools", "pinned", "pause"]
RUNS, TURNS, PAUSE_S = 5, 10, 360
SYS = ("You are a careful repo-maintenance agent. Use tools to inspect files and fix the failing test. " +
       " ".join(f"Rule {i}: keep diffs minimal, cite file paths, never delete tests, explain each step in one line." for i in range(140)))
TOOLS = [{"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}}
         for n, d in [("read_file", "Read a file"), ("run_tests", "Run tests at path"), ("list_dir", "List a directory")]]

def post(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=120))

def pin_slug(model):
    if MODELS[model]: return MODELS[model]
    eps = post(f"https://openrouter.ai/api/v1/models/{model}/endpoints")["data"]["endpoints"]
    return next(e["tag"].split("/")[0] for e in eps if e["pricing"].get("input_cache_read"))

def build(model, arm, history, tool_results, run_tag):
    sys = SYS if arm != "timestamp" else f"Request {uuid.uuid4()} at {time.time()}. " + SYS
    if model in EXPLICIT:
        sysmsg = {"role": "system", "content": [{"type": "text", "text": sys, "cache_control": {"type": "ephemeral"}}]}
    else:
        sysmsg = {"role": "system", "content": sys}
    if arm == "early_tools":  # newest tool output injected right after system prompt
        msgs = [sysmsg] + [{"role": "user", "content": "Latest tool output: " + tool_results[-1]}] + history if tool_results else [sysmsg] + history
    else:
        msgs = [sysmsg] + history
    if model in EXPLICIT:  # rolling breakpoint on last message
        last = dict(msgs[-1]); last["content"] = [{"type": "text", "text": last["content"], "cache_control": {"type": "ephemeral"}}]
        msgs = msgs[:-1] + [last]
    return msgs

def one_run(model, arm, run, pin):
    global spent
    run_tag = f"{run}-{uuid.uuid4().hex[:6]}"
    history = [{"role": "user", "content": f"[run {run_tag}] Test test_parse_{run} fails in repo r{run}. Fix it. Reply in one sentence per turn."}]
    tool_results, out = [], []
    for t in range(1, TURNS + 1):
        if arm == "pause" and t == 6: time.sleep(PAUSE_S)
        with lock:
            if spent >= BUDGET: return out
        body = {"model": model, "messages": build(model, arm, history, tool_results, run_tag), "tools": TOOLS, "max_tokens": 40, "temperature": 0}
        if arm == "pinned": body["provider"] = {"order": [pin], "allow_fallbacks": False}
        t0 = time.time()
        try: r = post("https://openrouter.ai/api/v1/chat/completions", body)
        except Exception as e:
            out.append({"model": model, "arm": arm, "run": run, "turn": t, "error": str(e)[:200]}); continue
        u = r.get("usage", {}); d = u.get("prompt_tokens_details") or {}
        rec = {"model": model, "arm": arm, "run": run, "turn": t, "latency_s": round(time.time() - t0, 3), "provider": r.get("provider"),
               "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
               "cached_tokens": d.get("cached_tokens", 0) or 0, "cache_write_tokens": d.get("cache_write_tokens", 0) or 0, "cost": u.get("cost", 0) or 0}
        with lock: spent += rec["cost"]
        out.append(rec)
        # deterministic agent transcript: fixed assistant tool call + fixed tool result appended
        res = f"tool output turn {t}: " + ("src/parse.py line %d: value=%d; " % (t * 7, t * 13)) * 60
        tool_results.append(res)
        history += [{"role": "assistant", "content": f"Turn {t}: calling read_file on src/parse.py."},
                    {"role": "user", "content": (res if arm != "early_tools" else f"(tool output {t} moved to top)") + " Continue."}]
    return out

if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    pins = {m: pin_slug(m) for m in MODELS}
    prices = {m["id"]: m["pricing"] for m in post("https://openrouter.ai/api/v1/models")["data"] if m["id"] in MODELS}
    json.dump({"pins": pins, "prices": prices}, open("data/meta.json", "w"), indent=1)
    jobs = [(m, a, r, pins[m]) for m in MODELS for a in ARMS for r in range(RUNS)]
    with ThreadPoolExecutor(25) as ex, open("data/raw.jsonl", "w") as f:
        for res in ex.map(lambda j: one_run(*j), jobs):
            for rec in res: f.write(json.dumps(rec) + "\n")
    print("spent", round(spent, 4), "pins", pins)
