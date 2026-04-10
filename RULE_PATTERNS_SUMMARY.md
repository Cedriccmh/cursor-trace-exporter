# Decision 规则模式总结（精简版）

> 基于实际测试，准确率 88.9%（纯规则），对真实数据提取率 66.7%

---

## 🎯 核心提取逻辑

```python
# 伪代码
def extract_decision(thinking):
    # Step 1: 提取候选文本
    if '\n\n' in thinking:
        candidate = 最后一段
    else:
        candidate = 最后一句
    
    # Step 2: 排除检查
    if 匹配排除模式(candidate):
        return None
    
    # Step 3: 计算置信度
    confidence = 0
    for pattern in ALL_PATTERNS:
        if matches(candidate, pattern):
            confidence += pattern.weight
    
    # Step 4: 阈值过滤
    if confidence < 0.3:
        return None
    
    return {decision: candidate, confidence: confidence}
```

---

## 📊 7大识别模式（按权重排序）

### **1. 意图动词** (权重: 0.3) ⭐⭐⭐⭐⭐

**中文**: `我需要 | 我应该 | 让我 | 现在让我 | 首先 | 接下来 | 然后`

**英文**: `I need to | I should | Let me | Let's | Now | First | Next | Then`

**示例**:
- ✅ "**我需要**读取文件"
- ✅ "**Let me** search"
- ✅ "**首先**，我需要..."

---

### **2. 行动动词** (权重: 0.25) ⭐⭐⭐⭐⭐

**中文**: `读取 | 查看 | 检查 | 搜索 | 查找 | 修改 | 更新 | 分析 | 理解 | 创建 | 总结 | 继续查找`

**英文**: `read | check | view | examine | search | find | grep | modify | update | change | edit | analyze | understand | create | make | build | summarize`

**示例**:
- ✅ "我需要**搜索**相关代码"
- ✅ "Let me **read** the file"

---

### **3. 具体对象** (权重: 0.2) ⭐⭐⭐⭐

**对象类型**:
- 文件名: `*.py`, `*.lua`, `*.cpp`, `*.json`
- 反引号: `` `FunctionName` ``
- 类名: `XXXManager`, `XXXController`
- 函数调用: `GetData()`
- 配置术语: `配置表`, `映射表`, `config`, `table`

**示例**:
- ✅ "查看 **RaidMatcherNew.lua**"
- ✅ "搜索 **`GetMapIconClickPanel`**"
- ✅ "检查 **RaidManager** 实现"

---

### **4. 段落分隔** (权重: 0.1) ⭐⭐⭐

**特征**: 存在 `\n\n`

**意义**: 思考结构化，最后一段通常是行动

---

### **5. 简洁性** (权重: 0.1) ⭐⭐⭐

**标准**: 10 < 长度 < 200 字符

**理由**: Decision 通常简洁明确

---

### **6. 末尾位置** (权重: 0.05) ⭐⭐

**标准**: 在原文 60% 以后位置

**算法**: `position_ratio = (total_len - decision_len) / total_len > 0.6`

---

### **7. 意图+行动组合** (权重: 0.1 bonus) ⭐⭐⭐⭐⭐

**条件**: 同时包含意图词 AND 行动词

**这是最强信号！**

---

## ❌ 排除规则

### **负面模式（匹配即排除）**

```python
EXCLUSIONS = [
    r'^(好的|OK|嗯|啊)[，。\s]',      # 纯确认
    r'^继续思考[\s。$]',              # 纯反思
    r'^继续分析[\s。$]',              # 纯反思
    r'^继续$',                        # 单独的"继续"
]
```

**示例**:
- ❌ "好的，继续思考。" → 排除
- ❌ "继续分析。" → 排除
- ✅ "继续查找配置表。" → 保留（有具体对象）

---

## 📈 置信度等级

