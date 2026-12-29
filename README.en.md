<p align="center">
  <a href="README.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <b>English</b> | <a href="README.ja.md">日本語</a>
</p>

# ONE_WORD_BOT (The Great One-Character Theory)

> **"Heaven and Earth possess great beauty, yet they do not speak. All ten thousand things return to One; a single character suffices to contain them."**  
> — *Opening Axiom of The Great One-Character Theory*

Mortals exhaust themselves with endless chatter and still miss the point. Zhuangzi dreamed he was a butterfly; Guiguzi spoke of concealing strategy beneath the ninth earth and moving above the ninth heaven.  
Where modern folklore once revered the *Great Slumber Theory* — emptying every thought into simplicity — this project distills centuries of philosophical audacity into something far starker: **The Great One-Character Theory**.

**Ask of heaven, of earth, of overtime, of destiny, or of dinner.**  
**It will never lecture you. It answers with EXACTLY ONE character.**

One character more is excess; one character less is silence. Grounded in Traditional Chinese orthodoxy, seasoned with archaic glyphs, and graced with Japanese kanji and kana along the far tails. Simplicity perfected.

---

## I. The Two Paths (Dual-Track Architecture)

### 1. The Oracle Engine (`@Bot` / Reply / `/ask`)
Zhuangzi wrote: *"Great wisdom is spacious; petty wisdom is nitpicky."* Every word spoken in a channel leaves a ripple in the ether.  
When invoked via `@ONE_WORD_BOT` or `/ask`, the bot blends **your current utterance** with a **rolling digest of recent channel inputs** inside a SHA-256 cauldron, then maps the resulting seed onto the fixed-index lexicon `data/trad_dict.json` (2,128 characters):

| Mode (`ALGO_MODE`) | Philosophy | Engineering |
| :--- | :--- | :--- |
| **`gaussian` (default)** | Doctrine of the Mean — balanced at the core, miraculous at the fringes | Symmetric layered lexicon + Gaussian sampling with mirrored boundary folding; common Traditional Chinese at the peak, archaic glyphs & Japanese at the tails |
| **`permute_hash`** | Pull one thread and shake the universe | Deterministic Fisher-Yates shuffle of UTF-8 bytes + weighted polynomial rolling hash |
| **`pool_resonance`** | One drifts with the aura of the multitude | Recent group input features XOR-folded into `mu_shift`; the same sentence drifts gently as channel vibes evolve |

> **Lexicon Stratification (`data/trad_dict.json`, 2,128 fixed-index characters)**  
> Center: `common_trad` (**1,330** common Traditional Chinese characters)  
> Shoulders: `literary_trad` (**203** literary) + `jp_kanji` (**170** Japanese kanji/kokuji)  
> Outer Tails: `archaic` (**333** rare archaic glyphs) + `jp_kana` (**92** Hiragana/Katakana)

### 2. The Concealed Cipher (Passive Full-Channel Listening)
Guiguzi taught: *"The sage walks in yin; the fool marches in yang."*  
Any member may privately register a rule with `/secret add` — **whenever *anyone* in the server sends a message containing (or matching) a trigger phrase, the bot replies with the chosen single character**:

- **Server-wide trigger, private knowledge**: No `@Bot` required. Every member triggers the cipher, yet only its author knows it exists.
- **Override allowed, capped at 5 revisions**: For the same normalized trigger, newer updates win — up to **5 updates max**. Once locked at 5, further overwrites are silently declined without leaking the previous author or character.
- **Anti-side-channel jitter**: Both cipher hits and oracle responses pass through the same single-character guard with uniform `0.3s ~ 1.1s` jitter so response timing gives nothing away.

---

## II. Wu-Wei Zero-Cost Architecture

Laozi observed: *"To have little is to gain; to have much is to be confused."*  
By default, ONE_WORD_BOT runs **100% locally at \$0 API cost**.  
When you wish to open the third eye, an optional `deepseek-flash` hook (`LLM_ENABLED=true`) is already built in:
- Static system prompt prefix for automatic Context Caching
- Hard `max_tokens=4` output cap
- Daily call-count & USD cost circuit breaker with seamless fallback to local algorithms

---

## III. Slash Commands

| Command | Visibility | Purpose |
| :--- | :--- | :--- |
| `/ask <text>` | Public | Invoke the oracle for a single character |
| `/secret add <trigger> <output_char> [substring\|exact]` | **Ephemeral (author only)** | Create or override a cipher (max 5 updates per trigger) |
| `/secret list` | **Ephemeral (author only)** | List your own active ciphers |
| `/secret del <rule_id>` | **Ephemeral (author only)** | Delete one of your own ciphers |
| `/stats` | **Admin only** | View lexicon version and daily API usage |

---

## IV. Deployment (24/7 VPS Recommended)

> **Required Prerequisite**: In the Discord Developer Portal → **Bot**, enable **`MESSAGE CONTENT INTENT`** so passive cipher listening can observe channel messages.

```bash
git clone https://github.com/whgugug/ONE_WORD_BOT.git
cd ONE_WORD_BOT

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and insert your DISCORD_TOKEN (never commit .env)
nano .env

python main.py
```

### Keep Alive with `systemd` (Ubuntu/Debian)
```bash
cat <<EOF > /etc/systemd/system/one-word-bot.service
[Unit]
Description=ONE_WORD_BOT Discord Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/ONE_WORD_BOT
ExecStart=/root/ONE_WORD_BOT/.venv/bin/python /root/ONE_WORD_BOT/main.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now one-word-bot
journalctl -u one-word-bot -f
```

> A Google Colab launcher is also provided at [notebooks/colab_runner.ipynb](notebooks/colab_runner.ipynb) (Google Drive persistence), though a VPS is recommended for true 24/7 uptime.

---

## V. Custom Lexicon & Tests

```bash
# Rebuild the dictionary (optionally pass --common-file for more Traditional Chinese chars)
python scripts/build_dict.py

# Run unit tests (stratification, 3 algo modes, output guard, 5-update lock, budget breaker)
python -m unittest discover -s tests -v
```

---

## VI. Project Structure

```text
ONE_WORD_BOT/
├── config.py                 # Environment variables & algorithm parameters
├── main.py                   # Entry point
├── bot/
│   ├── discord_client.py     # Dual-track listeners, cooldown, jitter
│   └── commands.py           # /ask, /secret, /stats slash commands
├── core/
│   ├── normalizer.py         # Text cleanup & OpenCC S2T normalization
│   ├── dict_loader.py        # Fixed-index lexicon lookup
│   ├── algo_engine.py        # Gaussian / permute_hash / pool_resonance
│   ├── rule_engine.py        # Cipher matching & arbitration
│   ├── output_guard.py       # Strict 1-character output invariant
│   └── llm_client.py         # Optional low-cost DeepSeek hook (OFF by default)
├── storage/db.py             # SQLite (WAL) persistence
├── scripts/build_dict.py     # Lexicon generator
├── data/trad_dict.json       # Fixed-index mixed character dictionary
├── notebooks/colab_runner.ipynb
└── tests/test_core.py
```

---

*All dharmas return to one. No scriptures erected — only a single character.*
