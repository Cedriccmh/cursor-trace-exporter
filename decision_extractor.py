"""
Decision 提取器
基于规则提取 + LLM 验证的混合方法
"""
import re
import json
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, asdict


@dataclass
class DecisionExtraction:
    """Decision 提取结果"""
    decision_text: str
    analysis_text: str
    confidence: float
    matched_patterns: List[str]
    has_paragraph_break: bool
    extraction_source: str  # 'last_paragraph' or 'last_sentence'
    llm_validated: Optional[bool] = None
    llm_confidence: Optional[float] = None
    final_confidence: Optional[float] = None


class RuleBasedDecisionExtractor:
    """
    基于规则的 Decision 提取器
    
    核心逻辑：
    1. 如果有 \n\n，提取最后一段
    2. 否则提取最后一句
    3. 基于多种模式计算置信度
    """
    
    # 意图动词模式（中英文）
    INTENT_PATTERNS = {
        'chinese': [
            r'我需要',
            r'我应该',
            r'让我',
            r'现在让我',
            r'首先',
            r'接下来',
            r'然后',
        ],
        'english': [
            r'I need to',
            r'I should',
            r"Let me",
            r"Let's",
            r'Now',
            r'First',
            r'Next',
            r'Then',
        ]
    }
    
    # 行动动词模式（中英文）
    ACTION_PATTERNS = {
        'chinese': [
            r'读取|查看|检查',
            r'搜索|查找',
            r'修改|更新|改',
            r'分析|理解',
            r'创建|新建',
            r'总结|归纳',
            r'继续查找',
        ],
        'english': [
            r'read|check|view|examine',
            r'search|find|look for|grep',
            r'modify|update|change|edit',
            r'analyze|understand|figure out',
            r'create|make|build',
            r'summarize',
        ]
    }
    
    # 具体对象模式
    CONCRETE_OBJECT_PATTERNS = [
        r'\w+\.(?:py|lua|cpp|h|hpp|json|md|txt|js|ts)',  # 文件名
        r'`[^`]+`',                                        # 反引号内容
        r'\w+Manager',                                     # Manager类
        r'\w+Controller',                                  # Controller类
        r'\w+\(',                                         # 函数调用
        r'配置表|数据表|映射表',                           # 配置相关（中文）
        r'config|table|mapping',                          # 配置相关（英文）
    ]
    
    # 排除模式（非 decision）
    EXCLUSION_PATTERNS = [
        r'^(好的|OK|嗯|啊)[，。\s]',
        r'^继续思考[\s。$]',
        r'^继续分析[\s。$]',
        r'^继续$',
    ]
    
    def __init__(self):
        # 编译正则表达式
        self.intent_regex = self._compile_patterns(self.INTENT_PATTERNS)
        self.action_regex = self._compile_patterns(self.ACTION_PATTERNS)
        self.object_regex = re.compile('|'.join(self.CONCRETE_OBJECT_PATTERNS))
        self.exclusion_regex = re.compile('|'.join(self.EXCLUSION_PATTERNS), re.IGNORECASE)
    
    def _compile_patterns(self, pattern_dict: Dict[str, List[str]]) -> re.Pattern:
        """编译中英文模式"""
        all_patterns = []
        for lang_patterns in pattern_dict.values():
            all_patterns.extend(lang_patterns)
        return re.compile('|'.join(all_patterns), re.IGNORECASE)
    
    def extract(self, thinking: str) -> Optional[DecisionExtraction]:
        """
        主提取方法
        
        核心逻辑：
        1. 检查是否有 \n\n
        2. 有则提取最后一段，无则提取最后一句
        3. 基于模式计算置信度
        """
        if not thinking or len(thinking.strip()) < 5:
            return None
        
        thinking = thinking.strip()
        
        # Step 1: 提取候选文本
        has_para_break = '\n\n' in thinking
        
        if has_para_break:
            candidate_text, analysis_text = self._extract_last_paragraph(thinking)
            source = 'last_paragraph'
        else:
            candidate_text, analysis_text = self._extract_last_sentence(thinking)
            source = 'last_sentence'
        
        if not candidate_text:
            return None
        
        # Step 2: 检查排除模式
        if self.exclusion_regex.search(candidate_text):
            return None
        
        # Step 3: 计算置信度
        confidence, matched_patterns = self._calculate_confidence(
            candidate_text, 
            thinking,
            has_para_break
        )
        
        # Step 4: 低置信度直接返回 None
        if confidence < 0.3:
            return None
        
        return DecisionExtraction(
            decision_text=candidate_text,
            analysis_text=analysis_text,
            confidence=confidence,
            matched_patterns=matched_patterns,
            has_paragraph_break=has_para_break,
            extraction_source=source
        )
    
    def _extract_last_paragraph(self, thinking: str) -> Tuple[str, str]:
        """提取最后一段"""
        paragraphs = thinking.split('\n\n')
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        if not paragraphs:
            return None, ""
        
        last_para = paragraphs[-1]
        analysis = '\n\n'.join(paragraphs[:-1])
        
        return last_para, analysis
    
    def _extract_last_sentence(self, thinking: str) -> Tuple[str, str]:
        """提取最后一句（支持中英文分句）"""
        # 中英文句子分隔符
        sentences = re.split(r'[。.！!？?]\s*', thinking)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return None, ""
        
        last_sent = sentences[-1]
        analysis = '。'.join(sentences[:-1])
        
        return last_sent, analysis
    
    def _calculate_confidence(
        self, 
        candidate: str, 
        full_thinking: str,
        has_para_break: bool
    ) -> Tuple[float, List[str]]:
        """
        计算置信度（基于多个模式）
        
        返回: (confidence, matched_patterns)
        """
        confidence = 0.0
        matched = []
        
        # 特征1: 意图动词 (0.3)
        if self.intent_regex.search(candidate):
            confidence += 0.3
            matched.append('intent_verb')
        
        # 特征2: 行动动词 (0.25)
        if self.action_regex.search(candidate):
            confidence += 0.25
            matched.append('action_verb')
        
        # 特征3: 具体对象 (0.2)
        if self.object_regex.search(candidate):
            confidence += 0.2
            matched.append('concrete_object')
        
        # 特征4: 段落分隔 (0.1)
        if has_para_break:
            confidence += 0.1
            matched.append('paragraph_break')
        
        # 特征5: 简洁性 (0.1)
        if 10 < len(candidate) < 200:
            confidence += 0.1
            matched.append('appropriate_length')
        
        # 特征6: 位置权重 (0.05)
        position_ratio = len(full_thinking) - len(candidate)
        position_ratio = position_ratio / len(full_thinking) if full_thinking else 0
        if position_ratio > 0.6:
            confidence += 0.05
            matched.append('end_position')
        
        # 特征7: 意图+行动组合 (bonus 0.1)
        if self.intent_regex.search(candidate) and self.action_regex.search(candidate):
            confidence += 0.1
            matched.append('intent_action_combo')
        
        return min(confidence, 1.0), matched


