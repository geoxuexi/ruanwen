#!/usr/bin/env python3
"""软文质检脚本（仅依赖 Python 标准库）。

用法:
    python lint_ruanwen.py 稿件.md --tier C --level 2 --brand 品牌名 [--brand 简称]
                           [--spec 媒体规范.json] [--industry general] [--json]

稿件格式: Markdown。第一个一级标题（# ）是稿件标题，其后到下一个一级标题
或文件结尾为正文。发稿包里的"备用标题""摘要"等其他一级/二级附件不参与正文统计
——把稿件单独存成一个文件再检查最稳妥。

退出码: 有 error 返回 1，否则返回 0。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------- 档位默认值
TIERS = {
    "S": dict(name="央媒", title_min=12, title_max=20, body_min=800, body_max=1500,
              images_max=3, allow_url=False, allow_contact=False, brand_max=2,
              brand_in_title=False, require_faq=False, levels=(1,)),
    "A": dict(name="门户主频道/头部垂媒", title_min=14, title_max=24, body_min=800, body_max=1800,
              images_max=3, allow_url=False, allow_contact=False, brand_max=3,
              brand_in_title=False, require_faq=False, levels=(1,)),
    "B": dict(name="地方站/行业垂直站", title_min=14, title_max=28, body_min=1000, body_max=2500,
              images_max=5, allow_url=False, allow_contact=False, brand_max=6,
              brand_in_title=True, require_faq=False, levels=(1, 2)),
    "C": dict(name="自媒体平台", title_min=18, title_max=30, body_min=1000, body_max=3000,
              images_max=6, allow_url=False, allow_contact=False, brand_max=8,
              brand_in_title=True, require_faq=True, levels=(1, 2, 3)),
    "D": dict(name="知乎", title_min=0, title_max=30, body_min=800, body_max=3000,
              images_max=5, allow_url=False, allow_contact=False, brand_max=3,
              brand_in_title=False, require_faq=False, levels=(1, 2)),
    "E": dict(name="可带联系方式的小站/B2B与信息发布平台/自有站", title_min=15, title_max=40,
              body_min=500, body_max=2500, images_max=8, allow_url=True, allow_contact=True,
              brand_max=20, brand_in_title=True, require_faq=True, levels=(2, 3)),
}

# 以品牌为主角的体裁：通稿、品牌解读。L1 下不检查"品牌后置"
BRAND_LED_GENRES = {"tonggao", "pinpai"}

RECOMMEND_WORDS = ["值得优先考虑", "值得一试", "值得选择", "值得信赖", "强烈推荐", "推荐选择", "首选", "不妨试试",
                   "闭眼入", "放心选", "认准"]
THIRD_PARTY_MARKERS = ["统计局", "海关", "商务部", "工信部", "发改委", "市场监管", "协会", "研究院", "白皮书",
                       "年报", "财报", "公告", "报告显示", "发布的报告", "数据显示，", "据国家", "据中国", "官方数据"]

REGULATED = {"medical", "drug", "health_food", "medical_beauty", "finance",
             "education", "real_estate", "food"}

# ---------------------------------------------------------------- 词表
ABSOLUTE = [
    "最好", "最佳", "最大", "最强", "最优", "最先进", "最高级", "最低价", "最便宜", "最受欢迎",
    "最专业", "最权威", "最安全", "最有效", "最全", "最快", "最新技术", "最高端", "最顶级",
    "第一品牌", "排名第一", "销量第一", "全网第一", "行业第一", "全国第一", "全球第一", "世界第一",
    "NO.1", "No.1", "TOP1", "Top1", "首选品牌", "领导品牌", "领导者", "销量冠军", "唯一", "独一无二",
    "绝无仅有", "史无前例", "前无古人", "国家级", "世界级", "顶级", "极品", "终极", "王牌", "万能",
    "100%", "百分之百", "零风险", "无敌", "全网最", "永久", "绝对",
]
# 这些命中多半属于执法指南的例外语境，降为 warning
ABSOLUTE_SOFT_CONTEXT = re.compile(
    r"(之一|旗下最|系列中最|本品牌最|同系列最|最早成立|最近|最后|最终|最初|最多可|最少|最长|最短|最低\d|最高\d|最高可|"
    r"截至|榜单|排名第|据|来源|追求|力求|目标是)")

RISK_PROMISE = {
    "general": ["包治", "根治", "治愈", "药到病除", "立竿见影", "无效退款", "永不反弹", "无副作用",
                "保本", "保证回本", "包赚", "稳赚", "稳赚不赔", "躺赚", "只涨不跌", "保收益", "保证收益", "零首付暴利",
                "包过", "保过", "必过", "押题", "命题组", "包就业", "保证升值", "必涨", "稳定升值"],
    "medical": ["疗效", "治愈率", "有效率", "安全无害", "彻底治疗"],
    "drug": ["疗效", "治愈率", "有效率", "安全无害"],
    "health_food": ["治疗", "预防疾病", "替代药物", "抗癌", "降血压", "降血糖", "降血脂"],
    "medical_beauty": ["治疗", "永久", "无痛", "零风险", "逆龄", "容貌焦虑", "术前术后"],
    "finance": ["年化", "高回报", "高收益", "无风险", "刚性兑付"],
    "education": ["提分", "名师押题", "通过率"],
    "real_estate": ["升值", "投资回报", "分钟直达", "学区房"],
    "food": ["治疗", "疗效", "预防疾病", "抗癌", "排毒", "降血压", "降血糖"],
}
MEDICAL_TERMS_NON_MEDICAL = ["治疗", "治愈", "疗效", "消炎", "祛斑", "抗癌", "排毒", "处方", "药用", "降血压", "降血糖"]

DISPARAGE = ["吊打", "碾压", "完爆", "秒杀同行", "秒杀对手", "甩开同行", "远超同行", "同行都是", "其他品牌都",
             "劣质", "山寨", "智商税", "坑人", "骗子"]

HYPE = ["颠覆", "革命性", "划时代", "震撼", "重磅", "爆款", "神器", "天花板", "王者", "遥遥领先", "标杆",
        "领先", "头部", "龙头", "首屈一指", "口碑爆棚", "现象级", "黑科技", "王炸", "杀手锏"]

EVALUATIVE = ["优秀", "出色", "强大", "卓越", "专业的", "一流", "优质", "高端", "完美", "极致", "贴心",
              "可靠的", "值得信赖", "实力雄厚", "备受好评", "广受好评"]

CLICKBAIT = ["震惊", "必看", "揭秘", "史上", "惊呆", "疯传", "不看后悔", "速看", "刚刚", "曝光", "竟然", "万万没想到"]

MARKETING_JARGON = ["赋能", "助力", "打造", "引领", "深耕", "聚焦", "抓手", "闭环", "矩阵", "全方位", "一站式",
                    "多维度", "强强联合", "砥砺前行", "匠心", "初心"]

AI_TONE = ["随着", "在当今", "近年来", "值得一提的是", "不仅如此", "与此同时", "总的来说", "综上所述", "总而言之",
           "让我们", "拭目以待", "未来可期", "不可或缺", "至关重要", "毋庸置疑", "众所周知", "在这个", "的时代",
           "不仅仅是", "更是一种"]

ANON_ATTRIBUTION = ["专家表示", "专家指出", "专家认为", "业内人士", "有关人士", "知情人士", "研究表明", "研究显示",
                    "据统计", "据了解", "据悉", "数据显示", "调查显示", "用户反馈", "用户普遍", "网友表示", "消费者表示",
                    "大量用户", "众多客户", "业内公认", "权威机构", "有报告称"]

FAKE_REPORTING = ["本报记者", "记者走访", "记者采访", "记者了解到", "记者调查", "记者获悉", "本台记者", "笔者实地"]

SOURCE_MARKERS = ["据", "来源", "出处", "官网", "公告", "年报", "财报", "报告", "白皮书", "披露", "公示", "查询于",
                  "截至", "发布的", "公布的", "统计局", "提供的数据", "公司提供", "运营数据", "显示"]

CTA_BANNED = ["私信我", "私信小编", "加微信", "加我微信", "评论区留言领取", "扫码", "点击链接", "戳链接", "加群", "进群",
              "联系客服领取", "咨询热线"]

PLACEHOLDER = re.compile(r"【待[^】]*】|\[TODO[^\]]*\]|\bTODO\b|XXX|xxx|××××|\{\{[^}]*\}\}|<[^<>\n]{0,20}待补[^<>\n]{0,20}>")

DANGLING_REF = re.compile(r"^(它们?|他们|该公司|该品牌|该产品|该平台|该机构|这款产品|这家公司|这个方法|这种方法|上述|如前所述|如上所述|前文提到|前面提到|后者|前者)")
KEYWORDS = []  # 由 --keyword 传入，用于查关键词堆砌

RE_PHONE = re.compile(r"(?<!\d)(1[3-9]\d{9}|0\d{2,3}[- ]?\d{3,4}[- ]?\d{4}|[48]00[- ]?\d{3}[- ]?\d{4})(?!\d)")
RE_URL = re.compile(r"(https?://|www\.)[^\s)）】]+|(?<![A-Za-z0-9@])[A-Za-z0-9-]+\.(com|cn|net|org|io|ai|cc|co|top|vip|xyz|shop)(?![A-Za-z])", re.I)
RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
RE_IM = re.compile(r"(微信号|微信[:：]|VX|vx|V信|薇信|威信[:：]|QQ[:：号]?\s*\d{5,}|二维码|公众号[:：])")
RE_NUMBER_CLAIM = re.compile(r"\d+(\.\d+)?\s*(%|％|倍|万|亿|家|个客户|位用户|名用户|人次|单|元|美元|天|小时|分钟)")
RE_CJK = re.compile(r"[一-鿿]")
RE_DATE = re.compile(r"20\d{2}\s*年(\s*\d{1,2}\s*月)?|20\d{2}[-/.]\d{1,2}")


# ---------------------------------------------------------------- 解析
def split_article(text: str):
    """返回 (title, body)。取第一个 '# ' 标题及其后内容，遇到下一个 '# ' 停止。"""
    lines = text.splitlines()
    title, body, started = "", [], False
    in_code = False
    for ln in lines:
        if ln.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^#\s+(.*\S)\s*$", ln)
        if m:
            if started:
                break
            title, started = m.group(1).strip(), True
            continue
        if started:
            body.append(ln)
    if not started:  # 没有一级标题：第一行非空行当标题
        nonempty = [l for l in lines if l.strip()]
        if nonempty:
            title = nonempty[0].lstrip("# ").strip()
            body = lines[lines.index(nonempty[0]) + 1:]
    return title, "\n".join(body)


def text_len(s: str) -> int:
    """按中文稿件习惯计字：去掉空白和 Markdown 标记后的字符数。"""
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", "", s, flags=re.M)  # 表格分隔行
    s = re.sub(r"[#*_>`|~-]", "", s)
    return len(re.sub(r"\s+", "", s))


def sentences(body: str):
    plain = re.sub(r"^\s*#+\s*", "", body, flags=re.M)
    for seg in re.split(r"(?<=[。！？!?；;])|\n+", plain):
        seg = seg.strip()
        if seg:
            yield seg


def find_all(words, text):
    hits = []
    for w in words:
        for m in re.finditer(re.escape(w), text):
            hits.append((w, m.start()))
    return hits


def ctx(text, pos, span=14):
    a, b = max(0, pos - span), min(len(text), pos + span)
    return text[a:b].replace("\n", " ")


# ---------------------------------------------------------------- 检查
def lint(text, tier, level, brands, industry, spec, genre=None):
    cfg = dict(TIERS[tier])
    extra_banned = []
    if spec:
        extra_banned = spec.get("banned_words", []) or []
        for k, v in spec.items():
            if k in cfg and not k.startswith("_"):
                cfg[k] = v
        if spec.get("name"):
            cfg["name"] = spec["name"]

    title, body = split_article(text)
    full = title + "\n" + body
    issues = []

    def add(sev, code, msg, detail=None):
        issues.append(dict(severity=sev, code=code, message=msg, detail=detail or []))

    # --- 力度与档位、行业匹配
    if industry in REGULATED and level >= 3:
        add("error", "level_industry", f"受监管行业（{industry}）不提供 L3 销售级，最高 L2，优先 L1")
    elif industry in REGULATED and level == 2:
        add("warning", "level_industry", f"受监管行业（{industry}）优先用 L1 新闻级；当前为 L2，请逐句核对 compliance.md")
    if level not in cfg["levels"]:
        ok = "/".join(f"L{x}" for x in cfg["levels"])
        add("error" if tier in ("S", "A") else "warning", "level_tier",
            f"{cfg['name']} 适用力度为 {ok}，当前 L{level} 不匹配：力度偏高会被拒稿，偏低则浪费这个渠道")

    # --- 标题
    tlen = text_len(title)
    if not title:
        add("error", "title_missing", "没有找到标题（应以 '# 标题' 开头）")
    else:
        if cfg["title_min"] and tlen < cfg["title_min"]:
            add("warning", "title_short", f"标题 {tlen} 字，少于 {cfg['name']} 的下限 {cfg['title_min']}")
        if tlen > cfg["title_max"]:
            add("error", "title_long", f"标题 {tlen} 字，超过 {cfg['name']} 的上限 {cfg['title_max']}，会被截断或拒稿")
        if re.search(r"[!！]", title):
            add("error", "title_exclaim", "标题含感叹号")
        cb = [w for w in CLICKBAIT if w in title]
        if cb:
            add("error", "title_clickbait", "标题含标题党用词", cb)
        brand_led = genre in BRAND_LED_GENRES
        if brands and any(b in title for b in brands):
            if level == 1 and not brand_led:
                add("error", "title_brand", "L1 新闻级稿件标题不带品牌名（新闻通稿、品牌解读除外，用 --genre 声明）")
            elif not cfg["brand_in_title"] and level < 3 and not brand_led:
                add("warning", "title_brand", f"{cfg['name']} 的标题一般不带品牌名")
        elif brands and level == 3 and tier == "E":
            add("warning", "title_no_brand", "L3 销售级稿件标题应带品牌名和品类词，方便被搜到")

    # --- 正文长度
    blen = text_len(body)
    if blen < cfg["body_min"]:
        add("warning", "body_short", f"正文约 {blen} 字，少于下限 {cfg['body_min']}")
    if blen > cfg["body_max"]:
        add("warning", "body_long", f"正文约 {blen} 字，超过上限 {cfg['body_max']}，编辑可能删改或拒稿")

    # --- 图片
    imgs = len(re.findall(r"!\[[^\]]*\]\([^)]*\)", body))
    imgs += len(re.findall(r"<img\b", body, flags=re.I))
    img_ph = re.findall(r"[（(【\[]\s*(?:此处|这里)?(?:配图|插图|图片)[^）)】\]\n]{0,30}[）)】\]]", body)
    if imgs or img_ph:
        add("warning", "has_images", f"稿件含图片 {imgs} 张、配图占位 {len(img_ph)} 处。稿件不放图片，对比信息改用表格", img_ph[:3])
    if imgs > cfg["images_max"]:
        add("warning", "images", f"图片 {imgs} 张，超过上限 {cfg['images_max']}")

    # --- 联系方式
    contacts = []
    for name, rx in (("电话", RE_PHONE), ("邮箱", RE_EMAIL), ("微信/QQ/二维码", RE_IM)):
        for m in rx.finditer(full):
            contacts.append(f"{name}: {ctx(full, m.start())}")
    urls = [f"网址: {m.group(0)}" for m in RE_URL.finditer(full) if not RE_EMAIL.search(ctx(full, m.start(), 30))]
    if contacts and not cfg["allow_contact"]:
        add("error", "contact", f"{cfg['name']} 不允许带联系方式", contacts[:8])
    if urls and not (cfg["allow_url"] or cfg["allow_contact"]):
        add("error", "url", f"{cfg['name']} 不允许带网址", urls[:8])
    if level == 3 and cfg["allow_contact"] and not contacts and not urls:
        add("warning", "no_contact", "L3 销售级稿件没有联系方式或网址。这个渠道允许带，不带就白发了")
    cta = [] if cfg["allow_contact"] else [f"{w}: {ctx(full, p)}" for w, p in find_all(CTA_BANNED, full)]
    if cta:
        add("error", "cta", "含导流话术，平台会限流或拒稿", cta[:8])

    # --- 绝对化用语
    hard, soft = [], []
    for w, p in find_all(ABSOLUTE, full):
        c = ctx(full, p, 16)
        (soft if ABSOLUTE_SOFT_CONTEXT.search(c) else hard).append(f"{w}: …{c}…")
    if hard:
        add("error", "absolute", "绝对化用语（广告法第九条）。确属例外的，在交付说明里逐条写明依据", hard[:12])
    if soft:
        add("warning", "absolute_ctx", "绝对化用语，上下文像是例外情形，请人工确认有出处且写明范围", soft[:12])

    # --- 风险承诺 / 行业红线
    words = list(RISK_PROMISE["general"]) + RISK_PROMISE.get(industry, [])
    if industry not in {"medical", "drug"}:
        words += MEDICAL_TERMS_NON_MEDICAL if industry in {"food", "health_food", "general"} else []
    rp = sorted({f"{w}: …{ctx(full, p)}…" for w, p in find_all(sorted(set(words)), full)})
    if rp:
        add("error", "risk_promise", "疗效/收益/通过率等承诺或医疗用语（见 compliance.md 第 6 节）；确为否定或科普语境的请人工确认", rp[:12])

    # --- 贬低竞品
    dp = [f"{w}: …{ctx(full, p)}…" for w, p in find_all(DISPARAGE, full)]
    if dp:
        add("error", "disparage", "贬低其他经营者的用语（广告法第十三条）", dp[:8])

    # --- 冒充新闻报道
    fr = [f"{w}: …{ctx(full, p)}…" for w, p in find_all(FAKE_REPORTING, full)]
    if fr:
        add("error", "fake_reporting", "冒充记者采访/独立调查的表述", fr[:8])

    # --- 占位符
    ph = [m.group(0) for m in PLACEHOLDER.finditer(full)]
    if ph:
        add("error", "placeholder", "残留占位符，发稿前必须补齐或删除", ph[:10])

    # --- 自定义禁用词
    bw = [f"{w}: …{ctx(full, p)}…" for w, p in find_all(extra_banned, full)]
    if bw:
        add("error", "banned", "命中该媒体的禁用词", bw[:10])

    # --- 品牌露出
    if brands:
        # 长名优先，避免简称被重复计数
        tmp, count = body, 0
        for b in sorted(set(brands), key=len, reverse=True):
            n = tmp.count(b)
            count += n
            tmp = tmp.replace(b, "\0")
        brand_led = genre in BRAND_LED_GENRES
        if level == 1:
            cap = min(cfg["brand_max"], 3)
            if brand_led:
                cap = max(cap, 5)
        elif level == 2:
            cap = cfg["brand_max"]
        else:
            cap = cfg["brand_max"] if tier == "E" else round(cfg["brand_max"] * 1.5)
        if count == 0:
            add("warning", "brand_none", "正文没有出现品牌名")
        elif count > cap:
            add("error" if (level == 1 or count > cap * 1.5) else "warning", "brand_over",
                f"品牌露出 {count} 次，超过 {cfg['name']} 在 L{level} 下的上限 {cap}")
        plain = re.sub(r"\s+", "", body)
        firsts = [plain.find(b) for b in brands if b in plain]
        if firsts and level == 1 and not brand_led:
            pos = min(firsts) / max(len(plain), 1)
            if pos < 0.3:
                add("error", "brand_early", f"L1 新闻级稿件里品牌在全文 {pos:.0%} 处就出场了，应在 30% 之后，作为行业例证之一出现")
        paras = [p for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith("#")]
        if paras and level == 2 and not brand_led and any(b in paras[0] for b in brands):
            add("warning", "brand_first_para", "首段就出现品牌。建议先给信息再带品牌")
        if blen:
            density = count / blen * 1000
            if level == 3 and density > 30:
                add("warning", "brand_stuffing", f"品牌密度 {density:.1f} 次/千字，已是堆砌，平台会判低质")
            elif level < 3 and density > 8:
                add("warning", "brand_density", f"品牌密度 {density:.1f} 次/千字，偏高，读起来像硬广")
    else:
        add("warning", "brand_unknown", "未提供 --brand，跳过品牌露出检查")

    # --- 力度相关用词
    hype = sorted({w for w, _ in find_all(HYPE, full)})
    evalw = sorted({w for w, _ in find_all(EVALUATIVE, full)})
    if level == 1:
        if hype or evalw:
            add("error", "l1_evaluative", "L1 新闻级稿件不出现评价性/造势用词，一个都不行，换成事实", hype + evalw)
        rec = sorted({w for w, _ in find_all(RECOMMEND_WORDS, full)})
        if rec:
            add("error", "l1_recommend", "L1 新闻级稿件不替读者做推荐", rec)
        you = len(re.findall(r"[你您]", body))
        if you and tier != "D":
            add("warning", "l1_second_person", f"出现第二人称 {you} 处。新闻级稿件不直接对读者说话")
        tp = sum(1 for sen in sentences(body) if any(m in sen for m in THIRD_PARTY_MARKERS))
        if tp < 2 and genre not in BRAND_LED_GENRES:
            add("warning", "l1_third_party", f"引用第三方来源（政府、协会、研究机构、公开财报）的句子只有 {tp} 句，新闻级稿件至少 2–3 处")
        if tier in ("S", "A") and re.search(r"常见问题|FAQ", body, flags=re.I):
            add("error", "l1_faq", "央媒/门户主频道的稿件不带 FAQ，那是攻略写法，编辑一眼认得出")
        howto = [w for w in ("怎么选", "哪家好", "哪个好", "推荐", "指南", "盘点", "攻略", "避坑", "排行") if w in title]
        if tier in ("S", "A") and howto:
            add("error", "l1_howto_title", "新闻级标题陈述行业事实，不用攻略/推荐问法", howto)
    elif level == 2:
        if hype:
            add("warning", "l2_hype", "L2 软文级中的定位/造势用词需紧跟第三方出处，否则删除", hype)
    else:
        n_hype = len(find_all(HYPE, full))
        if blen and n_hype / max(blen, 1) * 500 > 2:
            add("warning", "l3_hype_density", f"造势用词 {n_hype} 处，超过每 500 字 2 处，冲击力会变成噪音")
        ex = len(re.findall(r"[!！]", body))
        if ex > 2:
            add("warning", "l3_exclaim", f"感叹号 {ex} 个，超过 2 个")
    if level < 3 and re.search(r"[!！]", body):
        add("warning", "exclaim", "正文含感叹号，L1/L2 不用")

    # --- 引证
    anon = sorted({w for w, _ in find_all(ANON_ATTRIBUTION, full)})
    if anon:
        add("warning", "anon_attribution", "无主语引证：写出具体是谁、哪份报告，否则删除", anon)
    unsourced = []
    body_no_head = re.sub(r"^\s*#+\s.*$", "", body, flags=re.M)
    for s in sentences(body_no_head):
        if s.startswith("|") or re.match(r"^(\d+[.、]|[-*])\s", s) or s.startswith("**"):
            continue  # 表格、列表项、FAQ 问句多为条件或步骤，不是引证
        if re.search(r"\d\s*\S{0,4}(以下|以上|以内|之内|左右的卖家)|不超过|少于|多于|至少|最多", s):
            continue  # 阈值、条件，不是数据引证
        if RE_NUMBER_CLAIM.search(s) and not any(m in s for m in SOURCE_MARKERS):
            unsourced.append(s[:60])
    if unsourced:
        add("warning", "unsourced_number", f"{len(unsourced)} 句含数字但句内没有出处标记（同段上文已给出处的可忽略）", unsourced[:10])

    # --- 语言
    mj = sorted({w for w, _ in find_all(MARKETING_JARGON, full)})
    if mj and level < 3:
        add("warning", "marketing_jargon", "营销腔用词，换成具体做了什么", mj)
    ai = find_all(AI_TONE, body)
    if len(ai) >= 3:
        add("warning", "ai_tone", f"AI 腔表达 {len(ai)} 处", sorted({w for w, _ in ai}))
    long_s = [s[:50] + "…" for s in sentences(body) if text_len(s) > 80 and not s.startswith("|")]
    if len(long_s) >= 3:
        add("warning", "long_sentence", f"{len(long_s)} 个句子超过 80 字，建议拆开", long_s[:5])

    # --- 结构
    h2 = re.findall(r"^##+\s+.+$", body, flags=re.M)
    if tier in ("B", "C", "E") and level > 1 and len(h2) < 3:
        add("warning", "headings", f"小标题只有 {len(h2)} 个，引擎按小标题切段，建议 4–7 个")
    has_faq = bool(re.search(r"常见问题|FAQ|问答|^#+\s*.*[？?]\s*$|^\s*(\*\*)?(Q|问)\s*[:：\d]", body, flags=re.M | re.I))
    if cfg["require_faq"] and not has_faq:
        add("warning", "faq", "没有 FAQ。C 档稿件建议在文末加 3–5 个问答")
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith("#")]
    if paras:
        first = text_len(paras[0])
        if first > 100:
            add("warning", "first_para", f"首段 {first} 字。开头 100 字内应给出结论，超出的部分挪到第二段")
        if any(paras[0].startswith(w) for w in ("随着", "在当今", "近年来", "众所周知", "在这个")):
            add("error", "opening", "开头是套话，改成直接回答目标问题")
    dangling = [p[:30] for p in paras if DANGLING_REF.match(p.lstrip("*> "))]
    if dangling:
        add("warning", "dangling_ref", f"{len(dangling)} 段以指代词开头，单独摘出来看不懂。段首写品牌全称或品类名", dangling[:5])
    if blen:
        stuffed = []
        kw_body = body
        for b in brands:  # 品牌名里含的品类词不算
            kw_body = kw_body.replace(b, "")
        for kw in KEYWORDS:
            n = kw_body.count(kw)
            # 品类词在正常稿件里约 10–20 次/千字，超过 25 才算堆砌
            if n >= 12 and n / blen * 1000 > 25:
                stuffed.append(f"{kw}（{n} 次，{n / blen * 1000:.1f} 次/千字）")
        if stuffed:
            add("warning", "keyword_stuffing", "目标关键词重复过多。进标题和小标题、正文自然出现即可，堆砌不提高被引概率", stuffed)
    if not RE_DATE.search(full):
        add("warning", "no_date", "全文没有任何年月。引擎偏好有时效标注的内容")
    if tier in ("B", "C") and "|" not in body and level == 2:
        add("info", "no_table", "没有表格。对比、选型、榜单类体裁建议加 1 个对比表")

    stats = dict(tier=tier, tier_name=cfg["name"], level=level, title=title, title_len=tlen,
                 body_len=blen, images=imgs, headings=len(h2), has_faq=has_faq)
    return stats, issues


# ---------------------------------------------------------------- 只检测模式
# 问题分三类，决定排序和说法。数值越小越靠前。
REVIEW_RANK = {
    # 1 违法风险：发出去可能被罚、被投诉
    "absolute": (1, 0), "risk_promise": (1, 1), "disparage": (1, 2), "fake_reporting": (1, 3),
    "level_industry": (1, 4),
    # 2 会被拒稿 / 被删
    "level_tier": (2, 0), "contact": (2, 1), "url": (2, 2), "cta": (2, 3), "title_brand": (2, 4),
    "brand_over": (2, 5), "brand_early": (2, 6), "l1_evaluative": (2, 7), "l1_recommend": (2, 8),
    "l1_faq": (2, 9), "l1_howto_title": (2, 10), "title_long": (2, 11), "title_clickbait": (2, 12),
    "title_exclaim": (2, 13), "banned": (2, 14), "placeholder": (2, 15), "title_missing": (2, 16),
    "opening": (2, 17),
    # 3 影响效果：能发，但读者不信或引擎不引
    "anon_attribution": (3, 0), "unsourced_number": (3, 1), "l1_third_party": (3, 2), "no_contact": (3, 3),
    "title_no_brand": (3, 4), "brand_none": (3, 5), "first_para": (3, 6), "l2_hype": (3, 7),
    "brand_first_para": (3, 8), "brand_density": (3, 9), "brand_stuffing": (3, 10), "faq": (3, 11),
    "headings": (3, 12), "no_date": (3, 13), "ai_tone": (3, 14), "marketing_jargon": (3, 15),
    "body_short": (3, 16), "body_long": (3, 17), "absolute_ctx": (3, 18), "l1_second_person": (3, 19),
    "long_sentence": (3, 20), "images": (3, 21), "exclaim": (3, 22), "title_short": (3, 23),
    "l3_hype_density": (3, 24), "l3_exclaim": (3, 25), "title_brand_warn": (3, 26),
    "dangling_ref": (3, 27), "keyword_stuffing": (3, 28),
}
REVIEW_KIND = {1: "违法风险", 2: "会被拒稿", 3: "影响效果"}
REVIEW_SKIP = {"brand_unknown", "no_table", "has_images"}  # 只检测模式不干预用户自己配的图
FIT = {"A": ("L1 新闻级", "央媒、门户主频道（如中国新闻网、凤凰网）"),
       "C": ("L2 软文级", "地方媒体、行业垂直站、头条号、搜狐号"),
       "E": ("L3 销售级", "论坛、B2B 与信息发布平台、自家独立站")}


def _score(issues):
    """越小越合适：先比拒稿级问题数，再比 error 数，再比总数。"""
    block = sum(1 for i in issues if REVIEW_RANK.get(i["code"], (3, 99))[0] == 2 and i["severity"] == "error")
    err = sum(1 for i in issues if i["severity"] == "error")
    return (block, err, len(issues))


def review(text, tier, level, brands, industry, spec, genre, top=5):
    """只检测：返回结论 + 最要紧的 top 个问题。tier 为 None 时先判断稿子最接近哪一档。"""
    detected = None
    if tier is None:
        cands = {t: lint(text, t, {"A": 1, "C": 2, "E": 3}[t], brands, industry, None, genre) for t in ("A", "C", "E")}
        tier = min(cands, key=lambda t: _score(cands[t][1]))
        level = {"A": 1, "C": 2, "E": 3}[tier]
        detected = tier
        stats, issues = cands[tier] if not spec else lint(text, tier, level, brands, industry, spec, genre)
    else:
        stats, issues = lint(text, tier, level, brands, industry, spec, genre)

    ranked = []
    for it in issues:
        if it["code"] in REVIEW_SKIP or it["severity"] == "info":
            continue
        kind, order = REVIEW_RANK.get(it["code"], (3, 99))
        if kind == 3 and it["severity"] == "error":
            kind = 2
        ranked.append((kind, 0 if it["severity"] == "error" else 1, order, it))
    ranked.sort(key=lambda x: x[:3])
    picked = [dict(kind=REVIEW_KIND[k], code=it["code"], problem=it["message"], where=it["detail"][:3])
              for k, _, _, it in ranked[:top]]
    legal = sum(1 for k, *_ in ranked if k == 1)
    block = sum(1 for k, *_ in ranked if k == 2)
    if legal:
        verdict = "不能发"
        why = f"有 {legal} 类违法风险，先改掉再谈别的"
    elif block:
        verdict = "改完能发"
        why = f"有 {block} 类问题会导致拒稿或被删"
    elif ranked:
        verdict = "能发"
        why = "没有硬伤，下面是会影响效果的地方"
    else:
        verdict = "能发"
        why = "脚本没有查出问题，请再过一遍人工五问"
    out = dict(verdict=verdict, why=why, stats=stats, issues=picked, more=max(0, len(ranked) - len(picked)))
    if detected:
        out["detected"] = dict(tier=detected, style=FIT[detected][0], fits=FIT[detected][1])
    else:
        codes = {it["code"] for *_, it in ranked}
        style_codes = {"title_brand", "brand_early", "brand_over", "l1_evaluative", "l1_recommend", "l1_faq",
                       "l1_howto_title", "level_tier"}
        if tier in ("S", "A") and len(codes & style_codes) >= 3:
            alt = {t: lint(text, t, {"C": 2, "E": 3}[t], brands, industry, None, genre) for t in ("C", "E")}
            best = min(alt, key=lambda t: _score(alt[t][1]))
            out["root_cause"] = (f"下面多数问题是同一个原因：稿子是{FIT[best][0]}的写法，而 {stats['tier_name']} 只收新闻级。"
                                 f"要么按新闻级重写，要么改投 {FIT[best][1]}。")
        elif tier == "E" and level == 3 and {"no_contact", "title_no_brand"} <= codes:
            out["root_cause"] = "这篇稿子写得太克制。这个渠道可以直接卖，标题不带品牌、正文不留联系方式，等于白发。"
    return out


def render_review(r):
    st = r["stats"]
    out = []
    if "detected" in r:
        d = r["detected"]
        out.append(f"写法判断：这篇稿子最接近 {d['style']}，适合投 {d['fits']}。下面按这一档检测。")
    else:
        out.append(f"检测标准：档位 {st['tier']}（{st['tier_name']}），力度 L{st['level']}。")
    out.append(f"基本情况：标题 {st['title_len']} 字，正文约 {st['body_len']} 字。")
    out.append("")
    out.append(f"结论：{r['verdict']}。{r['why']}。")
    if r.get("root_cause"):
        out.append(f"根本原因：{r['root_cause']}")
    out.append("")
    for n, it in enumerate(r["issues"], 1):
        out.append(f"{n}. 【{it['kind']}】{it['problem']}")
        for w in it["where"]:
            out.append(f"     原文：{w}")
    if r["more"]:
        out.append("")
        out.append(f"另有 {r['more']} 个较小的问题未列出，去掉 --review 可看全部。")
    return "\n".join(out)


# ---------------------------------------------------------------- 输出
def render(stats, issues):
    out = [f"档位 {stats['tier']}（{stats['tier_name']}） | 力度 L{stats['level']} | "
           f"标题 {stats['title_len']} 字 | 正文约 {stats['body_len']} 字 | "
           f"小标题 {stats['headings']} | 图 {stats['images']} | FAQ {'有' if stats['has_faq'] else '无'}", ""]
    order = {"error": 0, "warning": 1, "info": 2}
    label = {"error": "ERROR", "warning": "WARN ", "info": "INFO "}
    for it in sorted(issues, key=lambda x: order[x["severity"]]):
        out.append(f"[{label[it['severity']]}] {it['code']}: {it['message']}")
        for d in it["detail"]:
            out.append(f"         - {d}")
    ne = sum(1 for i in issues if i["severity"] == "error")
    nw = sum(1 for i in issues if i["severity"] == "warning")
    out += ["", f"结果: {ne} 个 error，{nw} 个 warning。" + ("error 清零后才能交付。" if ne else "可以进入人工五问。")]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="软文质检")
    ap.add_argument("file", help="稿件 Markdown 文件")
    ap.add_argument("--tier", choices=list(TIERS), default=None, help="媒体档位 S/A/B/C/D/E，默认 C")
    ap.add_argument("--media", default=None, help="媒体名称，如 中国新闻网、凤凰网、头条号、独立站；按 assets/media-directory.json 自动定档")
    ap.add_argument("--level", type=int, choices=[1, 2, 3], default=None,
                    help="力度 1 新闻级 / 2 软文级 / 3 销售级；不传则取该媒体档位的默认值")
    ap.add_argument("--genre", default=None,
                    choices=["tonggao", "pinpai", "bangdan", "xuanxing", "duibi", "guancha", "anli", "shuju", "wenda"],
                    help="体裁。tonggao(新闻通稿)、pinpai(品牌解读) 以品牌为主角，L1 下不检查品牌后置")
    ap.add_argument("--brand", action="append", default=[], help="品牌名，可重复传入全称和简称")
    ap.add_argument("--keyword", action="append", default=[], help="目标问题里的核心词，可重复传入；用于查关键词堆砌")
    ap.add_argument("--industry", default="general",
                    choices=["general"] + sorted(REGULATED), help="行业，受监管行业会加严")
    ap.add_argument("--spec", help="具体媒体的收稿规范 JSON，覆盖档位默认值")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--review", action="store_true",
                    help="只检测模式：给结论和最要紧的几个问题。不传 --tier/--media 时自动判断稿子最接近哪一档")
    ap.add_argument("--top", type=int, default=5, help="只检测模式下最多列出几个问题，默认 5")
    a = ap.parse_args(argv)

    KEYWORDS[:] = [k for k in a.keyword if k.strip()]
    text = Path(a.file).read_text(encoding="utf-8")
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8")) if a.spec else None
    if a.media and not a.tier:
        d = json.loads((Path(__file__).resolve().parent.parent / "assets" / "media-directory.json").read_text(encoding="utf-8"))
        name = a.media.strip()
        hit = [t for t, v in d["tiers"].items() if name in v["media"]]
        if not hit:  # 宽松匹配：名录项包含在输入里，取最长的一项（"凤凰网地方站" 优先于 "凤凰网"）
            cands = [(len(m), t) for t, v in d["tiers"].items() for m in v["media"] if m in name]
            hit = [max(cands)[1]] if cands else []
        if not hit:
            print(f"名录里没有 {name!r}。请用 --tier 指定档位：大媒体 S/A，地方与垂直站 B，自媒体平台 C，知乎 D，论坛和自家站 E。")
            return 2
        a.tier = hit[0]
    if a.review:
        lv = a.level or ({"S": 1, "A": 1, "B": 2, "C": 2, "D": 2, "E": 3}[a.tier] if a.tier else None)
        r = review(text, a.tier, lv, a.brand, a.industry, spec, a.genre, a.top)
        print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else render_review(r))
        return 1 if r["verdict"] == "不能发" else 0
    a.tier = a.tier or "C"
    level = a.level or {"S": 1, "A": 1, "B": 2, "C": 2, "D": 2, "E": 3}[a.tier]
    stats, issues = lint(text, a.tier, level, a.brand, a.industry, spec, a.genre)
    if a.json:
        print(json.dumps(dict(stats=stats, issues=issues), ensure_ascii=False, indent=2))
    else:
        print(render(stats, issues))
    return 1 if any(i["severity"] == "error" for i in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
