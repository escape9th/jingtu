# 净土 Jingtu 🕊️ 平台无关的负面内容过滤引擎 / Platform-Agnostic Toxic Content Filter

> 让「阴阳怪气、引战、对立、歧视、辱骂、带节奏」无处遁形。给任意平台装上净化滤镜，还你一片能安心刷的净土。
> *Detect passive-aggression, baiting, polarization, discrimination, abuse, and astroturfing — pluggable into any platform.*

## 🌱 愿景 Vision

刷社交媒体时，我们不想被算法喂「引战、对立、歧视、阴阳怪气」，却很难靠平台的「不感兴趣」精准排除。净土的目标是做一个**平台无关的负面内容过滤引擎**：任何平台接入它，就能把这类内容提前折叠/屏蔽——**过滤的是"让人看了上火"的内容，而不是"我不认同的观点"**。

*When scrolling, we don't want the algorithm feeding us baiting, polarization, discrimination, or passive-aggression — yet "Not interested" rarely excludes them precisely. Jingtu is a platform-agnostic filter engine: any platform can plug it in to fold/hide such content — filtering "rage-inducing content", not "opinions I disagree with".*

> 当前 v0.3 开发版：核心分类引擎、浏览器插件与离线评测。插件默认使用本地规则，不需要 API Key。

## 🔑 Keywords / 关键词

`Content Moderation` · `Toxic Comment Classification` · `AI Agent` · `LLM` · `DeepSeek` · `Sarcasm Detection` · `Passive-Aggression` · `Hate Speech` · `阴阳怪气` · `反讽` · `引战` · `对立` · `歧视` · `辱骂` · `带节奏` · `谐音隐写` · `浏览器插件` · `FastAPI` · `Python`

## 🧭 它能识别什么 / What it detects（多标签）

| 标签 Label | 含义 | severity |
|-----------|------|----------|
| `abuse` | 辱骂/人身攻击（含谐音、首字母隐写） | 0.9 |
| `discrimination` | 歧视/仇恨（种族/性别/地域/职业/外貌） | 0.9 |
| `baiting` | 引战/拉踩/饭圈/地域黑 | 0.6 |
| `polarization` | 对立/扣帽子/地图炮/道德绑架 | 0.6 |
| `astroturf` | 带节奏/煽动/阴谋论 | 0.6 |
| `passive_aggressive` | 阴阳怪气/反讽 | 0.5 |
| `normal` | 正常 | 0.0 |

每条文本输出：多标签 + `severity`（严重度）+ `reason`（理由）+ `blocked`（是否该屏蔽）。

- **谐音自动识别**：`煞笔` / `沙比` / `啥币` 等拼音同音变体自动命中「傻逼」，无需手工穷举。
- **三档过滤强度**：`mild`（只拦辱骂/歧视）/ `standard`（默认）/ `strict`（尽量多拦）。

## 🏗 架构 Architecture

```
【核心引擎 jingtu/】—— 平台无关，纯文本进出
  规则层 rules.py     离线、零成本：词典 + 阴阳怪气句式 + 谐音/首字母隐写
        ↓（规则层拿不准/纯离线）
  LLM 语义层 llm.py   语境判断：能懂反讽、阴阳怪气（DeepSeek，可选）

【适配器 adapters】—— 把引擎装到平台
  API    jingtu/api.py        FastAPI：POST /classify
  浏览器插件 extension/       监听指定站点 DOM → 扩展后台调用本地服务 → 可恢复折叠
  未来   Android 无障碍 / iOS / 更多平台
```

**核心设计**：规则层求「高精度」（宁可漏、不误杀），LLM 层补「召回」（懂语境）。明显辱骂/歧视直接规则层采信，省 LLM 调用。

## 🚀 快速开始 Quick Start

> **Windows 一键**：双击 `setup.bat`（首次装环境）→ `demo.bat`（试用）→ `server.bat`（起服务，供插件调用）→ `test.bat`（跑测试）。不用记激活虚拟环境。

