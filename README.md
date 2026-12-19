# Key2Chinese（中文输入解码器）

从受到**未知规则污染**的中文输入流中，尽可能恢复原始文本。本项目不是普通的"拼音转汉字"工具：
它研究的是在污染规则未知的前提下，如何依靠**拼音合法性、字符重复模式、空格规律、词典与上下文**
保留多种竞争性解码假设，而不是过早确定唯一规则。

> 核心原则：不擅自删除原始字符，不把句子"润色"通顺，所有结果都能回溯到原始字符位置。

## 项目背景

输入文本可能存在以下污染特征：

- 拼音被拆成单个字母；
- 大量相邻字母重复；
- 拼音之间插入不规则空格；
- 混入数字、标点和特殊符号；
- 存在大量 `c` / `v` 连续序列，可能属于另一套编码；
- 不同文本区段可能使用不同的污染规则。

## 开发规范

- Python 3.10+；
- 优先离线运行，免费开源依赖；
- 原始文本不上传第三方服务器；
- 不覆盖原始输入；
- 所有解码结果可追溯到原始字符；
- 核心功能配备 pytest 测试。

## 当前版本：V0.5 可视化界面

### V0.5 已实现（Streamlit 界面）

- **左侧粘贴原始乱码**，点击「开始解码」；内置示例可一键填入；
- **右侧解码候选**：复原文本、拼音/词支持/推测片段计数；
- **策略切换**：五种拼音假设下拉切换，默认 `join_collapse_all`；
- **多候选对比**：表格并列各策略的复原文本、片段数、词支持与推测数；
- **逐段对照**：位置、类型、拼音/原文、汉字、汉字候选、两级置信度、标记与说明；
- **标记体系**：⚠️ 无法解码、❓ 推测、✅ 词支持；
- **异常分析面板**：区域分类、c/v/数字/符号统计与区域说明；
- **导出**：一键下载 TXT 报告与完整 JSON；全部本地处理，不上传第三方。

### V0.2 已实现（拼音层）

- **内置汉语拼音音节表**（不带声调，离线、无第三方词典依赖）；
- **结构分段**：字母 / 数字 / 标点 / 空白 / 汉字 / 未知字符，逐段保留原始下标；
- **多种重复字母假设**：不折叠、全部折叠、保留 `c/C/v/V` 折叠；
- **多种空格假设**：保留空格作为边界，或把插入字母之间的空格并入字母流（换行视为硬边界）；
- **多切分方案**：对同一字母流枚举全部合法拼音切分，保留竞争性切分作为 `alternatives`；
- **裸元音容错**：被丢掉声母的 `i → yi`、`u → wu` 作为弱假设识别（低置信度、显式标注），`v` 不纳入别名；音节匹配忽略大小写；
- **位置映射**：每个 Token 记录 `source_start` / `source_end` / `source_indices`；
- **不确定片段保留**：无法识别的字符标记为 `unknown`，纯 `c/v` 序列标记为 `opaque`，均不删除。

### V0.4 已实现（异常分析层）

- **c/v 连续序列**：聚合纯 `c/v` 段，统计长度、`c/v` 构成与原始位置，只标记不删除；
- **数字序列**：跨行内空格聚合数字串，记录数值（过长序列不强行转数值）；
- **特殊符号**：标点与特殊符号原样保留并计入清单；
- **重复字母规律**：对并入空格后的字母流做游程统计（最大长度、平均长度、重复字符占比）；
- **零散字母画像**：统计非 `c/v` 字母的频次分布（剔除 `c/C/v/V`），辅助判断哪些字母属于另一层噪声；
- **分区域编码分类**：按行切分区域，标注 `digit_run / cv_run / pinyin / symbol / hanzi / unknown / mixed`，并给出是否异质（多套规则共存）的汇总；
- **竞争性保留**：区域标签只是假设，不据此删除任何字符，原始位置可回溯。

### V0.3 已实现（汉字层）

- **离线单字候选**：每个音节给出按常用度排序的汉字候选列表；
- **词级上下文匹配**：2–4 音节连续片段匹配离线词典，词内汉字被标记为 `word_supported`；
- **竞争性保留**：词内每个位置保留备选汉字（`hanzi_candidates`），不只给唯一结果；
- **推测标注**：无词典支持的孤立猜测标记 `speculative=True`，与词支持结果明确区分；
- **段落级解码**：在整段输入上连续切分与匹配，换行和结构字符作为边界；
- **置信度**：词支持 0.75（双字词）/ 0.70（更长词），孤立猜测 0.35，无法识别 0.0；
- **结构内容原样保留**：数字、标点、不透明 `c/v` 序列、未知字符不参与汉字生成。

### 候选假设矩阵（拼音层）

| 候选名 | 空格处理 | 重复字母处理 |
| --- | --- | --- |
| `raw_keep_spaces` | 保留空格边界 | 不折叠（最保守） |
| `collapse_all_keep_spaces` | 保留空格边界 | 全部折叠 |
| `collapse_keep_cv_keep_spaces` | 保留空格边界 | 折叠，但保留 `c/C/v/V` |
| `join_collapse_all` | 并入插入空格 | 全部折叠 |
| `join_collapse_keep_cv` | 并入插入空格 | 折叠，保留 `c/C/v/V` |

