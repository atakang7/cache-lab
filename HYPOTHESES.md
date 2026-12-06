# Hypotheses (written before the first run, not edited after)

Models: openai/gpt-4.1-nano (automatic), deepseek/deepseek-chat-v3.1 (automatic, multi-provider),
anthropic/claude-haiku-5.5 (explicit cache_control). 10-turn tool loop, ~3k-token system prompt, 5 runs per arm.

Metrics per call: prompt_tokens, cached_tokens, cache_write_tokens, cost, latency, provider.
- hit rate = cached_tokens / prompt_tokens over turns 2-10
- expected savings = pricing math assuming the whole previous prompt is read from cache
- actual savings = 1 - measured cost / cost at full input price

H1 baseline: hit rate > 80% on all three; actual savings within 15 pts of expected.
H2 timestamp in system prompt: hit rate ~0% on all three. Biggest killer.
H3 tool results inserted early: only the system prompt (+tools) is cached; hit rate drops to ~50-70%.
H4 free routing vs pinned: no difference for OpenAI/Anthropic (one provider); DeepSeek free routing loses some hits to provider switches.
H5 pause > TTL (one 6-min pause after turn 5): turn 6 misses on Anthropic (5m TTL); OpenAI/DeepSeek may survive.
