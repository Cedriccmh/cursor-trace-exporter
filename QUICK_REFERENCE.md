# Decision 提取 - 快速参考卡

## 🚀 一分钟快速上手

```python
from decision_extractor import HybridDecisionExtractor

# 创建提取器
extractor = HybridDecisionExtractor()

# 提取 decision
thinking = "分析完成。\n\n让我读取 config.py 文件。"
result = extractor.extract(thinking, use_llm_validation=False)

# 查看结果
print(result.decision_text)      # "让我读取 config.py 文件。"
print(result.confidence)         # 0.95
```

---

## 📋 7个核心模式速查

| 模式 | 权重 | 正则速查 | 示例 |
|------|------|---------|------|
| **意图词** | 0.3 | `我需要\|让我\|I need to\|Let me` | "**我需要**读取" |
| **行动词** | 0.25 | `读取\|搜索\|分析\|read\|search` | "我需要**搜索**" |
| **具体对象** | 0.2 | `\w+\.py\|`\w+`\|\w+Manager` | "读取 **config.py**" |
| **段落分隔** | 0.1 | `\n\n` 存在 | - |
| **简洁** | 0.1 | `10 < len < 200` | - |
| **末尾** | 0.05 | `position > 60%` | - |
| **组合** | 0.1 | 意图+行动 | "**我需要读取**" |

**阈值**: >= 0.3 保留

---

## ⚡ 提取逻辑（一句话）

```
有 \n\n → 取最后段，否则取最后句 → 计算7个模式得分 → >= 0.3保留
```

---

## ❌ 排除规则（4个）

```python
r'^(好的|OK)[，。]'      # "好的，..."
r'^继续思考'             # "继续思考。"
r'^继续分析'             # "继续分析。"  
r'^继续$'                # 单独"继续"
```

**匹配即丢弃！**

---

## 🤖 LLM 验证策略

| 置信度 | 操作 | 原因 |
|--------|------|------|
| >= 0.9 | 跳过 LLM | 规则已足够准确 |
| 0.7-0.9 | 可选 | 节省成本 |
| 0.3-0.7 | **必须** | 规则不确定 |
| < 0.3 | 丢弃 | 太弱 |

**推荐**: 只验证 < 0.7 的结果（节省 77% 成本）

---

## 💻 代码片段

### **纯规则提取**
```python
extractor = HybridDecisionExtractor()
result = extractor.extract(thinking, use_llm_validation=False)
```

### **带 LLM 验证**
```python
from anthropic import Anthropic

client = Anthropic(api_key="sk-xxx")
extractor = HybridDecisionExtractor(llm_client=client)
result = extractor.extract(thinking, use_llm_validation=True)

print(f"Final Confidence: {result.final_confidence}")
```

### **批量处理**
```python
result = extractor.process_trace_file(
    'cursor_trace_xxx.json',
    use_llm=False,
    output_file='decisions.json'
)

print(f"Extracted: {result['stats']['decisions_extracted']}")
```

---

## 📊 性能速查

| 指标 | 纯规则 | 规则+验证 |
|------|--------|----------|
| **准确率** | 80-88% | 92-95% |
| **速度** | 1000/秒 | 100/秒 |
| **成本** | $0 | $0.01-0.05 |

---

## 🎓 关键洞察

1. **意图+行动组合** = 最强信号（78%出现率）
2. **段落分隔** = 重要结构特征（39%）
3. **具体对象** = 高质量保证（有对象 → 99%真decision）
4. **77%高置信度** = 无需 LLM 验证

---

## 🔍 调试技巧

### **检查提取结果**
```python
if result:
    print(f"✓ Decision: {result.decision_text}")
    print(f"✓ Patterns: {result.matched_patterns}")
    print(f"✓ Confidence: {result.confidence:.2f}")
else:
    print("✗ No decision found")
```

### **查看详细信息**
```python
print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
```

---

## 📞 常见问题

**Q: 为什么提取率只有 66.7%？**  
A: 并非所有 thinking 都包含 decision，很多是纯分析或描述。

**Q: 如何提高准确率？**  
A: 1) 添加领域词汇；2) 使用 LLM 验证；3) 调整权重

**Q: 成本如何控制？**  
A: 只验证 < 0.7 的结果，预期仅 23% 需要 LLM

**Q: 支持其他语言吗？**  
A: 目前仅中英文，需手动添加其他语言的模式

---

## 🛠️ 快速测试

```bash
# 运行测试
python test_decision_extraction.py

# 查看输出
cat test_output_decisions.json
```

---

**创建**: 2025-11-03  
**文件**: `decision_extractor.py`  
**文档**: `DECISION_EXTRACTION_RULES.md`, `RULE_PATTERNS_SUMMARY.md`


