# Verdicts vs HYPOTHESES.md (numbers from RESULTS.md, produced by verify.py)

**Main finding (not in the hypotheses):** for DeepSeek, the provider OpenRouter picked changed the bill more than caching did. CoreWeave and DeepInfra hit the cache at the same rate (85-92%), but CoreWeave charged about 1.7x more per prompt token with caching ($0.24 vs $0.14 per 1M) and 2x more without it ($0.50 vs $0.25). OpenRouter lists $0.25.

- H1 baseline >80% hit rate, gap <15 pts: **partly true**. Haiku 91%, DeepSeek 89%, gpt-4.1-nano 65%. DeepSeek's 14-pt gap is provider price, not missed cache hits (see "By provider" in RESULTS.md).
- H2 timestamp kills caching: **true**. 0% hits on all three. Haiku costs 24% more than no caching because it pays the cache-write premium every turn and never reads the cache back. DeepSeek's -56% is a different cause: DeepSeek has no write premium, and the "no cache" baseline uses the $0.25 list price while CoreWeave charged $0.50.
- H3 early tool results drop hit rate to ~50-70%: **not tested fairly**. The arm moved only the newest tool result and dropped older ones from the history, so the prompt was mostly system prompt + tools. No conclusion.
- H4 free vs pinned: **false as stated**. DeepSeek's hit rate was the same with free routing (88%) and pinned to DeepInfra (90%). Pinned saved more (43% vs 27%) only because it avoided CoreWeave's higher price. Pinning gpt-4.1-nano to `openai` failed on all 50 calls (404: only Azure serves it). Anthropic: no difference.
- H5 pause > TTL: **true for Haiku** (turn-6 hit rate 91% -> 33%). DeepSeek and nano unaffected.

**Treat with caution:** gpt-4.1-nano's baseline (65%) hit the cache less than arms meant to hurt it (77-81%), and turn 1 often hit because concurrent runs share a system prompt. With 5 runs, nano differences are noise.

Limits: one synthetic task, 3 cheap models, 5 runs per arm, max_tokens=40, one pause, provider mix decided by OpenRouter at run time.
