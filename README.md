<img width="1920" height="1280" alt="image" src="https://github.com/user-attachments/assets/c4f2623b-db1c-44d6-9926-57666f5ca53a" />


# random_claims.py — Random Claims for Technology Novelty (VoidForge + DeepSeek Conjunction)

**Separate from `pazuzu_ontology_bot.py`, `pazuzu_optimization_bot.py`, `chaos_axiom_boy.py`.**
Same Stage 2.9 rule — **model proposes, checker disposes. PROPOSES ONLY.**

## Conjunction — VoidForge API + DeepSeek API, used TOGETHER (v2.9.2)

| Side | Does | API |
| --- | --- | --- |
| **DeepSeek PROPOSES** | Generates random tech claims (JSON batch) + analysis enrichment | `POST https://api.deepseek.com/v1/chat/completions` — model `deepseek-chat` (or `deepseek-reasoner`) |
| **VoidForge DISPOSES** | Verifies top claims, fetches axioms for novelty comparison | `GET /api/v1/axioms`, `POST /api/v1/verify` on `https://voidforge.ghostmesh.ca` |

Modes (auto-detected, logged every run):
- **vf+deepseek** — full conjunction
- **vf-only** — local generation, VoidForge verify (DeepSeek key missing)
- **deepseek-only** — DeepSeek generation, local verify (`--no-voidforge`)
- **offline** — local generation + local verify (both missing / unreachable). Never fabricates a pass.

### Keys — ENV only, never commit them
```bash
export VF_API_KEY="VF-DEMO-PUBLIC-2026"   # public demo default — override with your own VoidForge key
export DEEPSEEK_API_KEY="sk-..."          # REQUIRED for DeepSeek mode — no default
export DEEPSEEK_MODEL="deepseek-chat"     # or deepseek-reasoner
./random_claims.sh once --topk 10
./random_claims.sh loop --generations 20 --batch 12
```
Or pass per-run: `./random_claims.sh once --vf-api-key KEY --deepseek-api-key KEY --deepseek-model deepseek-chat`

Keys are **masked in all logs / reports** (`VF-D...26`, `sk-f...st`). Full keys never appear in `status`, `coverage`, or report files. Rate limits respected: VoidForge keyed 600/min (anon 120/min) — bot caps at 550/min; DeepSeek capped at 40/min.

Fallbacks: if DeepSeek returns invalid JSON / errors, batch falls back to local templates. If VoidForge is unreachable, `voidforge_verified` is `None` (not a pass), and the loop continues on local ledger.

## What it does

Generate **RANDOM** claims, score them on **Novelty / Continuation / Alien-ness**, focus on **Technology Novelty + Analysis**, meant for **LOOPING to find ALL forms** of technological novelty.

## 144 forms = 12 families × 12 forms

**Families:** compute, ai_cognition, quantum, energy, materials, biotech, robotics, space, comms, storage, interfaces, security

**Forms:** new_substrate, new_architecture, new_algorithm, new_interface, new_energy, new_fabrication, new_sensing, new_actuation, new_protocol, new_verification, new_hybrid, new_self_improving

Loop goal: cover **144/144**. Each run does 1/3 fresh random + 1/3 continuations of elites + 1/3 jumps to uncovered forms.

## Scores (per claim)

- **Novelty:** `1 - max Jaccard vs ledger` — how unlike anything seen before
- **Continuation:** sweet spot 0.25–0.65 Jaccard vs parent = continues but adds something. Too identical or too unrelated = low. No parent = neutral 0.5.
- **Alien-ness:** alien / xeno keyword hits + hybrid bonus (two families in one claim)
- **Tech Novelty:** `1.0` if family×form uncovered, decays as that form gets examples
- **Falsifiability:** has benchmark / measure / test / counterexample?
- **Feasibility (heuristic):** concrete mechanism + concrete scale = more testable
- **Composite:** weighted `novelty 0.28 + continuation 0.18 + alienness 0.18 + tech_novelty 0.22 + falsifiability 0.14`, +0.08 bonus for uncovered form

