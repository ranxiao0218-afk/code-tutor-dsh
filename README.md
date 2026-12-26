# Code Tutor · 读懂模型推理代码

这是一个 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) 插件。它把简短的触发规则放进系统提示，把完整的讲解要求注册成模型可调用的 `code-tutor` 技能。读者可以围绕某一行继续追问。

## `logits[:, -1, :]` 取到的一定是最后一个有效 token 吗？

下面用一个可以运行的例子说明期望的讲解方式。假设模型为每个位置输出两个词表分数，掩码中 1 表示有效位置，0 表示填充。

```python
scores = logits[:, -1, :]
```

**这段代码在做什么**　从形状为 `[2, 4, 2]` 的张量中，取出两个样本最后一列的词表分数，结果形状为 `[2, 2]`。切片本身不会读取掩码。

**用到的语法**　两端的 `:` 保留全部样本和词表项。中间的 `-1` 选中序列轴的末尾，去掉这一维。

**逐行讲解**　1 · `scores = logits[:, -1, :]` · 两行都取下标 3。第一行右侧有填充，真正需要的分数在下标 1。

| 掩码 | 直接取末列 | 取最后一个有效位置 |
| --- | --- | --- |
| `1 1 0 0` | `[6, 7]` | **`[2, 3]`** |
| `0 0 1 1` | `[14, 15]` | `[14, 15]` |

两行都有两个有效位置，所以用 `mask.sum(dim=1) - 1` 会给出两个 1，第二行就会取错。[参考实现](examples/last_token.py)把无效位置标成 −1，再逐行取最大的有效下标。全为填充的行会报错。

## 同一张布尔掩码，为什么输出从 4 变成了 100？

把三个位置的值设为 `[2, 6, 100]`，最后一项是填充。[这个实验](examples/attention_mask.py)把查询和键都设成零，使用单头注意力和单位投影。这样所有可见位置的权重相同，输出就是它们的平均值。

| PyTorch 调用 | 布尔掩码 | 可见值 | 输出 |
| --- | --- | --- | ---: |
| `MultiheadAttention` 的 `key_padding_mask` | `[False, False, True]` | 2 和 6 | 4 |
| `scaled_dot_product_attention` 的 `attn_mask` | `[False, False, True]` | 100 | 100 |
| 上一行改用取反后的掩码 | `[True, True, False]` | 2 和 6 | 4 |

在第一个参数里，`True` 标记要忽略的键。在第二个参数里，`True` 标记允许参与计算的位置。批量执行时还要把 `[B, T]` 扩成 `[B, 1, 1, T]`，让掩码沿注意力头和查询位置广播。这个例子只讨论布尔掩码，浮点加性掩码有不同的语义。

[对照测试](examples/test_attention_mask.py)逐一验证了 3 个键的 7 种非空可见组合，并把填充值从 100 换成 −100，确保它不影响正确结果。

## 在本地验证

在装有 PyTorch 的 Python 环境中运行以下命令。示例使用手工构造的分数，无需下载模型。测试枚举了长度为 4 的全部 15 种非空二值掩码。

```bash
python examples/last_token.py
python examples/attention_mask.py
python -m unittest discover -s examples -v
```

用 Node.js 20+ 运行 `node --test` 可以单独检查[技能注册、触发规则和卸载](test/plugin.test.js)。测试用模拟对象代替宿主，模型是否按预期调用技能还需要在真实会话中观察。

## 安装

1. 克隆到本地任意目录：

   ```bash
   git clone https://github.com/ranxiao0218-afk/code-tutor-dsh.git
   ```

2. 在 DeepSeek Harness 里新开一个会话，把该目录发给它，说「把这个目录安装成插件」。它会让 `plugin_manager` 以 `install_bundle` 完成安装（链接方式，改代码后重装即可生效）。

3. 装完即生效，无需重启：新会话的技能目录里会出现 `code-tutor`。

## 触发条件

- 贴出代码并问「这是啥 / 看不懂 / 讲解一下 / 逐行讲」
- 贴出代码但没提具体问题
- 问代码里某一行、某个函数、某个库调用、某个参数、某个 tensor shape、某个报错

## 回答结构（三段，默认简洁）

1. **这段代码在做什么**：一段话，直白说清输入、处理、输出
2. **用到的语法**：清单，一条一行，说明每个语法是什么、在这里起什么作用
3. **逐行讲解**：一行一条，格式为「行号 · 代码原文 · 一句说明」

默认不画数据流图、不做推演表、不给自测题、不列坑点清单，全篇控制在一屏半以内；用户明确说「再细一点 / 为什么这么写 / 跑一遍我看看」时才会展开。

## 文件

| 文件 | 作用 |
|---|---|
| `index.js` | `apply()` 里注册技能与提示片段 |
| `cordis.patch.yml` | 插入 `code-tutor` 这一行 |
| `locale/en.json`、`locale/zh.json` | 插件管理器中显示的名称与描述 |
| `icon.svg` | 插件图标 |

## 改措辞

- 想改变触发范围或讲解风格：改 `index.js` 里的 `TRIGGER_SECTION` 或 `SKILL_CONTENT`。
- 改完在 DSH 里让它重装一次（`remove_bundle` 后再 `install_bundle`）即可生效。

## 卸载

```
plugin_manager  action: remove_bundle  target: @local/code-tutor
```

## English

A DeepSeek Harness plugin that registers a model-invocable skill named `code-tutor`. When you ask about a piece of code, the agent loads the skill and answers in three short parts: what the code does overall, which Python/PyTorch syntax it uses, then a concise line-by-line walkthrough. No diagrams, no quizzes, no boilerplate — details on demand.