### 数据来源与版权

运行时只读取仓库内置的 JSON 数据，不联网。数据由维护者工具从以下公开源构建：

- 单字读音：[mozillazg/pinyin-data](https://github.com/mozillazg/pinyin-data)（Unihan 数据）；
- 词条：[CC-CEDICT](https://www.mdbg.net/chinese/export/cedict.html)（CC-BY-SA 3.0），
  经 [edvardsr/cc-cedict](https://github.com/edvardsr/cc-cedict) 镜像获取。

如需重新构建数据，见下文"维护者工具"。

## 安装与运行

### 环境要求

- Windows 11 / macOS / Linux，Python 3.10+。

### 安装（开发模式）

```bash
# 仅核心功能与测试
python -m pip install -e ".[dev]"

# 同时安装 Streamlit 图形界面依赖
python -m pip install -e ".[dev,gui]"
```

> 若不想安装为包，也可以设置 `PYTHONPATH=src` 后直接运行。

### 启动图形界面

```bash
python -m streamlit run src/key2chinese/app.py
```

Windows 也可双击仓库内 `scripts/launch_gui.bat`（安装时可在桌面生成对应快捷方式）。
界面默认监听 `http://localhost:8501`，数据全程本地处理。

### 运行测试

```bash
pytest
```

### 命令行解码

```bash
python -m key2chinese.cli examples/sample.txt
# 或导出 JSON 报告：
python -m key2chinese.cli examples/sample.txt --output report.json
```

JSON 报告结构：

- `original`：原始输入（未修改）；
- `normalization`：V0.1 归一化候选视图；
- `decoding`：V0.2 各假设下的拼音 Token，带位置映射、备选切分与置信度；
- `hanzi`：V0.3 各假设下的汉字候选结果，含 `best_text`、`speculative_count`、词支持标记与逐字候选；
- `anomaly`：V0.4 异常分析报告，含 c/v 序列、数字串、符号清单、重复游程统计、零散字母频次画像与区域分类。

### 作为库调用

```python
from key2chinese import reconstruct

output = reconstruct("d d i y i g e e")
for result in output["results"]:
    print(result["source_hypothesis"], result["best_text"])
    for token in result["tokens"]:
        if token["kind"] == "syllable":
            print(token["text"], "->", token["hanzi"],
                  token["hanzi_candidates"],
                  "speculative=", token["speculative"])
```

## 目录结构

```
src/key2chinese/
├── __init__.py          # 对外接口
├── normalize.py         # V0.1 归一化候选（证据保留）
├── segments.py          # 结构分段与字符分类
├── pinyin_syllables.py  # 离线拼音音节表
├── pinyin_engine.py     # V0.2 拼音恢复引擎
├── lexicon.py           # 离线词典加载
├── candidates.py        # V0.3 汉字候选与上下文排序
├── anomaly.py           # V0.4 异常编码分析
├── view.py              # V0.5 界面视图模型（与 Streamlit 解耦）
├── app.py               # V0.5 Streamlit 界面
├── data/                # 内置离线 JSON 词典（单字 / 词条）
└── cli.py               # 命令行入口
tests/                   # pytest 测试
tools/                   # 维护者工具（取源、构建词典）
scripts/                 # Windows 启动脚本
examples/                # 示例输入
```

## 维护者工具

```bash
# 1. 下载上游源文件到 tools/_source/（需要网络与代理）
python tools/fetch_sources.py

# 2. 重新生成 src/key2chinese/data/*.json
python tools/build_dict.py
```

运行时代码不会下载任何内容；`tools/_source/` 已被 gitignore。

## 路线图

- [x] V0.1 证据保留的归一化候选
- [x] V0.2 拼音恢复引擎（音节识别、多假设、位置映射、不确定保留）
- [x] V0.3 中文候选生成（离线词典、词级上下文排序、推测标注、段落级解码）
- [x] V0.4 异常编码分析：`c/v` 序列、数字序列、特殊符号、重复规律、分区域编码差异
- [x] V0.5 可视化界面（Python + Streamlit，Windows 11 可运行）：原文/候选对照、策略切换、置信度、无法解码标记、导出 TXT/JSON

## 已知限制与遗留问题

1. 词典按"最长词优先"匹配，罕见词可能抢占常见搭配；尚未做语料级词频与上下文语言模型排序。
2. 单字常用度排序来自通用规范字表，不区分词内搭配；同音字仍需上下文消歧。
3. `v` 同时承担 `ü`（如 `lv`）与不透明序列两种可能，统计上暂未区分。
4. 裸元音 `i/u` 别名只是弱假设，也可能是噪声字母；当前一律标为推测，未结合上下文否决。
5. 异常区段目前完成了形态统计与区域分类，但 `c/v` 序列、数字串背后的具体编码规则尚未破译。
6. 未接入段落级语言模型；长句连贯性仍依赖词典匹配。