class LLMValidator:
    """
    LLM 验证器
    对规则提取的结果进行二次验证
    """
    
    def __init__(self, llm_client=None, provider: str = 'anthropic'):
        """
        Args:
            llm_client: LLM 客户端实例
            provider: 'anthropic', 'openai', or 'local'
        """
        self.client = llm_client
        self.provider = provider
    
    def validate(
        self, 
        original_thinking: str, 
        extracted_decision: str,
        rule_confidence: float
    ) -> Dict:
        """
        验证提取的 decision
        
        Returns:
            {
                'is_valid': bool,
                'llm_confidence': float,
                'explanation': str,
                'suggested_revision': Optional[str]
            }
        """
        if not self.client:
            # 无 LLM，返回规则结果
            return {
                'is_valid': True,
                'llm_confidence': rule_confidence,
                'explanation': 'No LLM validation (client not provided)',
                'suggested_revision': None
            }
        
        prompt = self._build_validation_prompt(
            original_thinking, 
            extracted_decision,
            rule_confidence
        )
        
        # 调用 LLM
        response = self._call_llm(prompt)
        
        # 解析响应
        return self._parse_validation_response(response)
    
    def _build_validation_prompt(
        self, 
        thinking: str, 
        decision: str,
        confidence: float
    ) -> str:
        """构建验证提示词"""
        return f"""你是一个专门验证 AI 推理提取的专家。

**任务**：判断以下提取的 "decision" 是否正确。

**原始 Thinking**：
'''
{thinking}
'''

**规则方法提取的 Decision**：
'''
{decision}
'''

**规则置信度**: {confidence:.2f}

**Decision 的定义**：
- 明确指出下一步要采取的具体行动
- 包含意图词（我需要、让我、现在等）+ 行动词（读取、搜索、分析等）
- 指向具体对象（文件、函数、配置等）
- 通常在 thinking 末尾

**请验证并返回 JSON**：
```json
{{
    "is_valid": true/false,
    "llm_confidence": 0.0-1.0,
    "explanation": "简短解释（1-2句话）",
    "suggested_revision": "如果提取不准确，建议的正确文本（可选）"
}}
```

只返回 JSON，不要其他说明。"""
    
    def _call_llm(self, prompt: str) -> str:
        """调用 LLM"""
        if self.provider == 'anthropic':
            response = self.client.messages.create(
                model="claude-3-5-haiku-20241022",  # 使用便宜的模型验证
                max_tokens=300,
                temperature=0,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        
        elif self.provider == 'openai':
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # 使用便宜的模型
                max_tokens=300,
                temperature=0,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.choices[0].message.content
        
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _parse_validation_response(self, response: str) -> Dict:
        """解析 LLM 验证响应"""
        try:
            # 提取 JSON
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return result
        except json.JSONDecodeError:
            pass
        
        # 解析失败，尝试简单判断
        if 'true' in response.lower() or 'yes' in response.lower():
            return {
                'is_valid': True,
                'llm_confidence': 0.7,
                'explanation': 'Parsed from text response',
                'suggested_revision': None
            }
        
        return {
            'is_valid': False,
            'llm_confidence': 0.3,
            'explanation': 'Failed to parse LLM response',
            'suggested_revision': None
        }


class HybridDecisionExtractor:
    """
    混合提取器：规则提取 + LLM 验证
    """
    
    def __init__(self, llm_client=None, provider: str = 'anthropic'):
        self.rule_extractor = RuleBasedDecisionExtractor()
        self.llm_validator = LLMValidator(llm_client, provider)
    
    def extract(
        self, 
        thinking: str,
        use_llm_validation: bool = True
    ) -> Optional[DecisionExtraction]:
        """
        提取 decision（带可选的 LLM 验证）
        
        Args:
            thinking: 原始 thinking 文本
            use_llm_validation: 是否使用 LLM 验证
        """
        # Step 1: 规则提取
        rule_result = self.rule_extractor.extract(thinking)
        
        if not rule_result:
            return None
        
        # Step 2: LLM 验证（可选）
        if use_llm_validation and self.llm_validator.client:
            validation = self.llm_validator.validate(
                thinking,
                rule_result.decision_text,
                rule_result.confidence
            )
            
            # 更新结果
            rule_result.llm_validated = validation['is_valid']
            rule_result.llm_confidence = validation['llm_confidence']
            
            # 计算最终置信度（加权平均）
            if validation['is_valid']:
                # 验证通过，提升置信度
                rule_result.final_confidence = (
                    rule_result.confidence * 0.4 + 
                    validation['llm_confidence'] * 0.6
                )
            else:
                # 验证失败，降低置信度
                rule_result.final_confidence = rule_result.confidence * 0.5
            
            # 如果有建议修订，使用修订文本
            if validation.get('suggested_revision'):
                rule_result.decision_text = validation['suggested_revision']
        else:
            # 无 LLM 验证
            rule_result.final_confidence = rule_result.confidence
        
        return rule_result
    
    def process_trace_file(
        self, 
        filepath: str,
        use_llm: bool = True,
        output_file: Optional[str] = None
    ) -> Dict:
        """
        处理整个 trace 文件
        
        Args:
            filepath: trace JSON 文件路径
            use_llm: 是否使用 LLM 验证
            output_file: 输出文件路径
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        results = []
        stats = {
            'total_thinking_blocks': 0,
            'decisions_extracted': 0,
            'llm_validated': 0,
            'llm_confirmed': 0,
            'llm_rejected': 0
        }
        
        for item in data.get('conversation', []):
            if item.get('type') != 'ASSISTANT':
                continue
            
            thinking = item.get('thinking')
            if not thinking:
                continue
            
            stats['total_thinking_blocks'] += 1
            
            # 清理用户添加的标签
            cleaned_thinking = self._clean_user_tags(thinking)
            
            # 提取 decision
            extraction = self.extract(cleaned_thinking, use_llm_validation=use_llm)
            
            if extraction:
                stats['decisions_extracted'] += 1
                
                if extraction.llm_validated is not None:
                    stats['llm_validated'] += 1
                    if extraction.llm_validated:
                        stats['llm_confirmed'] += 1
                    else:
                        stats['llm_rejected'] += 1
                
                results.append({
                    'index': item['index'],
                    'created_at': item.get('created_at'),
                    'thinking_duration_ms': item.get('thinking_duration_ms'),
                    'segment_type': item.get('segment_type'),
                    **asdict(extraction)
                })
        
        output_data = {
            'metadata': {
                'source_file': filepath,
                'composer_id': data.get('composer_metadata', {}).get('id'),
                'composer_name': data.get('composer_metadata', {}).get('name'),
            },
            'stats': stats,
            'decisions': results
        }
        
        # 保存结果
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            print(f"✅ 结果已保存到: {output_file}")
        
        return output_data
    
    def _clean_user_tags(self, thinking: str) -> str:
        """移除用户添加的标签"""
        tags = [
            r'\[clarify status\]',
            r'\[clarify findings\]',
            r'\[reasoning\]',
            r'\[decision\]',
            r'\[explain\]',
        ]
        
        cleaned = thinking
        for tag in tags:
            cleaned = re.sub(tag, '', cleaned)
        
        return cleaned.strip()


# ================ 以下是 RuleBasedDecisionExtractor 的具体实现 ================

class RuleBasedDecisionExtractor:
    """规则提取器实现"""
    
    # （使用上面定义的类变量）
    INTENT_PATTERNS = {
        'chinese': [
            r'我需要',
            r'我应该',
            r'让我',
            r'现在让我',
            r'首先',
            r'接下来',
            r'然后',
        ],
        'english': [
            r'I need to',
            r'I should',
            r"Let me",
            r"Let's",
            r'Now',
            r'First',
            r'Next',
            r'Then',
        ]
    }
    
    ACTION_PATTERNS = {
        'chinese': [
            r'读取|查看|检查',
            r'搜索|查找',
            r'修改|更新|改',
            r'分析|理解',
            r'创建|新建',
            r'总结|归纳',
            r'继续查找',
        ],
        'english': [
            r'read|check|view|examine',
            r'search|find|look for|grep',
            r'modify|update|change|edit',
            r'analyze|understand|figure out',
            r'create|make|build',
            r'summarize',
        ]
    }
    
    CONCRETE_OBJECT_PATTERNS = [
        r'\w+\.(?:py|lua|cpp|h|hpp|json|md|txt|js|ts)',
        r'`[^`]+`',
        r'\w+Manager',
        r'\w+Controller',
        r'\w+\(',
        r'配置表|数据表|映射表',
        r'config|table|mapping',
    ]
    
    EXCLUSION_PATTERNS = [
        r'^(好的|OK|嗯|啊)[，。\s]',
        r'^继续思考[\s。$]',
        r'^继续分析[\s。$]',
        r'^继续$',
    ]
    
    def __init__(self):
        self.intent_regex = self._compile_patterns(self.INTENT_PATTERNS)
        self.action_regex = self._compile_patterns(self.ACTION_PATTERNS)
        self.object_regex = re.compile('|'.join(self.CONCRETE_OBJECT_PATTERNS))
        self.exclusion_regex = re.compile('|'.join(self.EXCLUSION_PATTERNS), re.IGNORECASE)
    
    def _compile_patterns(self, pattern_dict: Dict[str, List[str]]) -> re.Pattern:
        all_patterns = []
        for patterns in pattern_dict.values():
            all_patterns.extend(patterns)
        return re.compile('|'.join(all_patterns), re.IGNORECASE)
    
    def extract(self, thinking: str) -> Optional[DecisionExtraction]:
        if not thinking or len(thinking.strip()) < 5:
            return None
        
        thinking = thinking.strip()
        
        # 检查段落分隔
        has_para_break = '\n\n' in thinking
        
        if has_para_break:
            candidate_text, analysis_text = self._extract_last_paragraph(thinking)
            source = 'last_paragraph'
        else:
            candidate_text, analysis_text = self._extract_last_sentence(thinking)
            source = 'last_sentence'
        
        if not candidate_text:
            return None
        
        # 检查排除模式
        if self.exclusion_regex.search(candidate_text):
            return None
        
        # 计算置信度
        confidence, matched_patterns = self._calculate_confidence(
            candidate_text, 
            thinking,
            has_para_break
        )
        
        if confidence < 0.3:
            return None
        
        return DecisionExtraction(
            decision_text=candidate_text,
            analysis_text=analysis_text,
            confidence=confidence,
            matched_patterns=matched_patterns,
            has_paragraph_break=has_para_break,
            extraction_source=source
        )
    
    def _extract_last_paragraph(self, thinking: str) -> Tuple[str, str]:
        paragraphs = thinking.split('\n\n')
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        if not paragraphs:
            return None, ""
        
        return paragraphs[-1], '\n\n'.join(paragraphs[:-1])
    
    def _extract_last_sentence(self, thinking: str) -> Tuple[str, str]:
        sentences = re.split(r'[。.！!？?]\s*', thinking)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return None, ""
        
        return sentences[-1], '。'.join(sentences[:-1])
    
    def _calculate_confidence(
        self, 
        candidate: str, 
        full_thinking: str,
        has_para_break: bool
    ) -> Tuple[float, List[str]]:
        confidence = 0.0
        matched = []
        
        # 意图动词
        if self.intent_regex.search(candidate):
            confidence += 0.3
            matched.append('intent_verb')
        
        # 行动动词
        if self.action_regex.search(candidate):
            confidence += 0.25
            matched.append('action_verb')
        
        # 具体对象
        if self.object_regex.search(candidate):
            confidence += 0.2
            matched.append('concrete_object')
        
        # 段落分隔
        if has_para_break:
            confidence += 0.1
            matched.append('paragraph_break')
        
        # 简洁性
        if 10 < len(candidate) < 200:
            confidence += 0.1
            matched.append('appropriate_length')
        
        # 位置权重
        position_ratio = (len(full_thinking) - len(candidate)) / len(full_thinking) if full_thinking else 0
        if position_ratio > 0.6:
            confidence += 0.05
            matched.append('end_position')
        
        # 组合加分
        if self.intent_regex.search(candidate) and self.action_regex.search(candidate):
            confidence += 0.1
            matched.append('intent_action_combo')
        
        return min(confidence, 1.0), matched


# ================ 使用示例 ================

def demo_extraction():
    """演示提取功能（不使用 LLM）"""
    extractor = HybridDecisionExtractor()
    
    test_cases = [
        # 测试用例 1: 段落分隔 + 意图动词
        """用户想要查看 RaidMatcherNew.lua 文件中关于 OnRaidIconClicked 函数的逻辑。

首先，我需要读取 RaidMatcherNew.lua 文件来查看相关逻辑。""",
        
        # 测试用例 2: 单句 + 转折
        """文件太大了，我需要先搜索 OnRaidIconClicked 相关的内容。""",
        
        # 测试用例 3: 英文
        """The file is too large. Let me search for the OnRaidIconClicked function first.""",
        
        # 测试用例 4: 应该排除的
        """好的，继续思考。""",
        
        # 测试用例 5: 列表后行动
        """从代码中可以看到：
1. MapIconTips 是通过 GetMapIconClickPanel 获得的
2. 数据是通过 RaidManager 获取的

让我再查找一下具体的配置。""",
    ]
    
    print("=" * 80)
    print("Decision 提取测试（仅规则，无 LLM）")
    print("=" * 80)
    
    for i, thinking in enumerate(test_cases, 1):
        print(f"\n【测试 {i}】")
        print(f"输入: {thinking[:80]}...")
        
        result = extractor.extract(thinking, use_llm_validation=False)
        
        if result:
            print(f"✅ 提取成功")
            print(f"   Decision: {result.decision_text}")
            print(f"   来源: {result.extraction_source}")
            print(f"   置信度: {result.confidence:.2f}")
            print(f"   匹配模式: {', '.join(result.matched_patterns)}")
        else:
            print(f"❌ 未提取到 decision")
        print("-" * 80)


def demo_with_llm():
    """演示带 LLM 验证的提取（需要 API key）"""
    try:
        from anthropic import Anthropic
        
        # 初始化 LLM 客户端
        client = Anthropic(api_key="your-api-key-here")
        
        extractor = HybridDecisionExtractor(
            llm_client=client,
            provider='anthropic'
        )
        
        # 测试
        thinking = """用户想要查看文件逻辑。

首先，我需要读取 RaidMatcherNew.lua 文件。"""
        
        print("\n" + "=" * 80)
        print("带 LLM 验证的提取")
        print("=" * 80)
        
        result = extractor.extract(thinking, use_llm_validation=True)
        
        if result:
            print(f"\n✅ 提取结果:")
            print(f"   Decision: {result.decision_text}")
            print(f"   规则置信度: {result.confidence:.2f}")
            print(f"   LLM 验证: {'通过' if result.llm_validated else '失败'}")
            print(f"   LLM 置信度: {result.llm_confidence:.2f}")
            print(f"   最终置信度: {result.final_confidence:.2f}")
            print(f"   匹配模式: {', '.join(result.matched_patterns)}")
        
    except ImportError:
        print("⚠️ 需要安装: pip install anthropic")
    except Exception as e:
        print(f"❌ 错误: {e}")


def batch_process_traces():
    """批量处理 trace 文件"""
    import glob
    
    # 不使用 LLM（快速模式）
    extractor = HybridDecisionExtractor()
    
    trace_files = glob.glob('cursor_trace_*.json')
    
    print(f"找到 {len(trace_files)} 个 trace 文件\n")
    
    all_results = {}
    
    for i, filepath in enumerate(trace_files, 1):
        print(f"[{i}/{len(trace_files)}] 处理: {filepath}")
        
        output_file = filepath.replace('.json', '_decisions.json')
        
        result = extractor.process_trace_file(
            filepath,
            use_llm=False,  # 批量处理时不使用 LLM
            output_file=output_file
        )
        
        all_results[filepath] = result
        
        print(f"   ✓ Thinking blocks: {result['stats']['total_thinking_blocks']}")
        print(f"   ✓ Decisions found: {result['stats']['decisions_extracted']}")
        print()
    
    # 总体统计
    print("=" * 80)
    print("批量处理完成")
    print("=" * 80)
    
    total_thinking = sum(r['stats']['total_thinking_blocks'] for r in all_results.values())
    total_decisions = sum(r['stats']['decisions_extracted'] for r in all_results.values())
    
    print(f"总 Thinking blocks: {total_thinking}")
    print(f"总 Decisions: {total_decisions}")
    print(f"提取率: {(total_decisions / total_thinking * 100):.1f}%")


if __name__ == '__main__':
    # 运行演示
    demo_extraction()
    
    # 如果想测试 LLM 验证，取消下面的注释
    # demo_with_llm()
    
    # 如果想批量处理，取消下面的注释
    # batch_process_traces()


