# Key2Chinese（中文输入解码器）

从受到**未知规则污染**的中文输入流中，尽可能恢复原始文本。本项目不是普通的"拼音转汉字"工具：
它研究的是在污染规则未知的前提下，如何依靠**拼音合法性、字符重复模式、空格规律和上下文**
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

## 当前版本：V0.2 拼音恢复引擎

### 已实现

- **内置汉语拼音音节表**（不带声调，离线、无第三方词典依赖）；
- **结构分段**：字母 / 数字 / 标点 / 空白 / 汉字 / 未知字符，逐段保留原始下标；
- **多种重复字母假设**：不折叠、全部折叠、保留 `c/C/v/V` 折叠；
- **多种空格假设**：保留空格作为边界，或把插入字母之间的空格并入字母流（换行视为硬边界）；
- **多切分方案**：对同一字母流枚举全部合法拼音切分，保留竞争性切分作为 `alternatives`；
- **位置映射**：每个 Token 记录 `source_start` / `source_end` / `source_indices`；
- **不确定片段保留**：无法识别的字符标记为 `unknown`，纯 `c/v` 序列标记为 `opaque`，均不删除；
- **CLI**：读取本地 UTF-8 文本，输出含归一化视图与解码候选的 JSON。

### 候选假设说明

| 候选名 | 空格处理 | 重复字母处理 |
| --- | --- | --- |
| `raw_keep_spaces` | 保留空格边界 | 不折叠（最保守） |
| `collapse_all_keep_spaces` | 保留空格边界 | 全部折叠 |
| `collapse_keep_cv_keep_spaces` | 保留空格边界 | 折叠，但保留 `c/C/v/V` |
| `join_collapse_all` | 并入插入空格 | 全部折叠 |
| `join_collapse_keep_cv` | 并入插入空格 | 折叠，保留 `c/C/v/V` |

### 置信度（V0.2 启发式）

- `0.9`：该片段存在唯一合法切分；
- `0.65`：存在竞争性切分；
- `0.5`：部分切分，片段内仍有无法识别内容；
- `0.0`：未知 / 不透明序列；
- `null`：数字、标点、空白等结构片段，不参与拼音置信度。

> 置信度只是启发式提示，不代表解码正确；汉字候选生成与上下文排序属于 V0.3。

## 安装与运行

### 环境要求

- Windows 11 / macOS / Linux，Python 3.10+。

### 安装（开发模式）

```bash
python -m pip install -e ".[dev]"
```

> 若不想安装为包，也可以设置 `PYTHONPATH=src` 后直接运行。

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
- `decoding.candidates`：各假设下的 Token 列表，每个 Token 带位置映射、备选切分与置信度；
- `warning`：候选仅为假设，不等于已解码中文。

### 作为库调用

```python
from key2chinese import decode_text

result = decode_text("d d i y i g e e")
for candidate in result.candidates:
    print(candidate.name, candidate.score)
    for token in candidate.tokens:
        print(token.kind, token.text, token.source_indices, token.alternatives)
```

## 目录结构

```
src/key2chinese/
├── __init__.py          # 对外接口
├── normalize.py         # V0.1 归一化候选（证据保留）
├── segments.py          # 结构分段与字符分类
├── pinyin_syllables.py  # 离线拼音音节表
├── pinyin_engine.py     # V0.2 拼音恢复引擎
└── cli.py               # 命令行入口
tests/                   # pytest 测试
examples/                # 示例输入
```

## 路线图

- [x] V0.1 证据保留的归一化候选
- [x] V0.2 拼音恢复引擎（音节识别、多假设、位置映射、不确定保留）
- [ ] V0.3 中文候选生成：离线词库 / 语言模型、上下文排序、段落级解码、推测标注
- [ ] V0.4 异常编码分析：`c/v` 序列、数字序列、特殊符号、重复规律、分区域编码差异
- [ ] V0.5 可视化界面（Python + Streamlit，Windows 11 可运行）：原文/候选对照、策略切换、置信度、无法解码标记、复制与导出 TXT/JSON

## 已知限制与遗留问题

1. 音节表只判断"合法形状"，不含音节频率；排序目前优先长音节，未结合词频。
2. `v` 同时承担 `ü`（如 `lv`）与不透明序列两种可能，引擎暂不区分，留待 V0.4 统计分析。
3. 尚未生成汉字候选，Token 仍停留在拼音层。
4. 异常区段（纯 `c/v`、数字串）只做标记，尚未研究其编码规律。
5. 未做段落级上下文建模。