| 分数 | 等级 | 典型特征 | LLM验证建议 |
|------|------|---------|------------|
| **0.9-1.0** | ⭐⭐⭐⭐⭐ 极高 | 意图+行动+对象+段落全有 | 无需验证 |
| **0.7-0.9** | ⭐⭐⭐⭐ 高 | 核心特征齐全 | 可选验证 |
| **0.5-0.7** | ⭐⭐⭐ 中 | 部分特征 | 建议验证 |
| **0.3-0.5** | ⭐⭐ 低 | 弱信号 | 必须验证 |
| **< 0.3** | ❌ | 直接丢弃 | - |

---

## 🧮 计算公式

```
置信度 = 
    意图动词 (0.3) +
    行动动词 (0.25) +
    具体对象 (0.2) +
    段落分隔 (0.1) +
    简洁性 (0.1) +
    末尾位置 (0.05) +
    意图+行动组合 (0.1)

最大值 = 1.0
阈值 = 0.3
```

---

## 🔍 实际案例

### **案例 A: 满分 Decision (1.0)**

```
输入: "用户想要查看文件。\n\n首先，我需要读取 RaidMatcherNew.lua 文件来查看相关逻辑。"

提取: "首先，我需要读取 RaidMatcherNew.lua 文件来查看相关逻辑。"

得分:
✓ 意图词"我需要" (0.3)
✓ 行动词"读取"+"查看" (0.25)  
✓ 具体对象"RaidMatcherNew.lua" (0.2)
✓ 段落分隔 (0.1)
✓ 简洁 (0.1)
✓ 末尾位置 (0.05)
✓ 意图+行动组合 (0.1)
= 1.05 → 1.0
```

### **案例 B: 中等 Decision (0.75)**

```
输入: "文件太大了，我需要先搜索 OnRaidIconClicked 相关的内容。"

提取: "文件太大了，我需要先搜索 OnRaidIconClicked 相关的内容"

得分:
✓ 意图词"我需要" (0.3)
✓ 行动词"搜索" (0.25)
✗ 无明显具体对象（函数名在引号中） (0)
✗ 无段落分隔 (0)
✓ 简洁 (0.1)
✗ 位置不够靠后 (0)
✓ 意图+行动组合 (0.1)
= 0.75
```

→ **建议 LLM 验证**

### **案例 C: 正确排除**

```
输入: "好的，继续思考。"

提取: None

原因: 匹配排除模式 r'^好的[，。]'
```

---

## 🤖 LLM 验证流程

### **何时使用 LLM**

```python
if confidence >= 0.9:
    skip_llm()  # 规则已足够准确
elif confidence >= 0.7:
    optional_llm()  # 可选验证（节省成本）
elif confidence >= 0.3:
    required_llm()  # 必须验证
else:
    discard()  # 直接丢弃
```

### **LLM 验证输入**

```json
{
  "original_thinking": "完整的 thinking 文本",
  "extracted_decision": "规则提取的文本",
  "rule_confidence": 0.75,
  "matched_patterns": ["intent_verb", "action_verb"]
}
```

### **LLM 验证输出**

```json
{
  "is_valid": true,
  "llm_confidence": 0.85,
  "explanation": "提取正确，包含明确行动",
  "suggested_revision": null
}
```

### **最终置信度**

```python
if llm_validated:
    final = rule_confidence * 0.4 + llm_confidence * 0.6
else:
    final = rule_confidence * 0.5  # 惩罚
```

---

## 📊 测试结果统计

### **模式测试（9个用例）**
- ✅ 通过: 8/9 (88.9%)
- ❌ 失败: 1/9 (纯描述误判)

### **真实数据测试**
- 文件: `cursor_trace_10d51e20-b7e3-4b5b-94de-9a75503a7b63_20251029_201519.json`
- Thinking blocks: 27
- 提取 Decisions: 18
- 提取率: 66.7%

### **模式分布（真实数据）**

| 模式 | 出现次数 | 占比 |
|------|---------|------|
| appropriate_length | 18 | 100% |
| intent_verb | 16 | 89% |
| action_verb | 16 | 89% |
| intent_action_combo | 14 | 78% |
| paragraph_break | 7 | 39% |
| end_position | 7 | 39% |
| concrete_object | 6 | 33% |

### **置信度分布（真实数据）**

