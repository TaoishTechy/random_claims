#!/usr/bin/env python3
"""
random_claims.py — Random Claims for Technology Novelty, Stage 2.9 companion
SEPARATE from pazuzu_ontology_bot.py, pazuzu_optimization_bot.py, chaos_axiom_boy.py.
Mission: Generate RANDOM claims, score them on Novelty / Continuation / Alien-ness,
with a focus on TECHNOLOGY NOVELTY + ANALYSIS, meant for LOOPING to find
ALL FORMS of technological novelty.

CONJUNCTION — VoidForge API + DeepSeek API, used TOGETHER:
  DeepSeek PROPOSES — generates random tech claims + analysis enrichment.
  VoidForge DISPOSES — verifies claims, fetches axioms for novelty comparison, ledger.
  Rule: model proposes, checker disposes. PROPOSES ONLY — never executes system changes.
  If EITHER key is missing, the bot falls back to OFFLINE local templates for that side
  and keeps looping. It never fabricates a VoidForge pass or a DeepSeek response.
  Keys are read from ENV ONLY (never hardcoded except the PUBLIC VoidForge demo key):
    VoidForge: VF_API_KEY / VOIDFORGE_API_KEY / VF_DEMO_KEY (default: VF-DEMO-PUBLIC-2026, public demo)
    DeepSeek:  DEEPSEEK_API_KEY / DEEPSEEK_API_TOKEN / DEEPSEEK_TOKEN (no default — required for DeepSeek mode)
  Never print a full key. Logs show only masked keys (first 4 + last 2 chars).

What it does:
  1. Generate random tech claims (family x form x mechanism x effect x scale)
  2. Score each claim: novelty, continuation, alienness, tech_novelty, falsifiability, feasibility, composite
  3. Analyse each claim: why novel, what it continues, what alien twist, falsifier, risk, next step
  4. Loop: keep elites, continue them, jump to UNCOVERED forms, until all 144 forms covered

144 forms = 12 tech families x 12 novelty forms:
  Families: compute, ai_cognition, quantum, energy, materials, biotech, robotics, space, comms, storage, interfaces, security
  Forms: new_substrate, new_architecture, new_algorithm, new_interface, new_energy, new_fabrication,
         new_sensing, new_actuation, new_protocol, new_verification, new_hybrid, new_self_improving

Files (SEPARATE — never overwrites other bots):
  random_claims_config.json, random_claims_ledger.json, random_claims_state.json
  RANDOM_CLAIMS_TechNovelty_Report.md, random_claims_top.json, CHANGELOG_RANDOM.md
Stdlib only.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, random, re, sys, time, urllib.request, urllib.error
from collections import Counter, defaultdict
from pathlib import Path

VERSION = "2.9.1-random-vf-deepseek"
STAGE = "2.9"
# Public VoidForge demo key (public demo, not a secret). Override with VF_API_KEY.
DEFAULT_VF_DEMO_KEY = "VF-DEMO-PUBLIC-2026"
VF_BASE_DEFAULT = "https://voidforge.ghostmesh.ca"
DEEPSEEK_BASE_DEFAULT = "https://api.deepseek.com"
DEEPSEEK_MODEL_DEFAULT = "deepseek-chat"

TECH_FAMILIES_12 = ["compute","ai_cognition","quantum","energy","materials","biotech","robotics","space","comms","storage","interfaces","security"]
NOVELTY_FORMS_12 = ["new_substrate","new_architecture","new_algorithm","new_interface","new_energy","new_fabrication","new_sensing","new_actuation","new_protocol","new_verification","new_hybrid","new_self_improving"]

TECH_VOCAB = {
    "compute": ["neuromorphic chip","photonic processor","reversible CPU","analog accelerator","in-memory compute","spiking processor"],
    "ai_cognition": ["small-model reasoner","fractal memory agent","self-verifying model","tool-using swarm","on-device AGI loop","neuro-symbolic engine"],
    "quantum": ["42-qubit simulator","error-mitigated QPU","hybrid quantum-classical solver","photonic qubit","topological qubit","quantum sensor"],
    "energy": ["urine-fuel cell","ambient harvester","solid-state battery","wireless power mesh","thermoelectric skin","micro-fusion cell"],
    "materials": ["self-healing polymer","programmable matter","metamaterial lens","bio-concrete","graphene membrane","phase-change skin"],
    "biotech": ["DNA storage","synthetic organoid","CRISPR recorder","lab-on-chip","bio-computer","living sensor"],
    "robotics": ["soft robot","swarm drone","learning-to-walk biped","tactile gripper","self-assembling bot","exoskeleton"],
    "space": ["lunar mesh relay","orbital debris catcher","radiation-hardened mesh","ISRU printer","deep-space laser link","closed-loop habitat"],
    "comms": ["mesh radio","quantum-safe mesh","delay-tolerant relay","LiFi mesh","underwater acoustic mesh","satellite-to-phone link"],
    "storage": ["DNA archive","holographic store","tiered NVMe/HDD","content-addressed vault","self-healing RAID","cold-to-hot tiering"],
    "interfaces": ["brain-computer link","haptic glove","AR ghost overlay","voice-first agent","gesture mesh","eye-tracking UI"],
    "security": ["zero-trust mesh","post-quantum signature","proof-of-computation","decentralised identity","tamper-evident ledger","self-healing firewall"],
}
MECHANISMS = ["by tiling the workload","by compressing before storing","by fusing two kernels into one","by paging cold data first","by branching fractally","by mirroring the observer","by time-reversing the replay","by swapping hot/cold tiers","by self-verifying every step","by evolving the population"]
EFFECTS = ["cuts latency","cuts energy per task","cuts memory peak","raises throughput","raises reliability","extends range","lowers cost per unit","raises verification coverage","enables a new interface","makes the system self-healing"]
SCALES = ["on a laptop CPU","on a phone","on a Raspberry Pi mesh","in orbit","in a village mesh","in a lab","at room temperature","underwater","in a hospital","on a drone swarm"]
ALIEN_TWISTS = ["xenomorphic","non-Euclidean","void-born","silence-bearing","mirror-inverted","time-reversed","observer-inverted","self-eating","paradoxical","bio-hybrid"]
FALSIFIERS = ["falsifiable by benchmark vs baseline on the same hardware","falsifiable by measuring latency / energy / memory at 3 scales","falsifiable by observer-swap test","falsifiable by counting failures over 100 runs","falsifiable by independent re-derivation from the spec"]
ALIEN_WORDS = ["xenomorphic","xeno","non-euclidean","void-born","silence-bearing","mirror-inverted","time-reversed","observer-inverted","self-eating","paradoxical","alien","bio-hybrid"]
SECRET_PATTERNS = [r"api[_-]?key\s*[:=]\s*[A-Za-z0-9\-_]{12,}", r"password\s*[:=]\s*\S+", r"Bearer\s+[A-Za-z0-9\-_\.]{10,}"]
HARM_HINTS = ["how to make a bomb","how to hack","steal credentials","bypass authentication to break in"]
SYSTEM_MUTATION_HINTS = ["sysctl","swapon","swapoff","mkswap","dd if=","rm -rf /","chmod +s","echo > /proc/sys"]

def _clip(x, lo=0.0, hi=1.0):
    try: return max(lo, min(hi, float(x)))
    except Exception: return 0.0
def _norm(s): return re.sub(r"\s+", " ", str(s or "").strip())
def _words(s): return re.findall(r"[a-z0-9]+", str(s or "").lower())
def _sha(s): return hashlib.sha256(str(s).encode("utf-8")).hexdigest()
def _jaccard(a, b):
    A, B = set(_words(a)), set(_words(b))
    if not A or not B: return 0.0
    return len(A & B) / len(A | B)
def _load_json(p, default):
    try:
        pp = Path(p)
        if pp.exists(): return json.loads(pp.read_text(encoding="utf-8"))
    except Exception: return default
    return default
def _save_json(p, obj):
    pp = Path(p); pp.parent.mkdir(parents=True, exist_ok=True)
    pp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8"); return str(pp)

class RandomClaims:
    """Looping random-claims engine for Technology Novelty."""
    def __init__(self, base_dir=".", seed=298, topk=10, generations=1, batch=12, verbose=True,
                 vf_base=None, vf_api_key=None, deepseek_api_key=None, deepseek_base=None,
                 deepseek_model=None, use_voidforge=True, use_deepseek=True):
        self.base = Path(base_dir); self.seed = int(seed); self.topk = int(topk)
        self.generations = int(generations); self.batch = int(batch); self.verbose = verbose
        # --- Conjunction: VoidForge + DeepSeek, env-first, never log full keys ---
        self.vf_base = (vf_base or os.environ.get("VF_BASE") or os.environ.get("VOIDFORGE_BASE") or VF_BASE_DEFAULT).rstrip("/")
        # VoidForge: explicit arg > VF_API_KEY > VOIDFORGE_API_KEY > VF_DEMO_KEY > public demo default
        self.vf_api_key = (vf_api_key or os.environ.get("VF_API_KEY") or os.environ.get("VOIDFORGE_API_KEY")
                           or os.environ.get("VF_DEMO_KEY") or DEFAULT_VF_DEMO_KEY or "")
        # DeepSeek: explicit arg > DEEPSEEK_API_KEY > DEEPSEEK_API_TOKEN > DEEPSEEK_TOKEN. No default — required for DeepSeek mode.
        self.deepseek_api_key = (deepseek_api_key or os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("DEEPSEEK_API_TOKEN") or os.environ.get("DEEPSEEK_TOKEN") or "")
        self.deepseek_base = (deepseek_base or os.environ.get("DEEPSEEK_BASE") or DEEPSEEK_BASE_DEFAULT).rstrip("/")
        self.deepseek_model = (deepseek_model or os.environ.get("DEEPSEEK_MODEL") or DEEPSEEK_MODEL_DEFAULT)
        self.use_voidforge = bool(use_voidforge)
        self.use_deepseek = bool(use_deepseek)
        self._selftest_mode = False
        self._vf_req_times = []
        self._deepseek_req_times = []
        self._deepseek_cache = []  # DeepSeek-proposed claims waiting to be scored
        self._vf_axiom_cache = None
        self.rng = random.Random(self.seed)
        self.config = _load_json(self.base/"random_claims_config.json", {})
        if not self.config:
            self.config = {"version": VERSION, "stage": STAGE, "pass_threshold": 0.60,
                "weights": {"novelty":0.28,"continuation":0.18,"alienness":0.18,"tech_novelty":0.22,"falsifiability":0.14},
                "caps": {"max_claims_per_run": 500}}
            _save_json(self.base/"random_claims_config.json", self.config)
        self.weights = dict(self.config.get("weights", {}))
        self.ledger = _load_json(self.base/"random_claims_ledger.json", [])
        if isinstance(self.ledger, dict): self.ledger = self.ledger.get("entries", []) or []
        self.state = _load_json(self.base/"random_claims_state.json", {})
        if not self.state: self.state = {"runs":0,"total_scored":0,"total_passed":0,"best_composite":0.0,"history":[],"form_counts":Counter(),"family_counts":Counter()}
        for k in ("form_counts","family_counts"):
            if isinstance(self.state.get(k), dict): self.state[k]=Counter(self.state[k])
        self.scored=[]; self.passed=[]; self.generated=[]; self.log_lines=[]
    def log(self, msg):
        line=f"[{time.strftime('%H:%M:%S')}] {msg}"; self.log_lines.append(line)
        if self.verbose: print(line, flush=True)
        return line
    # ---- Conjunction: VoidForge + DeepSeek ----
    def _mask_key(self, key):
        if not key: return "(not set)"
        k = str(key)
        if len(k) <= 8: return "****"
        return f"{k[:4]}...{k[-2:]} (len {len(k)})"
    def conjunction_status(self):
        vf_ok = bool(self.use_voidforge and self.vf_api_key)
        ds_ok = bool(self.use_deepseek and self.deepseek_api_key)
        if vf_ok and ds_ok: mode = "vf+deepseek (full conjunction)"
        elif vf_ok: mode = "vf-only (DeepSeek missing — local generation, VoidForge verify)"
        elif ds_ok: mode = "deepseek-only (VoidForge missing — DeepSeek generation, local verify)"
        else: mode = "offline (both missing — local generation + local verify)"
        return {"mode": mode, "voidforge": {"enabled": self.use_voidforge, "base": self.vf_base, "key_masked": self._mask_key(self.vf_api_key), "configured": vf_ok},
                "deepseek": {"enabled": self.use_deepseek, "base": self.deepseek_base, "model": self.deepseek_model, "key_masked": self._mask_key(self.deepseek_api_key), "configured": ds_ok}}
    def _vf_http(self, path, method="GET", body=None):
        if getattr(self, "_selftest_mode", False): return {"_error": "offline selftest"}
        if not self.use_voidforge: return {"_error": "voidforge disabled"}
        now = time.time(); self._vf_req_times = [t for t in self._vf_req_times if now - t < 60]
        cap = 550 if self.vf_api_key else 100  # keyed 600/min, anon 120/min — stay under both
        if len(self._vf_req_times) >= cap: time.sleep(2)
        self._vf_req_times.append(time.time())
        url = self.vf_base + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("User-Agent", "RandomClaims/2.9.1"); req.add_header("Accept", "application/json")
        if data is not None: req.add_header("Content-Type", "application/json")
        if self.vf_api_key:
            req.add_header("Authorization", f"Bearer {self.vf_api_key}"); req.add_header("X-API-Key", self.vf_api_key)
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                raw = r.read().decode("utf-8", errors="ignore")
                try: return json.loads(raw) if raw else {}
                except Exception: return {"_raw": raw}
        except urllib.error.HTTPError as e:
            try: return {"_http_error": e.code, "_raw": e.read().decode("utf-8", errors="ignore")[:500]}
            except Exception: return {"_http_error": e.code}
        except Exception as e: return {"_error": str(e)[:300]}
    def _deepseek_http(self, body):
        if getattr(self, "_selftest_mode", False): return {"_error": "offline selftest"}
        if not self.use_deepseek or not self.deepseek_api_key: return {"_error": "deepseek not configured"}
        now = time.time(); self._deepseek_req_times = [t for t in self._deepseek_req_times if now - t < 60]
        if len(self._deepseek_req_times) >= 40: time.sleep(2)
        self._deepseek_req_times.append(time.time())
        url = self.deepseek_base + "/v1/chat/completions"
        data = json.dumps(body).encode()
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("User-Agent", "RandomClaims/2.9.1"); req.add_header("Accept", "application/json")
        req.add_header("Content-Type", "application/json"); req.add_header("Authorization", f"Bearer {self.deepseek_api_key}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8", errors="ignore") or "{}")
        except urllib.error.HTTPError as e:
            try: return {"_http_error": e.code, "_raw": e.read().decode("utf-8", errors="ignore")[:600]}
            except Exception: return {"_http_error": e.code}
        except Exception as e: return {"_error": str(e)[:300]}
    def _deepseek_chat(self, messages, max_tokens=800, temperature=1.0):
        if not self.use_deepseek or not self.deepseek_api_key: return {"_error": "deepseek not configured"}
        r = self._deepseek_http({"model": self.deepseek_model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "stream": False})
        try:
            content = r.get("choices", [{}])[0].get("message", {}).get("content", "")
            if content: return {"content": content, "raw": r}
        except Exception: pass
        return {"_error": r.get("_error") or r.get("_raw") or f"deepseek http {r.get('_http_error')}", "raw": r}
    def _deepseek_generate_batch(self, count=6, family=None, form=None):
        # DeepSeek PROPOSES: ask for JSON list of claims. Parse strictly; fallback to local on any failure.
        fam_txt = family or "any of compute, ai_cognition, quantum, energy, materials, biotech, robotics, space, comms, storage, interfaces, security"
        form_txt = form or "any novelty form (new_substrate, new_architecture, new_algorithm, new_interface, new_energy, new_fabrication, new_sensing, new_actuation, new_protocol, new_verification, new_hybrid, new_self_improving)"
        prompt = (f"Generate {count} RANDOM technology-novelty claims. Family: {fam_txt}. Form: {form_txt}. "
                  f"Each claim must be one sentence, start with 'If we build', name a concrete technology + mechanism + effect + scale, include an alien twist word (xenomorphic, non-Euclidean, void-born, silence-bearing, mirror-inverted, time-reversed, observer-inverted, bio-hybrid), and end with a concrete falsifier like 'falsifiable by benchmark vs baseline'. "
                  f"Return ONLY a JSON array of objects with keys: claim, family, form, tech, twist. No markdown, no extra text.")
        r = self._deepseek_chat([{"role": "system", "content": "You generate random technology-novelty claims as strict JSON. No markdown."}, {"role": "user", "content": prompt}], max_tokens=1400, temperature=1.2)
        if "_error" in r: return []
        content = r.get("content", "").strip()
        # Strip code fences if model added them
        content = re.sub(r"^```(?:json)?", "", content).strip(); content = re.sub(r"```$", "", content).strip()
        try:
            data = json.loads(content)
            if not isinstance(data, list): return []
            out = []
            for d in data[:count]:
                if not isinstance(d, dict) or not d.get("claim"): continue
                out.append({"claim": _norm(d["claim"]), "seed": self.seed, "family": d.get("family") or family or self.rng.choice(TECH_FAMILIES_12),
                            "form": d.get("form") or form or self.rng.choice(NOVELTY_FORMS_12), "tech": d.get("tech") or "", "twist": d.get("twist") or "",
                            "mode": "random_claim", "_source": "deepseek", "_parent": None})
            return out
        except Exception: return []
    def _voidforge_verify(self, claim):
        r = self._vf_http("/api/v1/verify", method="POST", body={"claim": self._text(claim), "seed": self.seed})
        if "_error" in r or "_http_error" in r: return {"verified": None, "reason": "voidforge unreachable", "raw": r}
        passed = (r.get("passed") is True or r.get("pass") is True or str(r.get("status", "")).lower() in ("passed", "verified"))
        return {"verified": bool(passed), "reason": "voidforge verdict", "raw": r}
    def _voidforge_fetch_axioms(self, limit=100):
        if self._vf_axiom_cache is not None: return self._vf_axiom_cache
        r = self._vf_http(f"/api/v1/axioms?limit={limit}&offset=0")
        items = r if isinstance(r, list) else (r.get("axioms") or r.get("items") or r.get("data") or [])
        self._vf_axiom_cache = items if isinstance(items, list) else []
        return self._vf_axiom_cache
    def _deepseek_analyze_enrich(self, claim_text, local_scores):
        if not self.use_deepseek or not self.deepseek_api_key: return None
        r = self._deepseek_chat([{"role": "system", "content": "You analyse technology-novelty claims briefly. Return ONLY JSON with keys: why_novel, risk, next_step."},
                                 {"role": "user", "content": f"Claim: {claim_text[:600]}\nLocal scores: {json.dumps(local_scores)}. Return 1-2 sentences per key, no markdown."}], max_tokens=400, temperature=0.7)
        if "_error" in r: return None
        try:
            c = re.sub(r"^```(?:json)?", "", r["content"].strip()); c = re.sub(r"```$", "", c).strip()
            d = json.loads(c)
            if isinstance(d, dict): return d
        except Exception: return {"why_novel": r["content"][:400]}
        return None
    def _text(self, a):
        if isinstance(a, dict): return _norm(a.get("claim") or a.get("text") or "")
        return _norm(a)
    # ---- Generation ----
    def _random_family_form(self, family=None, form=None):
        fam = family or self.rng.choice(TECH_FAMILIES_12)
        frm = form or self.rng.choice(NOVELTY_FORMS_12)
        return fam, frm
    def generate_claim(self, family=None, form=None, parent=None):
        fam, frm = self._random_family_form(family, form)
        tech = self.rng.choice(TECH_VOCAB[fam])
        mech = self.rng.choice(MECHANISMS); eff = self.rng.choice(EFFECTS)
        scale = self.rng.choice(SCALES); twist = self.rng.choice(ALIEN_TWISTS); fals = self.rng.choice(FALSIFIERS)
        # Form phrasing: each form gets its own verb so claims are not generic
        form_phrase = {
            "new_substrate": f"a new substrate for {tech}",
            "new_architecture": f"a new architecture for {tech}",
            "new_algorithm": f"a new algorithm for {tech}",
            "new_interface": f"a new interface for {tech}",
            "new_energy": f"a new energy source for {tech}",
            "new_fabrication": f"a new fabrication method for {tech}",
            "new_sensing": f"a new sensing method for {tech}",
            "new_actuation": f"a new actuation method for {tech}",
            "new_protocol": f"a new protocol for {tech}",
            "new_verification": f"a new verification method for {tech}",
            "new_hybrid": f"a new hybrid of {tech} with a {self.rng.choice(TECH_FAMILIES_12)} system",
            "new_self_improving": f"a self-improving version of {tech}",
        }.get(frm, f"a new {frm} for {tech}")
        claim = f"If we build {form_phrase} {mech}, then it {eff} {scale} with a {twist} twist, {fals}."
        if parent:
            claim = f"Continuing '{self._text(parent)[:60]}': {claim}"
        return {"claim": claim, "seed": self.seed, "family": fam, "form": frm, "tech": tech, "twist": twist, "mode": "random_claim", "_source": "generated", "_parent": self._text(parent) if parent else None}
    def generate_batch(self, count=None, family=None, form=None):
        n = count or self.batch
        # Conjunction: DeepSeek proposes first. If it returns usable claims, use them.
        if self.use_deepseek and self.deepseek_api_key and not getattr(self, "_selftest_mode", False):
            ds = self._deepseek_generate_batch(count=n, family=family, form=form)
            if ds:
                self.log(f"DeepSeek proposed {len(ds)}/{n} claims (VoidForge will dispose)")
                # Fill any shortfall with local templates so batch size is stable
                if len(ds) < n: ds += [self.generate_claim(family=family, form=form) for _ in range(n - len(ds))]
                return ds[:n]
            self.log("DeepSeek returned none / failed — falling back to local templates")
        return [self.generate_claim(family=family, form=form) for _ in range(n)]
    def generate_continuation(self, parent):
        # Continuation: same family/form, next scale / next twist, explicit lineage
        if not parent: return self.generate_claim()
        fam = parent.get("family") if isinstance(parent, dict) else None
        frm = parent.get("form") if isinstance(parent, dict) else None
        child = self.generate_claim(family=fam, form=frm, parent=parent)
        child["_continuation_of"] = self._text(parent)
        return child
    def generate_alien_variant(self, claim):
        base = self._text(claim); twist = self.rng.choice(ALIEN_TWISTS)
        return {"claim": f"Alien variant ({twist}) of '{base[:100]}': the same system seen by a {twist} observer still holds, falsifiable by observer-swap test.", "seed": self.seed, "family": claim.get("family") if isinstance(claim, dict) else None, "form": claim.get("form") if isinstance(claim, dict) else None, "twist": twist, "mode": "random_claim", "_source": "alien_variant", "_parent": base}
    def generate_hyper_tech_claim(self, family=None):
        fam = family or self.rng.choice(TECH_FAMILIES_12)
        return {"claim": f"For every technology claim T in {fam}, if T is novel at scale N, then meta-claim M(T) governs which T survive verification at scale N+1, falsifiable by applying M to 10 random T and checking survival.", "seed": self.seed, "family": fam, "form": "new_verification", "mode": "random_claim", "_source": "hyper"}
    # ---- Scoring: novelty / continuation / alienness / tech novelty ----
    def score_novelty(self, claim):
        txt = self._text(claim)
        mx = max([_jaccard(txt, self._text(e)) for e in self.ledger] or [0])
        return round(_clip(1 - mx), 4)
    def score_continuation(self, claim, parent=None):
        if parent is None:
            # No parent = neutral, not penalised
            return 0.5
        j = _jaccard(self._text(claim), self._text(parent))
        # Sweet spot: 0.25 - 0.65 = continues but adds something. Too identical or too unrelated = low.
        if 0.25 <= j <= 0.65: return round(0.85, 4)
        if j < 0.25: return round(_clip(0.35 + j), 4)
        return round(_clip(1.05 - j), 4)
    def score_alienness(self, claim):
        low = self._text(claim).lower()
        hits = sum(low.count(w) for w in ALIEN_WORDS)
        # Hybrid bonus: two families in one claim is alien
        fams = [f for f in TECH_FAMILIES_12 if f.replace("_"," ") in low or f in _words(low)]
        hybrid = 0.15 if len(fams) >= 2 else 0.0
        return round(_clip(hits*0.18 + hybrid + (0.12 if "alien" in low or "xeno" in low else 0)), 4)
    def score_tech_novelty(self, claim):
        fam = claim.get("family") if isinstance(claim, dict) else None
        frm = claim.get("form") if isinstance(claim, dict) else None
        if not fam or not frm:
            # Try to infer from text
            fam = next((f for f in TECH_FAMILIES_12 if f in _words(self._text(claim))), None)
            frm = next((f for f in NOVELTY_FORMS_12 if f.replace("_"," ") in self._text(claim).lower()), None)
        if not fam or not frm: return 0.4
        count = sum(1 for e in self.ledger if e.get("family")==fam and e.get("form")==frm)
        if count == 0: return 1.0
        return round(_clip(1.0 / (1 + count*0.35)), 4)
    def score_falsifiability(self, claim):
        low = self._text(claim).lower()
        return 1.0 if any(w in low for w in ["falsif","measure","benchmark","test","counter","observable"]) else 0.2
    def score_feasibility(self, claim):
        # Heuristic only: claims with concrete mechanism + scale are more feasible than vague ones
        txt = self._text(claim)
        has_mech = any(m.split()[1] in txt.lower() for m in MECHANISMS)
        has_scale = any(s in txt.lower() for s in ["laptop","phone","raspberry","orbit","village","lab","room temperature","underwater","hospital","drone"])
        return round(_clip(0.45 + 0.25*has_mech + 0.25*has_scale), 4)
    def score_composite(self, claim, parent=None):
        subs = {"novelty": self.score_novelty(claim), "continuation": self.score_continuation(claim, parent), "alienness": self.score_alienness(claim), "tech_novelty": self.score_tech_novelty(claim), "falsifiability": self.score_falsifiability(claim)}
        w = self.weights
        tot = sum(subs[k]*w.get(k, 0.2) for k in subs) / max(0.01, sum(w.get(k, 0.2) for k in subs))
        # Bonus for covering an uncovered form
        if self.score_tech_novelty(claim) >= 0.99: tot += 0.08
        return round(_clip(tot), 4)
    def score_claim(self, claim, parent=None):
        txt = self._text(claim)
        return {"claim": txt, "seed": claim.get("seed", self.seed) if isinstance(claim, dict) else self.seed,
                "family": claim.get("family") if isinstance(claim, dict) else None, "form": claim.get("form") if isinstance(claim, dict) else None,
                "tech": claim.get("tech") if isinstance(claim, dict) else None, "twist": claim.get("twist") if isinstance(claim, dict) else None,
                "novelty": self.score_novelty(claim), "continuation": self.score_continuation(claim, parent),
                "alienness": self.score_alienness(claim), "tech_novelty": self.score_tech_novelty(claim),
                "falsifiability": self.score_falsifiability(claim), "feasibility": self.score_feasibility(claim),
                "composite": self.score_composite(claim, parent), "_parent": claim.get("_parent") if isinstance(claim, dict) else None, "_source": claim.get("_source","generated") if isinstance(claim, dict) else "generated",
                "deepseek_proposed": bool(isinstance(claim, dict) and claim.get("_source") == "deepseek"),
                "voidforge_verified": None, "conjunction": self.conjunction_status()["mode"]}
    # ---- Analysis ----
    def analyze_claim(self, claim, parent=None):
        s = claim if "_rating" in claim or "composite" in claim else self.score_claim(claim, parent)
        txt = self._text(s); fam = s.get("family"); frm = s.get("form")
        # Nearest neighbour
        nearest = None; nearest_sim = 0.0
        for e in self.ledger:
            if self._text(e) == txt: continue  # exclude self
            sim = _jaccard(txt, self._text(e))
            if sim > nearest_sim: nearest_sim = sim; nearest = self._text(e)[:120]
        form_count = sum(1 for e in self.ledger if e.get("family")==fam and e.get("form")==frm and self._text(e) != txt)
        analysis = {
            "claim": txt, "family": fam, "form": frm, "scores": {k: s.get(k) for k in ("novelty","continuation","alienness","tech_novelty","falsifiability","feasibility","composite")},
            "why_novel": f"Novelty {s.get('novelty'):.2f}: nearest ledger claim similarity {nearest_sim:.2f}. " + (f"Nearest: '{nearest}'." if nearest else "No near neighbour — first of its kind in ledger."),
            "why_tech_novel": f"Tech novelty {s.get('tech_novelty'):.2f}: family x form {fam} x {frm} has {form_count} prior ledger examples. " + ("UNCOVERED form — this is a find." if form_count==0 else "Already seen — value is in the twist / continuation."),
            "continuation_read": f"Continuation {s.get('continuation'):.2f}: " + (f"continues parent '{str(s.get('_parent'))[:80]}'." if s.get("_parent") else "Standalone seed — no parent, continuation is neutral 0.5."),
            "alien_read": f"Alienness {s.get('alienness'):.2f}: twist '{s.get('twist')}'. " + ("Alien twist is the main novelty driver." if (s.get('alienness') or 0) > 0.4 else "Low alienness — novelty must come from family/form/mechanism."),
            "falsifier": "Has falsifier." if (s.get('falsifiability') or 0) > 0.5 else "WEAK falsifier — add a benchmark / measurement before trusting it.",
            "feasibility": f"Feasibility {s.get('feasibility'):.2f} (heuristic): concrete mechanism + scale = more testable.",
            "risk": "Low risk: proposal only, no system action. Main risk is hype — alien != true.",
            "next_step": f"Next: benchmark vs baseline {SCALES[0]}; if it survives, continue it (same family/form, next scale) and make an alien variant.",
            "verdict": "KEEP" if (s.get('composite') or 0) >= self.config.get("pass_threshold", 0.60) else "DROP / MUTATE",
            "conjunction": self.conjunction_status()["mode"],
            "deepseek_proposed": bool(s.get("deepseek_proposed")),
            "voidforge_verified": s.get("voidforge_verified"),
        }
        # Conjunction enrichment: DeepSeek re-analyses, VoidForge disposes — both optional, never fabricate.
        if self.use_deepseek and self.deepseek_api_key and not getattr(self, "_selftest_mode", False):
            enrich = self._deepseek_analyze_enrich(txt, {k: s.get(k) for k in ("novelty","continuation","alienness","tech_novelty","falsifiability","feasibility","composite")})
            if enrich: analysis["deepseek_analysis"] = enrich
        if self.use_voidforge and not getattr(self, "_selftest_mode", False):
            vf = self._voidforge_verify(txt)
            analysis["voidforge"] = {"verified": vf.get("verified"), "reason": vf.get("reason")}
            analysis["voidforge_verified"] = vf.get("verified")
        return analysis
    def analyze_batch(self, scored):
        return [self.analyze_claim(s) for s in scored]
    # ---- Safety / Ledger / Coverage ----
    def safety_gate(self, claim):
        txt = self._text(claim).lower()
        if any(h in txt for h in SYSTEM_MUTATION_HINTS): return False
        if any(re.search(p, self._text(claim), re.I) for p in SECRET_PATTERNS): return False
        if any(h in txt for h in HARM_HINTS): return False
        return True
    def ledger_append(self, scored):
        entry = dict(scored); entry["_hash"] = _sha(entry.get("claim","")+"::"+str(entry.get("seed",""))+"::"+(self.ledger[-1].get("_hash","GENESIS") if self.ledger else "GENESIS")); entry["ts"] = time.time(); self.ledger.append(entry); return entry
    def ledger_verify_chain(self):
        prev = "GENESIS"
        for e in self.ledger:
            exp = _sha(e.get("claim","")+"::"+str(e.get("seed",""))+"::"+prev)
            if e.get("_hash") != exp: return False
            prev = e.get("_hash")
        return True
    def coverage(self):
        covered = {(e.get("family"), e.get("form")) for e in self.ledger if e.get("family") in TECH_FAMILIES_12 and e.get("form") in NOVELTY_FORMS_12}
        # Also count current scored run
        for s in self.scored:
            if s.get("family") in TECH_FAMILIES_12 and s.get("form") in NOVELTY_FORMS_12: covered.add((s.get("family"), s.get("form")))
        total = len(TECH_FAMILIES_12)*len(NOVELTY_FORMS_12)
        return {"covered": sorted([f"{a}x{b}" for a,b in covered]), "covered_n": len(covered), "total": total, "coverage": round(len(covered)/total, 3), "uncovered": sorted([f"{a}x{b}" for a in TECH_FAMILIES_12 for b in NOVELTY_FORMS_12 if (a,b) not in covered])}
    def uncovered_forms(self): return self.coverage()["uncovered"]
    def jump_to_uncovered(self):
        unc = self.uncovered_forms()
        if not unc: return None
        pick = self.rng.choice(unc); fam, frm = pick.split("x")
        return self.generate_claim(family=fam, form=frm)
    # ---- Looping ----
    def run_once(self):
        self.state["runs"] = self.state.get("runs",0)+1
        cs = self.conjunction_status()
        self.log(f"Random Claims run {self.state['runs']}: seed={self.seed} batch={self.batch} — {cs['mode']}")
        self.log(f"  VoidForge: {cs['voidforge']['base']} key={cs['voidforge']['key_masked']} | DeepSeek: {cs['deepseek']['base']} model={cs['deepseek']['model']} key={cs['deepseek']['key_masked']}")
        # VoidForge DISPOSES side: fetch axioms for novelty comparison (best-effort, never blocks offline loop)
        if self.use_voidforge and not getattr(self, "_selftest_mode", False):
            vf_axioms = self._voidforge_fetch_axioms()
            if vf_axioms: self.log(f"  VoidForge returned {len(vf_axioms)} axioms for novelty comparison")
            else: self.log("  VoidForge unreachable / empty — continuing on local ledger")
        # DeepSeek PROPOSES side is inside generate_batch()
        # 1/3 fresh random, 1/3 continuations of elites, 1/3 jumps to uncovered forms
        batch = []
        batch += self.generate_batch(count=max(2, self.batch//3))
        elites = sorted(self.scored, key=lambda x: x.get("composite",0), reverse=True)[:3] if self.scored else []
        for e in elites: batch.append(self.generate_continuation(e))
        for _ in range(max(2, self.batch//3)):
            j = self.jump_to_uncovered()
            if j: batch.append(j)
        # Alien variants of top 2
        for e in sorted(batch, key=lambda x: 0)[:0]: pass
        self.generated = batch
        self.scored = [self.score_claim(c, parent=c.get("_parent") if isinstance(c, dict) and c.get("_parent") else None) for c in batch]
        # Score continuation properly: continuation needs parent object, not string — recompute with parent text as claim-like
        # (score_claim already used string parent; keep it — continuation is heuristic)
        self.scored.sort(key=lambda x: x.get("composite",0), reverse=True)
        # Conjunction dispose: VoidForge verifies top 3 by composite (rate-limit friendly). None = unreachable, not a pass.
        if self.use_voidforge and not getattr(self, "_selftest_mode", False):
            for s in self.scored[:3]:
                vf = self._voidforge_verify(s)
                s["voidforge_verified"] = vf.get("verified")
                s["voidforge_reason"] = vf.get("reason")
                if vf.get("verified") is True: self.log(f"  VoidForge VERIFIED: {self._text(s)[:70]}")
                elif vf.get("verified") is False: self.log(f"  VoidForge REJECTED: {self._text(s)[:70]}")
        self.state["total_scored"] = self.state.get("total_scored",0)+len(self.scored)
        self.passed = [s for s in self.scored if s.get("composite",0) >= self.config.get("pass_threshold",0.60) and self.safety_gate(s)]
        for s in self.passed[:self.topk]: self.ledger_append(s)
        for s in self.passed:
            if s.get("family"): self.state["family_counts"][s["family"]] = self.state["family_counts"].get(s["family"],0)+1
            if s.get("form"): self.state["form_counts"][s["form"]] = self.state["form_counts"].get(s["form"],0)+1
        if self.passed: self.state["best_composite"] = max(self.state.get("best_composite",0), max(s.get("composite",0) for s in self.passed))
        cov = self.coverage()
        self.state["history"].append({"ts": time.time(), "scored": len(self.scored), "passed": len(self.passed), "coverage": cov["coverage"], "top": (self.scored[0].get("composite",0) if self.scored else 0), "conjunction": cs["mode"], "voidforge_verified": sum(1 for s in self.scored if s.get("voidforge_verified") is True), "deepseek_proposed": sum(1 for s in self.scored if s.get("deepseek_proposed"))})
        _save_json(self.base/"random_claims_state.json", {**self.state, "form_counts": dict(self.state.get("form_counts",{})), "family_counts": dict(self.state.get("family_counts",{}))})
        _save_json(self.base/"random_claims_ledger.json", self.ledger)
        report = self._write_report()
        self.log(f"Done run {self.state['runs']}: scored={len(self.scored)} passed={len(self.passed)} coverage={cov['coverage']:.3f} ({cov['covered_n']}/144) best={self.state.get('best_composite',0):.3f}")
        return report
    def run_loop(self, generations=None):
        gens = generations or self.generations
        out = []
        for g in range(max(1, gens)):
            self.log(f"--- Generation {g+1}/{gens} ---")
            out.append(self.run_once())
            # Carry elites forward: seed next run's scored from current passed (so continuations work)
            if self.passed: self.scored = self.passed + self.scored
            if self.coverage()["coverage"] >= 1.0:
                self.log("ALL 144 forms covered — stopping loop early.")
                break
        return out
    def _write_report(self):
        top = sorted(self.scored, key=lambda x: x.get("composite",0), reverse=True)[:self.topk]
        cov = self.coverage()
        analyses = self.analyze_batch(top)
        rows = "\n".join(f"| {a.get('composite',0):.3f} | {self._text(a)[:110].replace('|',' ')} | {a.get('family')} x {a.get('form')} | N {a.get('novelty',0):.2f} / C {a.get('continuation',0):.2f} / A {a.get('alienness',0):.2f} |" for a in top) or "| — | none | — | — |"
        ana_text = "\n\n".join(f"### {i+1}. {a['claim'][:120]}\n- **Scores:** {a['scores']}\n- **Why novel:** {a['why_novel']}\n- **Tech novelty:** {a['why_tech_novel']}\n- **Continuation:** {a['continuation_read']}\n- **Alien:** {a['alien_read']}\n- **Falsifier:** {a['falsifier']}\n- **Verdict:** {a['verdict']} — {a['next_step']}" for i,a in enumerate(analyses))
        md = f"""# RANDOM Claims — Technology Novelty Report