## Analysis (per claim)

Every top claim gets:
- Why novel (nearest neighbour similarity)
- Tech novelty (how many prior examples of that family×form)
- Continuation read (what parent it continues)
- Alien read (what twist drives alienness)
- Falsifier check, feasibility, risk, next step, verdict KEEP / DROP / MUTATE

## Quick start
```bash
export DEEPSEEK_API_KEY="sk-..."  # for full conjunction; without it, runs vf-only / offline
chmod +x random_claims.sh
./random_claims.sh install
./random_claims.sh once --topk 10 --seed 298 --batch 12
./random_claims.sh loop --generations 20 --batch 12 --topk 10
./random_claims.sh loop-all --batch 12        # loops up to 30 gens or until 144/144
./random_claims.sh coverage                   # see covered / uncovered forms
./random_claims.sh generate --family quantum --form new_hybrid
./random_claims.sh analyze --claim "If we build a new architecture for a neuromorphic chip..."
./random_claims.sh score --claim "If we build a new architecture for a neuromorphic chip..."
./random_claims.sh selftest
./random_claims.sh status
```

Direct Python (no shell):
```bash
python3 random_claims.py --once --topk 10 --seed 298
python3 random_claims.py --loop --generations 10 --batch 12
python3 random_claims.py --coverage
```

## Files
- `random_claims.py` — engine, stdlib only
- `random_claims.sh` — launcher
- Separate state: `random_claims_config.json`, `random_claims_ledger.json`, `random_claims_state.json`, `RANDOM_CLAIMS_TechNovelty_Report.md`, `random_claims_top.json`

## Safety
- Never runs `sysctl`, `swapon`, `swapoff`, `mkswap`, `dd`, `rm -rf`, `sudo`. Never touches swap/system.
- **Alien ≠ true:** novelty / alienness measure *newness*, not truth. Verification is local consensus only.
- Reports are proposal lists. Human reviews, benchmarks, then applies manually.


## Dynamic Templates + Efficiency + Memory Crystals + Ontology (v2.9.2)

**12 dynamic templates:** conditional, comparative, pareto, constraint_first, hybrid, recursive, observer, tradeoff, scale_jump, failure, cascade, combination. Each claim picks a template + mechanism + efficiency gain + constraint + tradeoff + alien twist. 1 in 3 local claims is efficiency-first.

**Efficiency scoring:** `score_efficiency()` reads claimed savings, gain magnitude (2x / 70% / 10x), Pareto phrasing (same quality, less resource), hard constraints, and tradeoffs. Efficiency is a composite weight (0.18) with a novelty+efficiency bonus.

```bash
./random_claims.sh generate --template pareto
./random_claims.sh generate --efficiency
python3 random_claims.py --generate --template cascade
```

**Persistence:** atomic saves (temp + replace), `random_claims_backups/<timestamp>/` snapshots, append-only `random_claims_log.jsonl` (human log + structured events), separate files for crystals / template stats / ontology.

**Adaptability:** `adapt()` after every run — pass-rate moves the threshold (0.50-0.75), efficiency weight nudges from passed efficiency, template choice is epsilon-greedy + UCB (explore 25%, exploit best + uncertainty).

**24 memory crystals** (`random_claims_memory_crystals.json`): crystallize / recall / fuse / mutate / score / prune / index / summarize / find gaps / seed / link / rank / decay / refresh / dedupe / export / import / to-claim / lineage / efficiency / novelty / ontology / suggest / snapshot. Every passed claim crystallizes, decays 0.98/run, prunes below utility 0.15, caps at 144.

```bash
./random_claims.sh crystals
./random_claims.sh ontology
./random_claims.sh adapt
```

**Ontology:** families x forms x templates x resources x twists as nodes + edges, rebuilt every run into `random_claims_ontology.json`, shown in report + `analyze_claim()` as `ontology` nodes/edges.

**Better logging / analysis:** `log_event(event, ...)` writes JSONL + human log. Report adds Template Performance, Efficiency Analysis, Trends, Ontology, Crystal Vault, Crystal Suggestion.
