<div align="center">

<a href="https://geoxuexi.net"><img src="assets/logo.svg" width="88" height="88" alt="GEO学习网"></a>

<h1>ruanwen</h1>

<p><b>过得了审稿，AI 愿意引用，不踩广告法</b></p>

<p>中文品牌稿写作与质检 Skill，适用于 Claude Code、Claude、Codex 等支持 <code>SKILL.md</code> 的智能体。<a href="https://geoxuexi.net">GEO学习网</a>出品</p>

<p>
  <a href="https://github.com/geoxuexi/ruanwen/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/geoxuexi/ruanwen?style=flat&logo=github&color=yellow"></a>
  <a href="https://github.com/geoxuexi/ruanwen/commits/main"><img alt="最近更新" src="https://img.shields.io/github/last-commit/geoxuexi/ruanwen?label=%E6%9C%80%E8%BF%91%E6%9B%B4%E6%96%B0&color=brightgreen"></a>
  <img alt="版本 0.5.0" src="https://img.shields.io/badge/version-0.5.0-orange">
  <a href="LICENSE"><img alt="MIT 协议" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Agent Skills" src="https://img.shields.io/badge/Agent_Skills-SKILL.md-8A2BE2">
  <img alt="Python 3" src="https://img.shields.io/badge/python-3-3776AB?logo=python&logoColor=white">
  <img alt="欢迎提 PR" src="https://img.shields.io/badge/PRs-welcome-ff69b4">
  <a href="https://geoxuexi.net"><img alt="官网 geoxuexi.net" src="https://img.shields.io/badge/%E5%AE%98%E7%BD%91-geoxuexi.net-0f6b5c"></a>
</p>

<p>
  <a href="#安装">安装</a> ·
  <a href="#使用">使用</a> ·
  <a href="#单独使用质检脚本">质检脚本</a> ·
  <a href="https://geoxuexi.net/start/day-4/">配套课程</a> ·
  <a href="https://github.com/geoxuexi/geo-tools">更多工具</a>
</p>

</div>

---

把品牌资料写成**能过媒体审稿、能被中文 AI 引擎引用、不踩广告法**的软文，并附带发稿所需的全部配件。

适用于 Claude Code、Claude、Codex 以及其他支持 `SKILL.md` 规范的智能体。

## 它解决什么

市面上的中文写作 skill 写的是公众号、小红书这类自有账号内容；GEO skill 做的是诊断和监测。发到**第三方媒体**的软文——门户、垂直站、头条号、搜狐号、知乎——有自己的一套规矩，这个 skill 专做这一件事：

- **8 种体裁骨架**：榜单盘点、选型指南、对比评测、品牌解读、行业观察、新闻通稿、案例故事、数据报告解读，另有知乎问答体
- **6 档媒体收稿规范**：央媒、门户主频道/头部垂媒、地方站/垂直站、自媒体平台、知乎、可带联系方式的小站与 B2B 平台，各自的标题字数、正文字数、图片、联系方式、品牌露出上限
- **6 档媒体 × 3 档力度**：媒体越大稿子越不能像软文。L1 新闻级（投央媒、门户，品牌只是行业报道里的一个例证）、L2 软文级（投垂直站、自媒体）、L3 销售级（投可带联系方式的渠道，直接卖）
- **GEO 可引用性写法**：面向豆包、DeepSeek、元宝、Kimi、千问、文心的摘引逻辑；按子问题搭小节，每篇至少一条别处没有的独有事实，署名、具名引语和更新日期
- **广告法合规**：绝对化用语、引证出处、贬低竞品、广告可识别性、9 个受监管行业的红线
- **质检脚本**：零依赖 Python，发稿前自动检查 20 多项

## 四条硬线

三档力度里都一样：

1. 不编造数据、奖项、客户、专家、用户评价
2. 不冒充独立第三方（虚构记者、虚构评测机构）
3. 不踩广告法红线
4. 质检脚本 error 清零才交付

L3 销售级强在密度、直接和气势，不强在假话。

## 安装

```bash
# skills CLI
npx skills add geoxuexi/ruanwen

# 或手动：Claude Code 用户级
git clone https://github.com/geoxuexi/ruanwen.git
cp -r ruanwen/skills/ruanwen ~/.claude/skills/

# 或项目级
cp -r ruanwen/skills/ruanwen <你的项目>/.claude/skills/
```

