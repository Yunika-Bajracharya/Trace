# Can we use OpenRouter with Claude Code?

Guide read 25 Dec 2026 and again 28 Dec. **The judges now run through OpenRouter and work. Claude Code itself has not been run through it.**

**Yes, it works, but there is a better use for OpenRouter in this project.**

| Use | Verdict |
|---|---|
| Run Claude Code through OpenRouter | Possible. Useful for one shared budget and spending limits. OpenRouter only guarantees it with Anthropic's own models |
| Run our three judges through OpenRouter | **Recommended.** One key reaches Claude, GPT and Gemini, which is what the three-company check needs |

## If we do set up Claude Code later

1. Base URL is `https://openrouter.ai/api`, not `/api/v1`.
2. The OpenRouter key goes in `ANTHROPIC_AUTH_TOKEN`. `ANTHROPIC_API_KEY` must be set to empty, not left out.
3. Settings can live in `.claude/settings.local.json`, which git ignores by default. A project `.env` file is not read.
4. Anyone already signed in to Claude Code must run `/logout` first. That ends their normal sign-in, so do not do it on a
   machine you rely on without planning for it.
5. Check with `/status`.

Usage is paid from OpenRouter credit, not from a Claude subscription.

## For the judges

`trace_labs/llm.py` already takes any OpenAI-style address. It would need two settings: `TRACE_LLM_URL` and `TRACE_LLM_KEY`.
Used on 28 Dec for about 900 calls to Claude, GPT and Gemini with no failed calls.

## Budget

The shared key has $200 for the whole programme. Judging costs about 3.5 cents per finding for all three judges. Claude Code spends from the
same pot, so if anyone uses it that way, give it its own key with its own limit. Keep keys in `.env` or GitHub secrets, never in the repo.

Source: https://openrouter.ai/docs/guides/coding-agents/claude-code-integration
