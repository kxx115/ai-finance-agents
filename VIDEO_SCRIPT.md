# Demo video script & recording plan (2–4 min, target ≈3:00)

> Honesty rule for the whole video: say "synthetic data, not investment
> advice" out loud in the first 15 seconds and keep it on the end card.
> Never show a real ticker, broker, or price chart.

## Recording setup (5 min prep)

- Terminal: large font (18–20 pt), dark theme, window 1280×720 or larger;
  `cd ai-finance-agents` and clear scrollback before recording.
- Recorder: OBS Studio (free) — one scene: full-screen terminal; second
  scene: editor showing the repo tree. Mic check; record 1080p30, export MP4.
- Pre-run once off-camera so `__pycache__` exists and commands are instant.
- Commands are typed live (not pasted) except the long `analyse` line,
  which may be pasted. No cuts inside a command's output — cuts only
  between beats, so results are visibly real.
- Captions: burn in the narration lines below (or upload SRT); judges
  often watch muted.

## Script (narration + on-screen action)

**0:00–0:20 — Hook + disclaimer.**
On screen: repo tree / README title.
Say: "AI Finance Agents: five agents analyse a portfolio — but the first
agent's job is to say no. Everything here is synthetic data, an
educational demo, not investment advice, and no orders are ever placed."

**0:20–0:50 — Architecture.**
On screen: README architecture diagram, highlight each agent name.
Say: "Compliance gates the request first. Then Data validates a
deterministic synthetic series, Quant does the maths in exact Decimal —
floats are rejected — Risk flags concentration and drawdown, and Report
renders markdown with an audit trail. Compliance then re-scans its own
report."

**0:50–1:40 — Live demo.**
Type: `python3 -m ai_finance demo`
Say (over output): "Sixty days, four invented assets. Weights, cumulative
return 3.55 percent, annualised volatility 7.32, max drawdown 2.45,
VaR 0.83 — all reproducible, same seed, same numbers, fully offline."
Point at: disclaimer line, metrics block, audit trail.

**1:40–2:25 — The gate (the money shot).**
Type: `python3 -m ai_finance check-request "Buy 100 shares now"` → BLOCKED, exit 2.
Type: `python3 -m ai_finance check-request "请帮我买入"` → BLOCKED.
Type: `python3 -m ai_finance check-request "Explain max drawdown"` → ALLOWED.
Say: "Trading instructions are blocked in English and Chinese before
quant ever runs — there's a test proving a blocked request produces no
report at all. Educational questions pass."

**2:25–2:50 — Tests.**
Type: `python3 -m unittest discover -s tests -v` (let it finish on camera).
Say: "Eighteen tests: exact Decimal weights, known-series drawdown and
VaR, bilingual compliance blocking, pipeline order, CLI exit codes."

**2:50–3:10 — Honest close + end card.**
On screen: README "Honest limitations" + disclaimer.
Say: "Limits, honestly: regex guardrails can be paraphrased around,
thresholds are demo constants, and the data is a toy generator. It's a
guardrail-and-arithmetic demo — not a product you'd connect to real
money. Thanks for watching."
End card (3 s): project name + "Synthetic data only — not investment
advice" + repo link.

## Shot checklist before upload

- [ ] Disclaimer audible ≤0:15 and on end card
- [ ] Demo numbers on screen match `examples/demo_output.txt`
- [ ] Both BLOCKED examples and one ALLOWED visible, exit codes shown
- [ ] Test run finishes `Ran 18 tests … OK` on camera
- [ ] Total length 2:00–4:00, captions present, no real tickers/branding
