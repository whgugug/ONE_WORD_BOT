<p align="center">
  <b>简体中文</b> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.en.md">English</a> | <a href="README.ja.md">日本語</a>
</p>

# 壹字（ONE_WORD_BOT）

> **“天地有大美而不言，万象归一，一字足以蔽之。”**  
> — *《大一字论·开宗明义》*

世人皆言多言数穷，喋喋不休而不得其要。古有庄周梦蝶，不知周之梦为蝴蝶与，蝴蝶之梦为周与；又有鬼谷子论捭阖阴阳，谓“藏于九地之下，动于九天之上”。  
至于近代坊间所谓“大睡理论”，无非万虑皆空、化繁为简；今本项目更进一步，融汇诸子百家之余绪，去芜存菁，升华为——**《大一字理论》**：

**不论汝问天、问地、问加班、问姻缘、问今晚吃何物，吾皆不与汝长篇大论。**  
**唯以一字示之。**

多一字则赘，少一字则哑；繁体正统为骨，生僻古字为魂，佐以东瀛假名汉字以为奇兵。大道至简，莫过于此。

---

## 壹、核心法门（双轨机制）

### 一、问卦式・群体共振算法（`@Bot` / 回复 Bot / `/ask`）
庄子曰：“大知闲闲，小知间间。”世间一切言语皆为气机流转。  
当阁下 `@ONE_WORD_BOT` 或以 `/ask` 叩问时，系统将采集**当下言辞**与**群内近期言语特征之残响**，汇入 SHA-256 混沌之鼎，再依所选算法投射至固定字号之《壹字宝鉴》（`data/trad_dict.json`，凡 2,128 字）：

| 法门（`ALGO_MODE`） | 哲学诠释 | 工程实现 |
| :--- | :--- | :--- |
| **`gaussian`（默认・中庸钟形）** | 执两用中，正而不偏；偶有奇变，如神来之笔 | 对称分层字库 + 正态分布采样（越界镜像折叠），中心多出常用繁体，长尾偶降生僻古字与日文 |
| **`permute_hash`（乾坤洗牌）** | 牵一发而动全身，差之毫厘，谬以千里 | UTF-8 字节 Fisher-Yates 确定性洗牌 + 多项式滚动哈希 |
| **`pool_resonance`（众声共振）** | 君子之交，随群气而浮沉；同声相应，同气相求 | 近期群内输入特征 XOR 滚算偏移 `mu_shift`，同一句话随群组氛围缓缓漂移 |

> **字库《壹字宝鉴》分层（2,128 字，固定字号）**  
> 中宫：`common_trad` 常用繁体 **1,330 字**（稳重可读）  
> 两翼：`literary_trad` 文学繁体 **203 字** ＋ `jp_kanji` 和风汉字/国字 **170 字**（意境初显）  
> 绝域：`archaic` 生僻古字 **333 字** ＋ `jp_kana` 东瀛假名 **92 字**（长尾天启）

### 二、藏锋式・私密暗号映射（全频道被动监听）
鬼谷子曰：“圣人之道阴，愚人之道阳。”  
群友可通过 `/secret add` 秘设一条映射——**“凡群内任何人出言包含（或等于）某字某词，即应以指定之单字”**：

- **全群皆应，唯设者自知**：一旦成规，不待 `@Bot`，凡有触发者皆应之一字；然规矩本身藏于九地之下，外人无从窥探。
- **覆盖有度，五易而定**：同触发词采**后来居上（更新优先）**原则；然大道不宜朝令夕改，每条触发词**最多覆盖更新 5 次**，五易之后即行锁定，且不泄露前任设者与原定之字。
- **静默防测**：命中暗号与算法回应走同一条单字守卫出口，并施以 `0.3s ~ 1.1s` 随机微抖动，杜绝侧信道揣测。

---

## 贰、奉行“零成本”之清静无为

老子云：“少则得，多则惑。”  
本 Bot 默认 **100% 纯本地零成本算法（\$0）**，无须燃烧 Token 亦能日夜不息。  
若日后欲开天眼，项目亦预留 `deepseek-flash` 低成本扩展钩子（`LLM_ENABLED=true`）：
- 固定 System Prompt 前缀以命中自动 Context Caching
- 硬锁 `max_tokens=4`
- 内建每日调用上限与费用熔断器，超额自动无缝回退至本地法门

---

## 叁、斜线法旨（指令一览）

| 指令 | 可见范围 | 用途 |
| :--- | :--- | :--- |
| `/ask <text>` | 公开 | 以一句话叩问《壹字宝鉴》，回你一字 |
| `/secret add <trigger> <output_char> [substring\|exact]` | **仅本人可见** | 秘设或覆盖暗号映射（同触发词最多更新 5 次） |
| `/secret list` | **仅本人可见** | 查阅本人所持之生效暗号 |
| `/secret del <rule_id>` | **仅本人可见** | 抹除本人所持之暗号 |
| `/stats` | **仅管理员可见** | 检视字库版本与 API 用量 |

---

## 肆、开坛部署（VPS 7×24 常驻推荐）

> **前置必备**：于 Discord Developer Portal → **Bot** → 开启 **`MESSAGE CONTENT INTENT`**，否则被动监听之暗号法门无法观测凡间言谈。

```bash
git clone https://github.com/whgugug/ONE_WORD_BOT.git
cd ONE_WORD_BOT

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# 编辑 .env，填入你的 DISCORD_TOKEN（切勿提交 .env 至仓库）
nano .env

python main.py
```

### 以 `systemd` 永生常驻（Ubuntu/Debian）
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

> 亦可通过 [notebooks/colab_runner.ipynb](notebooks/colab_runner.ipynb) 挂载 Google Drive 于 Colab 试行（唯 Colab 免费版有闲置断连限制，长久之道仍推 VPS）。

---

## 伍、自定义字库与单元测试

```bash
# 重新构筑字库（可选 --common-file 导入更多常用繁体字）
python scripts/build_dict.py

# 执行核心单元测试（字库分层、三大算法、单字守卫、五次覆盖锁、熔断器）
python -m unittest discover -s tests -v
```

---

## 陆、目录结构

```text
ONE_WORD_BOT/
├── config.py                 # 环境变量与法门参数
├── main.py                   # 启动入口
├── bot/
│   ├── discord_client.py     # 双轨监听、冷却、随机微抖动
│   └── commands.py           # /ask, /secret, /stats 斜线指令
├── core/
│   ├── normalizer.py         # 清洗与 OpenCC 简繁归一
│   ├── dict_loader.py        # 《壹字宝鉴》字号查询
│   ├── algo_engine.py        # 正态 / 混洗 / 群体共振引擎
│   ├── rule_engine.py        # 暗号仲裁引擎
│   ├── output_guard.py       # 严格单字守卫
│   └── llm_client.py         # DeepSeek 可选低成本扩展（默认关闭）
├── storage/db.py             # SQLite (WAL) 持久化
├── scripts/build_dict.py     # 字典构筑脚本
├── data/trad_dict.json       # 固定字号混合字库
├── notebooks/colab_runner.ipynb
└── tests/test_core.py
```

---

*万法归宗，不立文字，唯留一字。*