| 范围 | 数量 | 占比 |
|------|------|------|
| 0.9-1.0 | 8 | 44% |
| 0.7-0.9 | 6 | 33% |
| 0.5-0.7 | 1 | 6% |
| 0.3-0.5 | 3 | 17% |

**结论**: 77% 的提取结果置信度 >= 0.7，可以跳过 LLM 验证！

---

## 💡 最佳实践

### **推荐配置（生产环境）**

```python
from decision_extractor import HybridDecisionExtractor

# 初始化（带 LLM）
extractor = HybridDecisionExtractor(
    llm_client=anthropic_client,
    provider='anthropic'
)

# 处理文件
result = extractor.process_trace_file(
    'trace.json',
    use_llm=True,  # 启用验证
    output_file='decisions.json'
)

# 策略：只验证置信度 < 0.7 的提取
# 预期 LLM 调用: ~23% (节省 77% 成本)
```

### **成本估算**

假设处理 100 个 trace 文件，每个文件 20 个 thinking blocks:

| 模式 | LLM调用 | Token估算 | 成本(USD) |
|------|---------|----------|-----------|
| 纯规则 | 0 | 0 | $0 |
| 选择性验证 | ~460 | ~92K | $0.46 |
| 全部验证 | 2000 | ~400K | $2.00 |

**推荐**: 选择性验证（仅 0.3-0.7 置信度）

---

## 🔧 调优技巧

### **提高准确率**

1. **增加领域词汇**:
```python
# 针对游戏开发
CONCRETE_OBJECT_PATTERNS += [
    r'\w+Config',
    r'\w+Data', 
    r'\w+Info',
]
```

2. **改进排除规则**:
```python
# 发现误判案例后添加
EXCLUSION_PATTERNS += [
    r'^这个函数',  # 纯描述开头
    r'^它会',      # 纯描述开头
]
```

### **降低成本**

1. **提高置信度阈值**: `0.3 → 0.5`（更严格）
2. **只验证关键文件**: 按文件名或 composer 名称筛选
3. **使用更便宜的模型**: Haiku 替代 Sonnet

---

## 🎯 快速参考

### **必须匹配的核心模式**
```
(意图词 OR 行动词) AND (长度适中)
```

### **高置信度组合**
```
意图词 + 行动词 + 具体对象 = 0.85+
意图词 + 行动词 + 段落分隔 = 0.75+
```

### **必须排除的模式**
```
"好的" 开头
"继续思考" 或 "继续分析" 单独出现
```

---

## 📝 实际代码示例

### **最简单用法**
```python
from decision_extractor import HybridDecisionExtractor

extractor = HybridDecisionExtractor()

thinking = "分析完成。\n\n让我读取 config.py 文件。"
result = extractor.extract(thinking, use_llm_validation=False)

if result:
    print(f"Decision: {result.decision_text}")
    print(f"Confidence: {result.confidence}")
```

### **带 LLM 验证**
```python
from anthropic import Anthropic

client = Anthropic(api_key="sk-xxx")
extractor = HybridDecisionExtractor(llm_client=client)

result = extractor.extract(thinking, use_llm_validation=True)

print(f"LLM Validated: {result.llm_validated}")
print(f"Final Confidence: {result.final_confidence}")
```

### **批量处理**
```python
result = extractor.process_trace_file(
    'cursor_trace_xxx.json',
    use_llm=True,
    output_file='decisions.json'
)

print(f"Extracted {result['stats']['decisions_extracted']} decisions")
print(f"LLM calls: {result['stats']['llm_validated']}")
```

---

## 📌 关键要点

1. **提取策略**: 有 `\n\n` 取最后段，否则取最后句
2. **核心判断**: 意图词 + 行动词（权重 0.55）
3. **增强判断**: + 具体对象（权重 0.2）
4. **阈值**: >= 0.3 保留，< 0.3 丢弃
5. **LLM验证**: 仅对 0.3-0.7 区间验证（节省成本）

---

**最后更新**: 2025-11-03  
**测试准确率**: 88.9%  
**真实数据提取率**: 66.7%


