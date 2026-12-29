<p align="center">
  <a href="README.md">简体中文</a> | <b>繁體中文</b> | <a href="README.en.md">English</a> | <a href="README.ja.md">日本語</a>
</p>

# 壹字（ONE_WORD_BOT）

> **「天地有大美而不言，萬象歸一，一字足以蔽之。」**  
> — *《大一字論·開宗明義》*

世人皆言多言數窮，喋喋不休而不得其要。古有莊周夢蝶，不知周之夢為蝴蝶與，蝴蝶之夢為周與；又有鬼谷子論捭闔陰陽，謂「藏於九地之下，動於九天之上」。  
至於近代坊間所謂「大睡理論」，無非萬慮皆空、化繁為簡；今本專案更進一步，融匯諸子百家之餘緒，去蕪存菁，昇華為——**《大一字理論》**：

**不論汝問天、問地、問加班、問姻緣、問今晚吃何物，吾皆不與汝長篇大論。**  
**唯以一字示之。**

多一字則贅，少一字則啞；繁體正統為骨，生僻古字為魂，佐以東瀛假名漢字以為奇兵。大道至簡，莫過於此。

---

## 壹、核心法門（雙軌機制）

### 一、問卦式・群體共振演算法（`@Bot` / 回覆 Bot / `/ask`）
莊子曰：「大知閒閒，小知間間。」世間一切言語皆為氣機流轉。  
當閣下 `@ONE_WORD_BOT` 或以 `/ask` 叩問時，系統將採集**當下言辭**與**群內近期言語特徵之殘響**，匯入 SHA-256 混沌之鼎，再依所選演算法投射至固定字號之《壹字寶鑑》（`data/trad_dict.json`，凡 2,128 字）：

| 法門（`ALGO_MODE`） | 哲學詮釋 | 工程實現 |
| :--- | :--- | :--- |
| **`gaussian`（預設・中庸鐘形）** | 執兩用中，正而不偏；偶有奇變，如神來之筆 | 對稱分層字庫 + 正態分佈採樣（越界鏡像折疊），中心多出常用繁體，長尾偶降生僻古字與日文 |
| **`permute_hash`（乾坤洗牌）** | 牽一髮而動全身，差之毫釐，謬以千里 | UTF-8 位元組 Fisher-Yates 確定性洗牌 + 多項式滾動雜湊 |
| **`pool_resonance`（眾聲共振）** | 君子之交，隨群氣而浮沉；同聲相應，同氣相求 | 近期群內輸入特徵 XOR 滾算偏移 `mu_shift`，同一句話隨群組氛圍緩緩漂移 |

> **字庫《壹字寶鑑》分層（2,128 字，固定字號）**  
> 中宮：`common_trad` 常用繁體 **1,330 字**（穩重可讀）  
> 兩翼：`literary_trad` 文學繁體 **203 字** ＋ `jp_kanji` 和風漢字/國字 **170 字**（意境初顯）  
> 絕域：`archaic` 生僻古字 **333 字** ＋ `jp_kana` 東瀛假名 **92 字**（長尾天啟）

### 二、藏鋒式・私密暗號映射（全頻道被動監聽）
鬼谷子曰：「聖人之道陰，愚人之道陽。」  
群友可透過 `/secret add` 秘設一條映射——**「凡群內任何人出言包含（或等於）某字某詞，即應以指定之單字」**：

- **全群皆應，唯設者自知**：一旦成規，不待 `@Bot`，凡有觸發者皆應之一字；然規矩本身藏於九地之下，外人無從窺探。
- **覆蓋有度，五易而定**：同觸發詞採**後來居上（更新優先）**原則；然大道不宜朝令夕改，每條觸發詞**最多覆蓋更新 5 次**，五易之後即行鎖定，且不洩露前任設者與原定之字。
- **靜默防測**：命中暗號與演算法回應走同一條單字守衛出口，並施以 `0.3s ~ 1.1s` 隨機微抖動，杜絕側信道揣測。

---

## 貳、奉行「零成本」之清靜無為

老子云：「少則得，多則惑。」  
本 Bot 預設 **100% 純本地零成本演算法（\$0）**，無須燃燒 Token 亦能日夜不息。  
若日後欲開天眼，專案亦預留 `deepseek-flash` 低成本擴展鉤子（`LLM_ENABLED=true`）：
- 固定 System Prompt 前綴以命中自動 Context Caching
- 硬鎖 `max_tokens=4`
- 內建每日呼叫上限與費用熔斷器，超額自動無縫回退至本地法門

---

## 參、斜線法旨（指令一覽）

| 指令 | 可見範圍 | 用途 |
| :--- | :--- | :--- |
| `/ask <text>` | 公開 | 以一句話叩問《壹字寶鑑》，回你一字 |
| `/secret add <trigger> <output_char> [substring\|exact]` | **僅本人可見** | 秘設或覆蓋暗號映射（同觸發詞最多更新 5 次） |
| `/secret list` | **僅本人可見** | 查閱本人所持之生效暗號 |
| `/secret del <rule_id>` | **僅本人可見** | 抹除本人所持之暗號 |
| `/stats` | **僅管理員可見** | 檢視字庫版本與 API 用量 |

---

## 肆、開壇部署（VPS 7×24 常駐推薦）

> **前置必備**：於 Discord Developer Portal → **Bot** → 開啟 **`MESSAGE CONTENT INTENT`**，否則被動監聽之暗號法門無法觀測凡間言談。

```bash
git clone https://github.com/whgugug/ONE_WORD_BOT.git
cd ONE_WORD_BOT

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# 編輯 .env，填入你的 DISCORD_TOKEN（切勿提交 .env 至倉庫）
nano .env

python main.py
```

### 以 `systemd` 永生常駐（Ubuntu/Debian）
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

> 亦可透過 [notebooks/colab_runner.ipynb](notebooks/colab_runner.ipynb) 掛載 Google Drive 於 Colab 試行（唯 Colab 免費版有閒置斷連限制，長久之道仍推 VPS）。

---

## 伍、自定義字庫與單元測試

```bash
# 重新構築字庫（可選 --common-file 匯入更多常用繁體字）
python scripts/build_dict.py

# 執行核心單元測試（字庫分層、三大演算法、單字守衛、五次覆蓋鎖、熔斷器）
python -m unittest discover -s tests -v
```

---

## 陸、目錄結構

```text
ONE_WORD_BOT/
├── config.py                 # 環境變數與法門參數
├── main.py                   # 啟動入口
├── bot/
│   ├── discord_client.py     # 雙軌監聽、冷卻、隨機微抖動
│   └── commands.py           # /ask, /secret, /stats 斜線指令
├── core/
│   ├── normalizer.py         # 清洗與 OpenCC 簡繁歸一
│   ├── dict_loader.py        # 《壹字寶鑑》字號查詢
│   ├── algo_engine.py        # 正態 / 混洗 / 群體共振引擎
│   ├── rule_engine.py        # 暗號仲裁引擎
│   ├── output_guard.py       # 嚴格單字守衛
│   └── llm_client.py         # DeepSeek 可選低成本擴展（預設關閉）
├── storage/db.py             # SQLite (WAL) 持久化
├── scripts/build_dict.py     # 字典構築腳本
├── data/trad_dict.json       # 固定字號混合字庫
├── notebooks/colab_runner.ipynb
└── tests/test_core.py
```

---

*萬法歸宗，不立文字，唯留一字。*
