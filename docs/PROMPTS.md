# Prompt library

The prompts this project runs or was built with, in one place, so they can be versioned and
pasted into the CloudCamp portal's Prompt Library (`docs/SUBMISSION.md`). Each entry names the
file that holds the live copy; if they differ, the file wins.

| ID | Prompt | Where it runs | Live copy |
|---|---|---|---|
| P-01 | C2 disruption verdict (system prompt + JSON schema) | Product: local LLM (Ollama, `qwen3:4b`) on the top-K news articles | `packages/c2_trade_news/src/cportal_c2/llm.py` (`SYSTEM`, `SCHEMA`) |
| P-02 | Session 1 kickoff (M0 recon, stops at gate G0) | Building: coding agent, first session | `KICKOFF_PROMPT.md`, Prompt 1 |
| P-03 | Later sessions (one milestone, stop at its gate) | Building: every later session | `KICKOFF_PROMPT.md`, Prompt 2 |
| P-04 | Unblock or correct the agent | Building: when an agent guesses | `KICKOFF_PROMPT.md`, Prompt 3 |
| P-05 | Session start prompt (current) | Building: copy-paste start of a session | `handoff.md` §9 |
| P-06 | Standing brief (rules, decisions, gates) | Building: loaded by every agent session | `AGENTS.md` (imported by `CLAUDE.md`) |

## P-01: C2 disruption verdict

Pattern: role prompt plus a JSON schema enforced by grammar-constrained decoding (Ollama
`format`), temperature 0, `num_ctx` 2048, reasoning off for Qwen3. The model must quote its
evidence word for word; `ground()` drops every field whose quote is not in the article text and
counts it as ungrounded. Versioned as `LLM_VERSION` (`c2-llm-<package version>`), stored on each
`prediction` row. Evaluation: `docs/model-cards/c2-rules-baseline.md` (JSON validity 12/12;
grounding target not met, so the LLM stays a second opinion behind the rules).

System prompt (verbatim):

```text
You read one news item and decide whether it reports a disruption to physical supply chains, ports, shipping, factories or freight (not politics, finance or crime in general). Quote evidence word for word from the text; use an empty string when the text has none.
```

User message: the article's title and snippet only (`article_text()`), never the full article
(copyright, C2 §11).

Output schema (fields): `is_supply_chain_disruption` (boolean), `event_type` (one of the
`DisruptionType` values), `event_type_evidence`, `locations` (strings), `status`
(`reported | ongoing | resolved`), `status_evidence`, `duration_text`. Required: the first five.

## P-02 to P-06: building prompts

These steer the coding agents that built the platform: a short standing brief (`AGENTS.md`, kept
under 12k characters on purpose) with a retrieval map that tells the agent which brief file to
load for each task, plus session prompts that restate the goal with requirement IDs, ask at most
four questions with a recommendation each, and stop at review gates. Copy the text from the live
copies listed above.
