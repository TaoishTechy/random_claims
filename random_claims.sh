#!/usr/bin/env bash
# random_claims.sh — Random Claims for Technology Novelty launcher, Stage 2.9 companion
# SEPARATE from pazuzubot.sh, pazuzu_optbot.sh, chaosbot.sh
# Mission: Random claims -> Novelty / Continuation / Alien-ness -> Technology Novelty + Analysis -> Loop to find ALL 144 forms
# CONJUNCTION: DeepSeek PROPOSES (generates claims + analysis), VoidForge DISPOSES (verifies + fetches axioms)
# Rule: model proposes, checker disposes. PROPOSES ONLY.
# Keys from ENV only: VF_API_KEY (default public demo VF-DEMO-PUBLIC-2026) + DEEPSEEK_API_KEY (required for DeepSeek mode). Never print full keys.
set -u
VERSION="2.9.2-random-vf-deepseek-dynamic-crystal"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
BOT_PY=""
for cand in "$SCRIPT_DIR/random_claims.py" "./random_claims.py"; do if [ -f "$cand" ]; then BOT_PY="$cand"; break; fi; done
TOPK="${TOPK:-10}"; GENERATIONS="${GENERATIONS:-1}"; SEED="${SEED:-298}"; BATCH="${BATCH:-12}"; BASE_DIR="${BASE_DIR:-$SCRIPT_DIR}"
VF_BASE="${VF_BASE:-https://voidforge.ghostmesh.ca}"
VF_API_KEY="${VF_API_KEY:-${VOIDFORGE_API_KEY:-VF-DEMO-PUBLIC-2026}}"
DEEPSEEK_API_KEY="${DEEPSEEK_API_KEY:-${DEEPSEEK_API_TOKEN:-}}"
DEEPSEEK_MODEL="${DEEPSEEK_MODEL:-deepseek-chat}"
FAMILY="${FAMILY:-}"; FORM="${FORM:-}"; TEMPLATE="${TEMPLATE:-}"; EFFICIENCY="${EFFICIENCY:-}"
CLAIM="${CLAIM:-If we build a new architecture for a neuromorphic chip by tiling the workload, then it cuts latency on a laptop CPU with a xenomorphic twist, falsifiable by benchmark vs baseline on the same hardware.}"
green(){ printf '\033[32m%s\033[0m\n' "$*"; }; yellow(){ printf '\033[33m%s\033[0m\n' "$*"; }; red(){ printf '\033[31m%s\033[0m\n' "$*" >&2; }
die(){ red "ERROR: $*"; exit 1; }
need_python(){ command -v python3 >/dev/null 2>&1 || die "python3 not found."; [ -n "$BOT_PY" ] || die "random_claims.py not found next to random_claims.sh."; }
show_help(){
  cat <<EOF
Random Claims — Technology Novelty  v$VERSION
Scores every random claim on: Novelty / Continuation / Alien-ness + Tech Novelty + Analysis
Loop goal: cover ALL 144 forms = 12 families x 12 novelty forms

Usage:
  ./random_claims.sh help
  ./random_claims.sh once [--topk N] [--seed N] [--batch N]
  ./random_claims.sh loop [--generations N] [--batch N] [--topk N]   # <-- meant for looping
  ./random_claims.sh loop-all [--batch N]                           # loop until 144/144 or 30 gens
  ./random_claims.sh generate [--family quantum] [--form new_hybrid] [--template pareto] [--efficiency]
  ./random_claims.sh crystals
  ./random_claims.sh ontology
  ./random_claims.sh adapt
  ./random_claims.sh analyze --claim "Your claim here"
  ./random_claims.sh score --claim "Your claim here"
  ./random_claims.sh coverage
  ./random_claims.sh status
  ./random_claims.sh selftest
  ./random_claims.sh report
  ./random_claims.sh backup
  ./random_claims.sh clean
  ./random_claims.sh install

Env: TOPK=10 GENERATIONS=1 SEED=298 BATCH=12 BASE_DIR=. FAMILY= FORM= CLAIM="..."
Conjunction (ENV):
  VF_API_KEY=VF-DEMO-PUBLIC-2026            # public demo default — override with your VoidForge key
  DEEPSEEK_API_KEY=sk-...                    # REQUIRED for DeepSeek proposes — no default, never commit it
  DEEPSEEK_MODEL=deepseek-chat               # or deepseek-reasoner
  Flags: --vf-api-key KEY --deepseek-api-key KEY --deepseek-model MODEL --no-deepseek --no-voidforge

Modes:
  vf+deepseek  DeepSeek proposes, VoidForge disposes (full conjunction)
  vf-only      Local generation, VoidForge verify (DEEPSEEK_API_KEY missing)
  deepseek-only DeepSeek generation, local verify (--no-voidforge)
  offline      Local generation + local verify (both disabled / unreachable)"

Separate files (never overwrites other bots):
  random_claims_config.json  random_claims_ledger.json  random_claims_state.json
  RANDOM_CLAIMS_TechNovelty_Report.md  random_claims_top.json  CHANGELOG_RANDOM.md
  random_claims_memory_crystals.json  random_claims_template_stats.json
  random_claims_ontology.json  random_claims_log.jsonl  random_claims_backups/

Safety: PROPOSES ONLY. Alien != true. Human reviews, benchmarks, then applies manually.
EOF
}
do_install(){ need_python; chmod +x "$SCRIPT_DIR/random_claims.sh" 2>/dev/null || true; mkdir -p "$BASE_DIR"; green "OK: python3 $(python3 --version 2>&1) | bot=$BOT_PY | base=$BASE_DIR | seed=$SEED batch=$BATCH"; echo "  VoidForge: $VF_BASE key=${VF_API_KEY:0:4}...${VF_API_KEY: -2}"; if [ -n "$DEEPSEEK_API_KEY" ]; then echo "  DeepSeek: model=$DEEPSEEK_MODEL key=${DEEPSEEK_API_KEY:0:4}...${DEEPSEEK_API_KEY: -2} (masked)"; else yellow "  DeepSeek: NOT SET — will run vf-only / offline. Set DEEPSEEK_API_KEY to enable full conjunction."; fi; }
do_status(){ need_python; echo "Random Claims Stage $VERSION"; echo "bot: $BOT_PY"; echo "base: $BASE_DIR"; echo "topk=$TOPK generations=$GENERATIONS seed=$SEED batch=$BATCH"; for f in random_claims_config.json random_claims_ledger.json random_claims_state.json RANDOM_CLAIMS_TechNovelty_Report.md random_claims_top.json; do if [ -f "$BASE_DIR/$f" ]; then echo "  present: $f ($(wc -c < "$BASE_DIR/$f" | tr -d ' ') bytes)"; else echo "  missing (optional): $f"; fi; done; python3 "$BOT_PY" --base-dir "$BASE_DIR" --status 2>/dev/null || true; }
run_bot(){ need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --seed "$SEED" --topk "$TOPK" --generations "$GENERATIONS" --batch "$BATCH" "$@"; }
CMD="${1:-help}"; shift || true
while [ $# -gt 0 ]; do case "$1" in --topk) TOPK="$2"; shift 2;; --generations) GENERATIONS="$2"; shift 2;; --seed) SEED="$2"; shift 2;; --batch) BATCH="$2"; shift 2;; --family) FAMILY="$2"; shift 2;; --form) FORM="$2"; shift 2;; --claim) CLAIM="$2"; shift 2;; --base-dir) BASE_DIR="$2"; shift 2;; --vf-base) VF_BASE="$2"; shift 2;; --vf-api-key) VF_API_KEY="$2"; shift 2;; --deepseek-api-key) DEEPSEEK_API_KEY="$2"; shift 2;; --deepseek-model) DEEPSEEK_MODEL="$2"; shift 2;; --template) TEMPLATE="$2"; shift 2;; --efficiency) EFFICIENCY=1; shift;; *) break;; esac; done
case "$CMD" in
  help|--help|-h) show_help;;
  install) do_install;;
  status) do_status;;
  selftest) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --selftest "$@";;
  once|run) run_bot --once "$@";;
  loop) run_bot --loop "$@";;
  loop-all) need_python; python3 "$BOT_PY" --base-dir "$BASE_DIR" --seed "$SEED" --topk "$TOPK" --batch "$BATCH" --generations 30 --loop "$@";;
  generate) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --seed "$SEED" --generate ${FAMILY:+--family "$FAMILY"} ${FORM:+--form "$FORM"} ${TEMPLATE:+--template "$TEMPLATE"} ${EFFICIENCY:+--efficiency} "$@";;
  analyze) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --seed "$SEED" --analyze --claim "$CLAIM" "$@";;
  score) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --seed "$SEED" --score --claim "$CLAIM" "$@";;
  crystals) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --crystals "$@";;
  ontology) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --ontology "$@";;
  adapt) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --adapt "$@";;
  coverage) need_python; VF_BASE="$VF_BASE" VF_API_KEY="$VF_API_KEY" DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" DEEPSEEK_MODEL="$DEEPSEEK_MODEL" python3 "$BOT_PY" --base-dir "$BASE_DIR" --coverage "$@";;
  report) run_bot --once "$@"; if [ -f "$BASE_DIR/RANDOM_CLAIMS_TechNovelty_Report.md" ]; then green "Report: $BASE_DIR/RANDOM_CLAIMS_TechNovelty_Report.md"; cat "$BASE_DIR/RANDOM_CLAIMS_TechNovelty_Report.md"; fi;;
  backup) TS="$(date +%Y%m%d_%H%M%S)"; mkdir -p "$BASE_DIR/backups"; tar -czf "$BASE_DIR/backups/random_claims_backup_${TS}.tar.gz" -C "$BASE_DIR" random_claims_config.json random_claims_ledger.json random_claims_state.json RANDOM_CLAIMS_TechNovelty_Report.md random_claims_top.json 2>/dev/null || true; green "Backup: $BASE_DIR/backups/random_claims_backup_${TS}.tar.gz";;
  clean) yellow "Clean removes generated reports only — ledger/state/config kept. Continue? [y/N]"; read -r ans; case "$ans" in y|Y|yes|YES) rm -f "$BASE_DIR/RANDOM_CLAIMS_TechNovelty_Report.md" "$BASE_DIR/random_claims_top.json"; green "Cleaned reports.";; *) echo "Aborted.";; esac;;
  *) red "Unknown command: $CMD"; show_help; exit 2;;
esac
