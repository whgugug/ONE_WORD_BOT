<p align="center">
  <a href="README.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.en.md">English</a> | <b>日本語</b>
</p>

# 壹字（ONE_WORD_BOT）

> **「天地に大美ありて言わず。万象は一に帰し、ただ一字にてこれを蔽う。」**  
> — *『大一字論・開宗明義』*

世の人々は多言して窮まり、喋々喃々と語れども要諦を得ず。古に荘周が胡蝶の夢を見しことあり、また鬼谷子は捭闔陰陽を論じて「九地の下に蔵し、九天の上に動く」と説けり。  
近代の俗に謂う「大睡理論」は、万慮を空じて繁を簡に化すのみ。今、本プロジェクトは諸子百家の余緒を融会し、蕪を去り菁を存してこれを昇華せしむ——すなわち**『大一字理論』**なり。

**天を問うも、地を問うも、残業を問うも、縁を問うも、今宵の夕餉を問うも、吾は長談義をせぬ。**  
**ただ一字を以ってこれを示すのみ。**

一字多ければ贅、一字少なければ唖。正統なる繁体字を骨とし、稀なる古字を魂とし、大和の仮名・漢字を奇兵として添う。大道は至簡なり。これに過ぐるものなし。

---

## 壱、核心の法門（双軌機構）

### 一、問卦式・群体共振アルゴリズム（`@Bot` / Bot への返信 / `/ask`）
荘子曰く「大知は閑閑たり、小知は間間たり」と。世の一切の言葉は気機の流転に他ならぬ。  
`@ONE_WORD_BOT` または `/ask` にて叩問せしとき、本システムは**いま発せられた言葉**と**チャンネル内の直近入力特徴の残響**を採集し、SHA-256 の混沌の鼎に投じて、固定字号の『壹字宝鑑』（`data/trad_dict.json`、全 2,128 字）へと写像する。

| 法門（`ALGO_MODE`） | 哲学的解釈 | 技術的実装 |
| :--- | :--- | :--- |
| **`gaussian`（既定・中庸鐘形）** | 両端を執りて中を用う。正にして偏らず、時に神来の一筆あり | 対称階層字庫 ＋ 正規分布サンプリング（範囲外は鏡像折り返し）。中心は常用繁体字、裾野に稀古字と日本語を配置 |
| **`permute_hash`（乾坤洗牌）** | 一髪を引けば全身が動く。毫釐の差が千里の謬となる | UTF-8 バイト列の Fisher-Yates 決定論的シャッフル ＋ 多項式ローリングハッシュ |
| **`pool_resonance`（衆声共振）** | 君子の交わりは群気に随いて浮沈す。同声相応じ、同気相求む | 直近の群内入力特徴を XOR 畳み込みして `mu_shift` に反映。同じ言葉でも場の空気で緩やかに漂う |

> **字庫『壹字宝鑑』の階層（2,128 字・固定字号）**  
> 中宮：`common_trad` 常用繁体字 **1,330 字**（安定して読みやすい）  
> 両翼：`literary_trad` 文学繁体字 **203 字** ＋ `jp_kanji` 日本語漢字/国字 **170 字**（情緒の彩り）  
> 絶域：`archaic` 稀古字 **333 字** ＋ `jp_kana` 平仮名・片仮名 **92 字**（裾野の天啓）

### 二、蔵鋒式・私密暗号マッピング（全チャンネル受動監視）
鬼谷子曰く「聖人の道は陰なり、愚人の道は陽なり」と。  
メンバーは `/secret add` により密かに規則を定め得る——**「サーバー内の何者かが特定の語句を含む（または等しい）発言をした際、指定の一字を返す」**：