## 使用

装好后直接说需求：

> 帮我写一篇发头条号的软文，我们是做美国海外仓的，想让卖家问豆包"海外仓怎么选"时能看到我们。资料如下……

> 这份资料，品牌解读体裁，分三档各写一版。

> 这篇稿子被搜狐拒了，说广告性质太明显，帮我看看怎么改。

产出是一个发稿包：稿件、署名与日期、3 个备用标题、摘要、关键词、目标问题（用于发稿后回测）、质检结果、发稿前确认事项。稿件不放图片，也不给配图建议；对比信息用表格。

## 只检测自己写的稿子

不想用它写，只想让它把关，也可以：

> 这是我自己写的稿子，准备发凤凰网，帮我看看能不能发。

它只给结论（能发 / 改完能发 / 不能发）和最多 5 个最要紧的问题，按"违法风险 → 会被拒稿 → 影响效果"排序，给改的方向，不代写。没说投哪里时，它会先判断稿子的写法最接近哪一档。

命令行等价用法：

```bash
python skills/ruanwen/scripts/lint_ruanwen.py 我的稿子.md --review --brand 品牌名
python skills/ruanwen/scripts/lint_ruanwen.py 我的稿子.md --review --media 凤凰网 --brand 品牌名 --top 3
```

## 单独使用质检脚本

```bash
python skills/ruanwen/scripts/lint_ruanwen.py 稿件.md \
    --tier C \            # 媒体档位 S/A/B/C/D/E
    --level 2 \           # 力度 1 新闻级 / 2 软文级 / 3 销售级，不传取档位默认值
    --brand 品牌全称 --brand 品牌简称 \
    --keyword 目标关键词 \  # 可选，可重复；查关键词堆砌
    --industry general \  # 受监管行业会加严
    --spec 某媒体规范.json  # 可选，覆盖档位默认值
```

也可以直接报媒体名定档：`--media 中国新闻网`、`--media 凤凰网`、`--media 头条号`、`--media 独立站`。

`examples/` 里有同一份事实写成的三档示例稿（L1 新闻级、L2 软文级、L3 销售级）和一篇故意写坏的稿子，可以直接跑。

## 目录

```
skills/ruanwen/
├── SKILL.md                    工作流：brief → 事实卡 → 体裁 → 媒体档位 → 力度 → 写稿 → 质检 → 发稿包
├── references/
│   ├── genres.md               体裁骨架与标题句式
│   ├── media-specs.md          媒体档位规范、拒稿原因对照表
│   ├── intensity.md            新闻级 / 软文级 / 销售级三档写法与示例、替换表
│   ├── geo-citability.md       可引用性写法、各引擎信源偏好
│   ├── compliance.md           广告法红线
│   └── style.md                语言要求、营销腔与 AI 腔清单
├── assets/                     brief 模板、事实卡模板、媒体规范模板
├── scripts/lint_ruanwen.py     质检脚本
└── evals/                      测试用例
```

## 说明与局限

- 媒体收稿规范是发稿行业的通行区间，不是任何一家媒体的官方规则。有具体媒体的要求时，写进规范 JSON 传给脚本。
- 各引擎的信源偏好来自第三方公开监测数据，口径不一且变化快，仅作方向参考。有自己的监测数据时以自己的为准。
- `compliance.md` 是写稿用的操作摘要，不是法律意见。
- 质检脚本只查表面，会误报，也查不出事实真伪。
- 是否标注"广告"由发布媒体或账号按其法定义务处理。

## 相关

- [GEO学习网](https://geoxuexi.net)：7 天免费 GEO 课程。这个 skill 的写法和[第 4 天](https://geoxuexi.net/start/day-4/)、[第 6 天](https://geoxuexi.net/start/day-6/)的课是一套思路。
- [geo-tools](https://github.com/geoxuexi/geo-tools)：AI 爬虫检测、GEO 提示词生成器。
- [geo-course](https://github.com/geoxuexi/geo-course)：课程大纲和模板。

## License

MIT © 2026 GEO学习网 (geoxuexi.net)
