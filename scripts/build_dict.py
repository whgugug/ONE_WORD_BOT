"""Build a deterministic layered dictionary for ONE_WORD_BOT.

Layout (optimized for Gaussian sampling centered at mu = count / 2):
  - Outer left tail:   Japanese kana + curated rare/archaic chars
  - Inner shoulders:   Literary/poetic Traditional Chinese + Japanese kanji/kokuji
  - Center peak (mu):  Common Traditional Chinese characters
  - Inner shoulders:   Japanese kanji/kokuji + literary/poetic Traditional Chinese
  - Outer right tail:  Curated rare/archaic chars + Japanese kana

Usage:
    python scripts/build_dict.py
    python scripts/build_dict.py --common-file /path/to/moe_4808.txt
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT = BASE_DIR / "data" / "trad_dict.json"

# Curated high-frequency & expressive Traditional Chinese characters (center band).
COMMON_TRAD_SOURCE = (
    "一乙丁七九了二人入八刀力十又三上下丈口土士夕大女子小山川工己已巾干弓才"
    "不中丹之五井元允公六內友反天太夫少尺引心戈戶手支文斗斤方日曰月木欠止"
    "比毛氏水火爪父片牙牛犬王井互予云切化午升半古句只叫可台史右司四外失央"
    "孕字安宅宇守存季寺尖年式忙成扣托收旨早旬曲更書未末本札正母民永求玄玉"
    "甘生田由甲申白皮皿目矛矢石示禾穴立竹米糸羊羽老而耳肉臣自至舌舟色血行"
    "衣西交件企光全共冰列刑划合吉同名后向回在因地多她好如存守宇安字寺州帆"
    "年成早旭有曲朱朵次池汗污江百竹米色行衣西各吃嗎呢吧呀啊哦喔哈嘿嘻哼唉"
    "休伏伸似位低住佑佔何作你來兵冷初利別判助努劫君吞吟否含吸吹呈告呢味命"
    "和固圖址均坐坑坊壯夾妨妥妙妖妻始姐姓委季孤學宅完宏宗官定宜寶實對小"
    "尾局居屈山崗島岩岸嶺峰岳崖巒峽川州巡工巧巨巫差布希帖帕帝師席帳常帽幕"
    "平幸幻幽廣延建弄式弓引弟張弦弱彈強歸當錄影徑彼往待很律後徒得從微德心"
    "必忍志忘忙忠快念忽怎怒怕思急怨怪恆恐恢復恥恨恩悄悅悉悔悟悠患您惡悲悶"
    "情驚惑惜惠惡惰惱想意愛感慈態慢慣慧慮慰慶憂憐憑懂應懶懷懸懼戀我或戰截"
    "戲戶房所扇手才打托批找承把抑抓投折拔拖招拜括拾持指按挑挖挺捐捕捧捨捲"
    "捷排掛採探接控推掩提插換握援揚搬搭搶攜播撐擇操擋擔擬擠擦舉擴擺擾支收"
    "改攻放政故效敏救敗教敢散敬數整文斗料斜斥斬斷方於旁旅旋族旗既日旦早旬"
    "明昏易昔星映春昨昭是時晉晚晨普景晴晶智暖暗暫暮暴曆曉曙曲更書曾替最會"
    "月有朋服望朝期木未末本朵材村束杯東松板林果枝架柏某染柔查柴柱柳校株核"
    "根格桃案桌桑梅條梨棄森植椅樓樂模樣樹橋機橡權次欣欲歐款歇歌正此步武歲"
    "歸死殘段殺毅母每毒比毛毫氣水永求汗江池決沉沒沖沙河油治沿泉法泡波注淚"
    "泰泳洋洗洛流淺海浮浴酒消涉湧涵涼液清淵減渡溫港湖湯源準溜溝溪溶滾滿漁"
    "漂漆演漠漫漲潮澈澄激濃濟濕灣火灰災炎炭烈烹無然煙照煩煮熊熟熱燃燈燕營"
    "燥爆爐爪爬愛父爺片版牙牛牧物特犬犯狀狂狐狗狠獨狼猛猜貓獻玄率玉王玩珍"
    "珠班現球理琴環璧瓜瓣甘甜生產用田由申電男界留畢略番異畫當疆白百的皆皇"
    "皮皺皿盈益盒盛盤盟盡監目直相盼盾省眉看真眠眼眾睛睡督瞞瞧知短石砂研破"
    "硬碎碑碧碩確碼磁磨禮示社祈祝神票禁福禍私秋科秒秘租移程稅穩空穿突窗窮"
    "窺立站章童端竹笑笛符第筆等策答算管箭節篇範築簡簽米類粉粒粗精糖糕系紀"
    "約紅紋納純紙級紛素索紫累細終組結絕絡給統絲經綠網綿緊線總繁織繪繩續缺"
    "置署罰美群義羽習翻老考者而耐聊聯聰聲職聽肉肥肩肯育背胃胸能脈脆脫腦腳"
    "臉膽自臭至致與興舊舌舍舒舞舟航般船良色花芳芽苗若苦英茅草荒茶荷菊菜落"
    "葉著葛萬藍藏藥藻蘭處虛號蟲虹蛇蛋蝶融血行術街衛衡衣表袋被補裝裏製複西"
    "要覆見規視覺覽角解言訂計訊討訓記訪設許訴診評詞詢試詩話該詳認語誠誤說誰"
    "調請諒論諸諾謀講謝證識護讀變讓谷豆豈豐象豪貝負財貧貨貪責貴買費貿賀資"
    "賺賞賢賣質贏赤赫走赴起超越趣足跑距跟路跳踏身車軌軒軟軸較輕載輪輸轉辛"
    "辦辭農近迎返這追退送逃透逐途逗通逛速造連週進遊運過道達違遙遠適遲遷選"
    "遺避還邊邦那邪郵都鄉配酒酷醒酸醉醫采釋重野量金針釣鈴銀銅銘錄錢錦錯鍋"
    "鍵鎮鏡鐘鐵長門閃閉開閒間關閣防阻附降限院除陪陳陸陽陰隊階際隱雜難雨雪"
    "雲零雷電需震霜霧露靈青靜非面音韻響頂順須頓預領頭題額顏願類顧顯風飄飛"
    "食飯飲飽飾餅養餘館首香馬馳驅駐駕驗驚骨高鬼魂魔魚鮮鳥鳴鳳鴨鶴鹽鹿麗麥"
    "黃黑默點黨鼓鼠齊齒龍龜"
    # Additional expressive daily/colloquial/philosophical chars
    "傲冷暖甜苦辣鹹酸澀淡濃輕重高低遠近寬窄深淺明暗乾濕軟硬快慢早晚久暫"
    "真假虛實善惡美醜是非得失成敗生死榮辱興衰聚散離合喜怒哀樂驚恐憂思悲歡"
    "空無有無夢幻泡影煙雲霞霓虹霜雪雨露風雷電潮汐浪濤淵澤溪澗川谷嶺岳岫"
    "松竹梅蘭菊荷蓮杏桃李櫻楓柳柏椿桂桐藤苔藻萱蒲荷葦蒼翠碧青紫紅黃藍白"
    "玄素朱緋絳橙金銀銅鐵玉琥珀翡翠琉璃珊瑚瑪瑙鐘磬瑟琴箏笛簫鼓鈴鐺鐸"
    "酒茶茗咖啡粥湯羹糕餅果蔬瓜棗栗柿梨橘柚荔莓芒蕉檸檬梨櫻桃"
    "喵汪咕嗷吱嘩啪砰叮噹咚鏘嗚嗡嘶吼嘯吟嘆啼泣笑哭鬧跑跳走飛浮沉滾爬"
)

# Literary, poetic & less common Traditional Chinese chars (inner shoulders).
LITERARY_TRAD_SOURCE = (
    "逍遙磅礴瀰漫旖旎氤氳蹉跎徬徨躊躇玲瓏剔透璀璨瑰麗婉轉婀娜瀟灑飄逸"
    "雋永淵博邃密幽玄寂寥曠達慷慨酣暢淋漓馥郁氤氳蒼茫寥廓磅礡縹緲澄澈"
    "皎潔晶瑩皓月朔望晦暝晨曦暮靄晚霞朝露煙嵐霏微霪雨霢霂滂沱淅瀝潺湲"
    "漣漪瀲灩澎湃洶湧湍急漩渦滄溟泓澄湛藍縹碧赭石殷紅黛青玄黃素練縞素"
    "瓊瑤玉砌雕梁畫棟簷角飛檐迥廊曲徑幽谷空山孤舟扁舟帆檣舵櫓錨碇礁石"
    "鯤鵬鴻鵠玄鳥翡翠鴛鴦鶺鴒鶴唳猿啼蟬噪蛙鳴螢火蝶舞蛛網蠹魚蝸牛螻蟻"
    "嵯峨崢嶸崎嶇蜿蜒縈迴瀰漫靉靆嵐氣霧靄瘴癘菁蕪蓊鬱蒼翠葳蕤芳菲芬芳"
    "邂逅繾綣纏綿眷戀思慕輾轉反側寤寐悵惘唏噓感喟嗟嘆慟哭哽咽頷首顰眉"
    "凝眸佇立憑欄眺望逡巡躑躅迤邐徜徉遨遊棲遲隱逸歸隱躬耕垂釣泛舟對弈"
    "書畫篆刻金石碑帖墨硯紙筆箋帛錦緞綺羅綾羅綢緞襦裙簪釵鈿釧珮環玦璧"
)

# Curated rare / archaic Traditional Chinese chars (outer tails, BMP-safe for Discord fonts).
ARCHAIC_RARE_SOURCE = (
    "龘靐麤齉爨灩鬱驫鱻猋雥靌厸彑氼羕芔艸茻朢朣朧曨曄晢晈昉旻昊"
    "熀熻熾燔燼燾燧爝爨爻爼牗牜犖犧狅狤狿猻獃玃玊玦玠琀琁琄琈琳琋"
    "瑅瑑瑋瑥瑪瑲瑸瑹瑺璅璆璈璇璊璉璌璕璛璝璞璟璠璡璣璦璨璩璫璯環"
    "璵璸璹璼璽璿瓀瓅瓆瓈瓊瓌瓎瓏瓔瓓瓖瓛瓞瓟瓠瓢瓣瓤瓨瓬瓰瓴瓲瓵"
    "甀甁甃甄甇甈甉甋甌甎甐甑甒甓甕甖甗甘甚甜甝甞甬甠甡甤甥甦甫"
    "閽闕闡闢闞闟闠闡闢闣闤闥阠阪阬阰阮阱防陔陘陛陟陡陧陫陭陯陱"
    "靝靟靣靤靥靧靨靪靫靬靭靮靯靰靱靲靳靴靵靶靷靸靹靺靻靼靽靾靿"
    "韂韄韅韆韇韈韉韊韋韌韍韎韏韐韑韒韓韔韕韖韗韘韙韚韛韜韝韞韟"
    "韠韡韢韣韤韥韭韮韨韯韰韱韲音韴韵韶韷韸韹韺韻韼韽韾響頀頁頂"
    "鬖鬗鬘鬙鬚鬛鬜鬝鬞鬟鬠鬡鬢鬣鬥鬦鬧鬨鬩鬪鬫鬬鬭鬮鬯鬰鬱鬲鬳"
    "鸇鸈鸉鸊鸋鸌鸍鸎鸏鸐鸑鸒鸓鸔鸕鸖鸗鸘鸙鸚鸛鸜鸝鸞鳥鸤鳩鸧"
    "鼎鼏鼐鼑鼒鼓鼔鼕鼖鼗鼘鼙鼚鼛鼜鼝鼞鼟鼠鼡鼢鼣鼤鼥鼦鼧鼨鼩鼪"
    "龜龝龞龠龡龢龣龤龥"
)

# Curated Japanese kanji / kokuji (inner shoulders, mixes well with Traditional Chinese).
JAPANESE_KANJI_SOURCE = (
    "凪峠辻咲桜鶴働枠込塀畠畑鰯鰹鱈鯵鮎鮭鯉鯖鯛鯨鳩鴨鷹鶯"
    "駅絵覚観関気帰挙狭郷経軽暁撃県険検権献研厳広鉱黒国斎"
    "剤済桜雑残賛糸児辞実写社釈寿収渋従獣縦術処条乗状剰嬢"
    "条畳浄譲醸職寝慎尽図粋数枢瀬声静斉摂窃説専戦浅潜繊禅"
    "祖壮双争装総蔵臓荘帯滞択沢単団弾断遅昼鋳庁聴鎮逓転伝"
    "点党盗燈灯当独読届縄難弐脳覇廃拝売発髪抜晩蛮秘辺変弁"
    "歩宝豊砲没翻毎万満黙薬訳遊与誉予揺様養覧両励礼霊暦恋"
    "炉労楼録湾"
)

# Curated Japanese Hiragana & Katakana (outer tails).
JAPANESE_KANA_SOURCE = (
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほ"
    "まみむめもやゆよらりるれろわをん"
    "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホ"
    "マミムメモヤユヨラリルレロワヲン"
)


def _dedupe(seq: str, seen: set[str]) -> list[str]:
    out: list[str] = []
    for ch in seq:
        if ch.isspace() or ch in seen:
            continue
        if len(ch) == 1:
            seen.add(ch)
            out.append(ch)
    return out


def _load_extra_common(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return "".join(ch for ch in text if "\u4e00" <= ch <= "\u9fff")


def build_dictionary(common_file: Path | None = None) -> dict:
    seen: set[str] = set()

    common_raw = COMMON_TRAD_SOURCE
    if common_file is not None:
        common_raw = _load_extra_common(common_file) + common_raw

    common = _dedupe(common_raw, seen)
    literary = _dedupe(LITERARY_TRAD_SOURCE, seen)
    jp_kanji = _dedupe(JAPANESE_KANJI_SOURCE, seen)
    archaic = _dedupe(ARCHAIC_RARE_SOURCE, seen)
    jp_kana = _dedupe(JAPANESE_KANA_SOURCE, seen)

    # Split shoulders and tails symmetrically so Gaussian(mu=len/2) puts
    # common Traditional Chinese in the center, literary & JP kanji on the
    # shoulders, and archaic + kana on both outer tails.
    lit_l, lit_r = literary[::2], literary[1::2]
    jk_l, jk_r = jp_kanji[::2], jp_kanji[1::2]
    arc_l, arc_r = archaic[::2], archaic[1::2]
    kn_l, kn_r = jp_kana[::2], jp_kana[1::2]

    ordered: list[tuple[str, str]] = []
    ordered.extend((c, "jp_kana") for c in kn_l)
    ordered.extend((c, "archaic") for c in arc_l)
    ordered.extend((c, "jp_kanji") for c in jk_l)
    ordered.extend((c, "literary_trad") for c in lit_l)
    ordered.extend((c, "common_trad") for c in common)
    ordered.extend((c, "literary_trad") for c in lit_r)
    ordered.extend((c, "jp_kanji") for c in jk_r)
    ordered.extend((c, "archaic") for c in arc_r)
    ordered.extend((c, "jp_kana") for c in kn_r)

    chars = [
        {"idx": i, "char": ch, "pool": pool}
        for i, (ch, pool) in enumerate(ordered)
    ]

    counts: dict[str, int] = {}
    for item in chars:
        counts[item["pool"]] = counts.get(item["pool"], 0) + 1

    return {
        "version": "v1.1-trad-archaic-jp",
        "count": len(chars),
        "pool_counts": counts,
        "chars": chars,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build ONE_WORD_BOT dictionary JSON")
    parser.add_argument(
        "--common-file",
        type=Path,
        default=None,
        help="Optional UTF-8 text file containing extra common Traditional Chinese chars",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"Output JSON path (default: {DEFAULT_OUT})",
    )
    args = parser.parse_args()

    payload = build_dictionary(args.common_file)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {payload['count']} chars to {args.out}")
    print(f"Pools: {payload['pool_counts']}")


if __name__ == "__main__":
    main()