- **全群が応じ、設者のみが知る**：一度定めれば `@Bot` は不要。誰の発言でも発動するが、規則そのものは九地の下に蔵され、他者は窺い知れぬ。
- **上書き可能、ただし五度まで**：同一トリガー語は**後発優先（更新優先）**。されど大道は朝令暮改を忌むゆえ、**最大 5 回**まで更新可能とし、五度でロックされる（前の設定者や元の出力字は一切漏らさない）。
- **側信道対策ジッター**：暗号命中時も通常アルゴリズム応答も同一の単字ガードを通過し、`0.3s ~ 1.1s` の一様ランダム遅延を付与することで、応答速度からの推測を防ぐ。

---

## 弐、「零コスト」という清静無為

老子曰く「少なきときは則ち得、多きときは則ち惑う」と。  
本 Bot は既定で **100% ローカル・API コスト \$0** にて稼働する。  
さらに天眼を開きたい場合は、`deepseek-flash` の低コスト拡張フック（`LLM_ENABLED=true`）も既に内蔵している：
- 自動 Context Caching を狙った固定 System Prompt プレフィックス
- 出力トークン上限を `max_tokens=4` に厳格固定
- 日次の呼び出し回数・費用サーキットブレーカーにより、超過時は自動でローカル法門へ無停止フォールバック

---

## 参、スラッシュコマンド一覧

| コマンド | 可視範囲 | 用途 |
| :--- | :--- | :--- |
| `/ask <text>` | 公開 | 一句を投じて『壹字宝鑑』より一字を得る |
| `/secret add <trigger> <output_char> [substring\|exact]` | **本人のみ表示** | 暗号の新規登録または上書き（同一トリガー最大 5 回更新） |
| `/secret list` | **本人のみ表示** | 自身が設定した有効な暗号一覧を表示 |
| `/secret del <rule_id>` | **本人のみ表示** | 自身の暗号を削除 |
| `/stats` | **管理者のみ表示** | 字庫バージョンと日次 API 使用量を確認 |

---

## 肆、開壇デプロイ（VPS 24時間常駐を推奨）

> **必須設定**：Discord Developer Portal → **Bot** にて **`MESSAGE CONTENT INTENT`** を有効化すること。無効の場合、受動監視の暗号法門は発言内容を観測できない。

```bash
git clone https://github.com/whgugug/ONE_WORD_BOT.git
cd ONE_WORD_BOT

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# .env を編集し DISCORD_TOKEN を記入（.env は絶対にコミットしないこと）
nano .env

python main.py
```

### `systemd` による常駐化（Ubuntu/Debian）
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

> Google Drive 永続化を用いた Colab 起動用ノートブック [notebooks/colab_runner.ipynb](notebooks/colab_runner.ipynb) も同梱（24時間稼働には VPS を推奨）。

---

## 伍、字庫の再構築とテスト

```bash
# 字庫を再構築（--common-file で追加の常用繁体字を取り込み可能）
python scripts/build_dict.py

# ユニットテスト実行（階層構成・3種アルゴリズム・単字ガード・5回更新ロック・予算ブレーカー）
python -m unittest discover -s tests -v
```

---

## 陸、ディレクトリ構成

```text
ONE_WORD_BOT/
├── config.py                 # 環境変数とアルゴリズム設定
├── main.py                   # エントリポイント
├── bot/
│   ├── discord_client.py     # 双軌リスナー・クールダウン・ジッター
│   └── commands.py           # /ask, /secret, /stats コマンド
├── core/
│   ├── normalizer.py         # 正規化・OpenCC 簡繁変換
│   ├── dict_loader.py        # 『壹字宝鑑』字号検索
│   ├── algo_engine.py        # 正規分布 / 洗牌 / 群体共振エンジン
│   ├── rule_engine.py        # 暗号マッチング・仲裁
│   ├── output_guard.py       # 厳格な単字出力ガード
│   └── llm_client.py         # DeepSeek オプション拡張（既定オフ）
├── storage/db.py             # SQLite (WAL) 永続化
├── scripts/build_dict.py     # 字庫生成スクリプト
├── data/trad_dict.json       # 固定字号の混合字庫
├── notebooks/colab_runner.ipynb
└── tests/test_core.py
```

---

*万法は一に帰す。文字を立てず、ただ一字のみを留む。*