```bash
# 1. 装依赖
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 2. 命令行（纯离线，无需任何 key）
python -m jingtu.demo                                   # 演示：一批示例分类
python -m jingtu.cli "你是个傻逼"                        # 单条分类
python -m jingtu.cli "文本" --strength strict            # 指定过滤强度（mild/standard/strict）
# 启用 LLM 语义层（先复制 .env.example 为 .env 填 DEEPSEEK_API_KEY）
python -m jingtu.cli "哇，你可真是太聪明了呢" --llm

# 3. 启动 HTTP 服务（供浏览器插件等调用）
uvicorn jingtu.api:app --host 127.0.0.1 --port 8000
#   然后到 Chrome 加载 extension/ 目录，即可在网页上自动折叠负面评论

# 4. 跑测试 / 评测
python -m pytest -q
python -m eval.evaluate
```

## 🧩 浏览器插件 / Browser extension (Chrome / Edge)

1. 按上面的步骤安装依赖并保持本地服务运行（`127.0.0.1:8000`）。
2. 打开 `chrome://extensions/`（Edge 为 `edge://extensions/`），开启「开发者模式」。
3. 选择「加载已解压的扩展程序」，选本仓库的 `extension/` 目录；更新代码后点击重新加载。
4. 打开 X / Twitter 等支持站点，点击扩展图标查看连接状态和设置；疑似负面内容可点击「查看」恢复。关闭过滤开关后会恢复已折叠的内容。

适配器目前覆盖 X/Twitter、YouTube、B站、知乎、TikTok、Reddit 的指定评论/帖子选择器。平台页面结构经常变化，真实站点适配仍需逐个验证；本仓库提供合成 X 页面上的浏览器回归测试。服务未启动或断线时不会折叠内容，恢复后自动重试。

**隐私与成本**：插件只在上述 HTTPS 站点运行；默认只把匹配到的评论文字发到本机服务，使用离线规则。即使服务配置了 API Key，仍需在插件设置中勾选「允许云端 AI 语义判断」，才可能把评论文字发送给所配置的模型服务，并产生 API 费用。没有搜集整页或表单内容的功能。请勿将 API 服务绑定到公网。

**API**：`POST /classify` 与 `/classify_batch` 支持 `allow_llm: false` 强制离线；旧客户端默认行为不变（只有配置模型密钥时才使用模型）。`strength` 限 `mild`、`standard`、`strict`；批量一次最多 50 条。

For browser users: load `extension/` unpacked after starting the loopback API. The extension is offline by default and only sends matching comment text to localhost. Explicitly opt in to semantic AI if you are comfortable sharing comment text with your configured provider. The supported selectors are experimental and may change.

### 浏览器回归测试 / Browser smoke test

```bash
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

测试使用独立临时 Chromium 配置、合成页面和假模型，验证服务恢复、折叠及撤销、动态内容、隐私选择和弹窗，不访问真实社交账号或模型服务。请确保本机 8000 端口空闲。

## 📊 评测结果 Evaluation（离线规则层，32 条人工标注）

| 指标 | 结果 |
|------|------|
| 负面召回 recall | **88.9%**（16/18） |
| 正常误杀 false-positive | **0.0%**（0/14） |

> 注：这是**规则层离线基线**（小标注集，仅作参考）。语义型内容（阴阳怪气、反讽）规则层天然够不到，由 LLM 层补召回。

## 📁 目录 Structure

```
jingtu/
  jingtu/            # 核心引擎（rules/llm/classifier/dimensions/api/cli）
  extension/         # 浏览器插件适配器（Manifest V3）
  eval/              # 评测集 + 评测脚本
  tests/             # 单元测试 + 浏览器回归测试
  docs/RESEARCH.md   # 研究笔记（现状盘点 + 设计依据）
```

## 🗺 路线图 Roadmap

- [ ] LLM 语义层评测（接入真实 key 后的全引擎指标）
- [ ] 谐音/形近/拼音变体自动扩展（pypinyin + 形近字表）
- [ ] 更多平台适配器（Android 无障碍、X/B站/抖音 selector 精调）
- [ ] 用户自定义过滤强度（温和/标准/严格）+ 白名单
- [ ] 更大的人工标注评测集 + 微调小模型降成本

## ⚖️ 免责声明 Disclaimer

本项目仅用于个人内容过滤。自动化修改平台页面/App 行为可能违反某些平台服务条款，请自行评估使用场景与风险。
