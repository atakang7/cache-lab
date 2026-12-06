# Verdicts vs HYPOTHESES.md (numbers from RESULTS.md, produced by verify.py)
- H1 baseline >80% hit rate, gap <15 pts: **partly true**. Haiku hits 91% and DeepSeek 89%. GPT-4.1-nano only 65% (served by Azure, 54% at turn 6). Gaps: -4 / +14 / +14 pts.
- H2 timestamp kills caching: **true, the biggest killer**. 0% hits on all three. Haiku and DeepSeek end up costing more than with no caching (-24%, -56%): you pay for cache writes and never read them.
- H3 early tool results drop hit rate to ~50-70%: **false**. Hit rate stayed at 81-91% because the system prompt and tools are most of the prefix. (Limit: only the newest result was moved.)
- H4 free vs pinned: **true for DeepSeek**. Free routing split calls between CoreWeave and DeepInfra: 27% actual savings vs 43% pinned. Pinning OpenAI to `openai` failed with 404 on all 50 calls, because only Azure serves it. Anthropic: no difference.
- H5 pause > TTL: **true for Haiku** (turn-6 hit rate 91% -> 33%). DeepSeek (89%) and nano (54%) unaffected.

Didn't break caching: moving tool results, pinning Anthropic, a 6-min pause on DeepSeek/OpenAI.
Limits: one synthetic task, 3 cheap models, 5 runs, max_tokens=40, one pause.