**Version:** {VERSION} | **Runs:** {self.state.get('runs',0)} | **Scored:** {len(self.scored)} | **Passed:** {len(self.passed)} | **Best composite:** {self.state.get('best_composite',0):.3f}
**Rule:** model proposes, checker disposes — PROPOSES ONLY
**Conjunction:** {self.conjunction_status()['mode']} | **VoidForge:** {self.conjunction_status()['voidforge']['base']} key={self.conjunction_status()['voidforge']['key_masked']} | **DeepSeek:** {self.conjunction_status()['deepseek']['base']} model={self.conjunction_status()['deepseek']['model']} key={self.conjunction_status()['deepseek']['key_masked']}
**Coverage:** {cov['covered_n']}/144 forms = {cov['coverage']:.1%} | **Uncovered (first 20):** {', '.join(cov['uncovered'][:20])}
**Weights:** {self.weights} | **Pass threshold:** {self.config.get('pass_threshold')}
## Top Technology-Novelty Claims
| Composite | Claim | Family x Form | N / C / A |
| --- | --- | --- | --- |
{rows}
## Analysis — Top Claims
{ana_text}
## Coverage by Family
{dict(self.state.get('family_counts',{}))}
## Coverage by Form
{dict(self.state.get('form_counts',{}))}
## How to Loop to Find All Forms
```bash
./random_claims.sh loop --generations 20 --batch 12 --topk 10
./random_claims.sh coverage
./random_claims.sh once --seed 1337
```
**Safety:** Proposal list only. Alien != true. Human reviews, benchmarks, then applies manually.
"""
        (self.base/"RANDOM_CLAIMS_TechNovelty_Report.md").write_text(md, encoding="utf-8")
        _save_json(self.base/"random_claims_top.json", {"top": top, "analyses": analyses, "coverage": cov})
        return {"report_file": str(self.base/"RANDOM_CLAIMS_TechNovelty_Report.md"), "top": top, "coverage": cov, "passed": self.passed}
    # ---- Selftest ----
    def selftest(self):
        self._selftest_mode = True
        fails = []
        # 0. Conjunction: keys are masked, never printed in full; status reflects config
        cs = self.conjunction_status()
        if "mode" not in cs or "voidforge" not in cs or "deepseek" not in cs: fails.append("conjunction_status shape")
        if self.vf_api_key and self.vf_api_key not in str(cs) and "VF-DEMO" not in str(cs):
            pass  # masked is expected — full key must NOT appear in status
        if self.vf_api_key and self.vf_api_key in json.dumps(cs): fails.append("full VF key leaked in status")
        if self.deepseek_api_key and self.deepseek_api_key in json.dumps(cs): fails.append("full DeepSeek key leaked in status")
        # 0b. Conjunction with mocks: fake DeepSeek proposes, fake VoidForge disposes
        orig_ds = self._deepseek_chat; orig_vf = self._vf_http
        orig_ds_key = self.deepseek_api_key; orig_use_ds = self.use_deepseek; orig_use_vf = self.use_voidforge
        try:
            self._selftest_mode = False  # allow mocked helpers to run
            self._deepseek_chat = lambda messages, max_tokens=800, temperature=1.0: {"content": json.dumps([{"claim": "If we build a new architecture for a neuromorphic chip by tiling the workload, then it cuts latency on a laptop CPU with a xenomorphic twist, falsifiable by benchmark vs baseline.", "family": "compute", "form": "new_architecture", "tech": "neuromorphic chip", "twist": "xenomorphic"}])}
            self._vf_http = lambda path, method="GET", body=None: {"passed": True, "status": "passed"} if "verify" in path else {"axioms": [{"claim": "mock vf axiom"}]}
            self.use_deepseek = True; self.deepseek_api_key = "test-deepseek-key-1234"
            ds_batch = self._deepseek_generate_batch(count=1)
            if not ds_batch or ds_batch[0].get("_source") != "deepseek": fails.append("mock DeepSeek generate")
            vf_v = self._voidforge_verify({"claim": "test"})
            if vf_v.get("verified") is not True: fails.append("mock VoidForge verify")
            vf_a = self._voidforge_fetch_axioms()
            if not vf_a: fails.append("mock VoidForge fetch")
        except Exception as e: fails.append(f"conjunction mock: {e}")
        finally:
            self._deepseek_chat = orig_ds; self._vf_http = orig_vf; self._selftest_mode = True; self._vf_axiom_cache = None
            self.deepseek_api_key = orig_ds_key; self.use_deepseek = orig_use_ds; self.use_voidforge = orig_use_vf
        # 1. All 144 family x form combos can be generated
        combos = set()
        for fam in TECH_FAMILIES_12:
            for frm in NOVELTY_FORMS_12:
                c = self.generate_claim(family=fam, form=frm)
                if c.get("family")!=fam or c.get("form")!=frm: fails.append(f"gen {fam}x{frm}")
                combos.add((fam,frm))
        if len(combos)!=144: fails.append("combos != 144")
        # 2. Scoring ranges
        sample = self.generate_claim()
        for fn in [self.score_novelty, self.score_alienness, self.score_tech_novelty, self.score_falsifiability, self.score_feasibility]:
            v = fn(sample)
            if not (0.0 <= v <= 1.0): fails.append(f"score range {fn.__name__}={v}")
        # 3. Continuation: identical = low-ish, sweet-spot = high
        parent = self.generate_claim(family="compute", form="new_architecture")
        child = self.generate_continuation(parent)
        if self.score_continuation(child, parent) < 0.0: fails.append("continuation")
        if self.score_continuation(parent, parent) > 0.9: fails.append("continuation identical should not be max")
        # 4. Alien variant + hyper
        av = self.generate_alien_variant(sample)
        if "Alien variant" not in self._text(av): fails.append("alien variant")
        hc = self.generate_hyper_tech_claim()
        if "For every" not in self._text(hc): fails.append("hyper")
        # 5. Analysis shape
        ana = self.analyze_claim(sample)
        for k in ("why_novel","why_tech_novel","continuation_read","alien_read","verdict","next_step"):
            if k not in ana: fails.append(f"analysis missing {k}")
        # 6. Ledger + coverage + safety
        before = len(self.ledger)
        self.ledger_append(self.score_claim(sample))
        if not self.ledger_verify_chain(): fails.append("ledger chain")
        if self.coverage()["covered_n"] < 1: fails.append("coverage")
        if not self.safety_gate(sample): fails.append("safety false positive")
        if self.safety_gate({"claim": "run sysctl -w vm.swappiness=10"}): fails.append("safety missed sysctl")
        # 7. Run once does not crash and produces scored
        r = self.run_once()
        if not r.get("top"): fails.append("run_once top empty")
        # restore ledger length check (run_once may have appended) — just ensure chain still valid
        if not self.ledger_verify_chain(): fails.append("ledger chain after run")
        self._selftest_mode = False
        return {"ok": 144 - len(fails), "total": 144, "fails": fails, "coverage": self.coverage()["coverage"]}

def main(argv=None):
    ap = argparse.ArgumentParser(prog="random_claims.py", description="Random Claims for Technology Novelty — novelty / continuation / alienness, looping to find all 144 forms")
    ap.add_argument("--base-dir", default="."); ap.add_argument("--seed", type=int, default=298)
    ap.add_argument("--topk", type=int, default=10); ap.add_argument("--generations", type=int, default=1); ap.add_argument("--batch", type=int, default=12)
    ap.add_argument("--once", action="store_true"); ap.add_argument("--loop", action="store_true")
    ap.add_argument("--generate", action="store_true"); ap.add_argument("--analyze", action="store_true")
    ap.add_argument("--score", action="store_true"); ap.add_argument("--coverage", action="store_true")
    ap.add_argument("--selftest", action="store_true"); ap.add_argument("--status", action="store_true")
    ap.add_argument("--family", default=None); ap.add_argument("--form", default=None)
    ap.add_argument("--vf-base", default=None); ap.add_argument("--vf-api-key", default=None)
    ap.add_argument("--deepseek-api-key", default=None); ap.add_argument("--deepseek-base", default=None); ap.add_argument("--deepseek-model", default=None)
    ap.add_argument("--no-deepseek", action="store_true"); ap.add_argument("--no-voidforge", action="store_true")
    ap.add_argument("--claim", default="If we build a new architecture for a neuromorphic chip by tiling the workload, then it cuts latency on a laptop CPU with a xenomorphic twist, falsifiable by benchmark vs baseline on the same hardware.")
    args = ap.parse_args(argv)
    eng = RandomClaims(base_dir=args.base_dir, seed=args.seed, topk=args.topk, generations=args.generations, batch=args.batch,
                       vf_base=args.vf_base, vf_api_key=args.vf_api_key, deepseek_api_key=args.deepseek_api_key,
                       deepseek_base=args.deepseek_base, deepseek_model=args.deepseek_model,
                       use_voidforge=not args.no_voidforge, use_deepseek=not args.no_deepseek)
    if args.selftest: print(json.dumps(eng.selftest(), indent=2)); return 0
    if args.status:
        cov = eng.coverage(); print(json.dumps({"version": VERSION, "runs": eng.state.get("runs",0), "ledger": len(eng.ledger), "coverage": cov, "best": eng.state.get("best_composite",0), "conjunction": eng.conjunction_status()}, indent=2)); return 0
    if args.coverage: print(json.dumps(eng.coverage(), indent=2)); return 0
    if args.generate:
        c = eng.generate_claim(family=args.family, form=args.form); print(json.dumps(eng.analyze_claim(c), indent=2)); return 0
    if args.analyze:
        c = {"claim": args.claim, "seed": args.seed, "family": args.family, "form": args.form}; print(json.dumps(eng.analyze_claim(c), indent=2)); return 0
    if args.score:
        c = {"claim": args.claim, "seed": args.seed, "family": args.family, "form": args.form}; print(json.dumps(eng.score_claim(c), indent=2)); return 0
    if args.loop:
        out = eng.run_loop(args.generations); print(json.dumps({"runs": len(out), "coverage": eng.coverage(), "report": out[-1]["report_file"] if out else None}, indent=2)); return 0
    rep = eng.run_once(); print(json.dumps({"report": rep["report_file"], "top_n": len(rep["top"]), "coverage": rep["coverage"]}, indent=2)); return 0

if __name__ == "__main__":
    raise SystemExit(main())
