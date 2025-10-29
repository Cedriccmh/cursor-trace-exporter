# Cursor Trace Exporter

[中文](#中文) | [English](#english)

---

## 中文

从 Cursor IDE 的本地数据库导出完整的对话历史，包括 Agent 回复和工具调用详情。

### 📁 项目结构

```
cursor-trace-exporter/
├── export_cursor_history.py              # 简化版导出脚本（推荐）
├── export_cursor_history_COMPLETE.py     # 完整版导出脚本（所有84个字段）
├── README.md                              # 本文件
├── docs/                                  # 文档目录
│   ├── cursor_history_storage_location.md          # 技术文档
│   ├── CURSOR_HISTORY_ANALYSIS_SUMMARY.md          # 项目总结
│   ├── README_CURSOR_ANALYSIS.md                   # 使用指南
│   └── PARSING_RECOMMENDATIONS.md                  # JSON解析建议
└── examples/                              # 示例导出
    └── example_clangd_config_session.json          # 示例会话
```


https://github.com/user-attachments/assets/ef4858a7-09b4-4b69-ae53-8bf12482c1c6


### 🚀 快速开始

#### 1. 查看所有可用会话（不导出）
```bash
python export_cursor_history.py
```

**特性：**
- 静默模式，不在命令行显示详细内容
- 自动保存为 `cursor_composers_list_YYYYMMDD_HHMMSS.txt` 文件
- 显示全部会话（不限制数量）
- 自动过滤掉消息数为 0 的空会话
- **按时间倒序排列**（最新的会话在最前面）
- **索引直接对应**（清单中的编号可直接用于导出命令）
- 只在命令行显示 `[OK]` 提示和使用说明

#### 2. 导出会话

**导出全部会话：**
```bash
python export_cursor_history.py all
```

**导出指定索引的会话：**
```bash
python export_cursor_history.py 1        # 导出第1个会话
python export_cursor_history.py 1,3,5    # 导出第1、3、5个会话
```

#### 3. 使用完整版（包含所有84个字段）
```bash
python export_cursor_history_COMPLETE.py
```

### 📊 导出内容

#### 导出文件类型

- **会话清单**: `cursor_composers_list_YYYYMMDD_HHMMSS.txt` - 可用会话列表
- **会话详情**: `cursor_trace_<name>_YYYYMMDD_HHMMSS.json` - 完整对话记录（使用会话名称，更易识别）

#### 导出字段

**简化版（推荐）：**
- **基础字段**: index, type, text, created_at
- **思考过程**: thinking, thinking_duration_ms
- **工具调用**: tool_call.name, status, raw_args, result, error

**完整版：**
包含所有 84 个数据库字段（详见文档）。

### 🔑 核心特性

✅ 完整的对话历史（用户消息 + Agent 回复）  
✅ 工具调用详情（参数、结果、错误）  
✅ 思考过程（如果开启了 thinking 模式）  
✅ 递归解析嵌套 JSON（自动展开所有层级）  
✅ 无多重转义符  
✅ 静默模式导出清单（不打印冗余信息）  
✅ 自动过滤空会话（消息数为 0）  
✅ **时间倒序排列**（最新会话在最前，方便查看最近的trace）  
✅ **索引直接对应**（清单编号与导出参数完全一致）  
✅ **可读文件名**（使用会话名称而非ID，一目了然）  
✅ 命令行参数支持（all/单个/多个）  

### 💡 使用场景

- 📖 学习 AI 对话历史
- 📊 分析工具使用模式
- 💾 备份重要对话
- 🔍 研究 Agent 行为

### ⚠️ 注意事项

1. 导出的数据可能包含敏感信息，请妥善保管
2. 导出时请确保 Cursor 未在运行
3. 数据库路径：`%APPDATA%\Cursor\User\globalStorage\state.vscdb`

### 📄 许可

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## English

Export complete conversation history from Cursor IDE's local database, including Agent responses and tool call details.

### 📁 Project Structure

```
cursor-trace-exporter/
├── export_cursor_history.py              # Simplified export script (recommended)
├── export_cursor_history_COMPLETE.py     # Complete export script (all 84 fields)
├── README.md                              # This file
├── docs/                                  # Documentation
│   ├── cursor_history_storage_location.md          # Technical docs
│   ├── CURSOR_HISTORY_ANALYSIS_SUMMARY.md          # Project summary
│   ├── README_CURSOR_ANALYSIS.md                   # User guide
│   └── PARSING_RECOMMENDATIONS.md                  # JSON parsing tips
└── examples/                              # Export examples
    └── example_clangd_config_session.json          # Example session
```

https://github.com/user-attachments/assets/ef4858a7-09b4-4b69-ae53-8bf12482c1c6


### 🚀 Quick Start

#### 1. List All Available Sessions (No Export)
```bash
python export_cursor_history.py
```

**Features:**
- Silent mode - no verbose output to console
- Auto-save to `cursor_composers_list_YYYYMMDD_HHMMSS.txt`
- Show all sessions (no limit)
- Auto-filter empty sessions (message count = 0)
- **Reverse chronological order** (newest sessions first)
- **Direct index mapping** (list numbers match export parameters)
- Only show `[OK]` prompt and usage instructions

#### 2. Export Sessions

**Export all sessions:**
```bash
python export_cursor_history.py all
```

**Export specific sessions by index:**
```bash
python export_cursor_history.py 1        # Export 1st session
python export_cursor_history.py 1,3,5    # Export 1st, 3rd, 5th sessions
```

#### 3. Use Complete Version (All 84 Fields)
```bash
python export_cursor_history_COMPLETE.py
```

### 📊 Export Content

#### Export File Types

- **Session List**: `cursor_composers_list_YYYYMMDD_HHMMSS.txt` - Available sessions
- **Session Details**: `cursor_trace_<name>_YYYYMMDD_HHMMSS.json` - Full conversation trace (using session name for easy identification)

#### Export Fields

**Simplified Version (Recommended):**
- **Basic Fields**: index, type, text, created_at
- **Thinking Process**: thinking, thinking_duration_ms
- **Tool Calls**: tool_call.name, status, raw_args, result, error

**Complete Version:**
Contains all 84 database fields (see documentation for details).

### 🔑 Key Features

✅ Complete conversation history (user messages + agent responses)  
✅ Tool call details (parameters, results, errors)  
✅ Thinking process (if thinking mode enabled)  
✅ Recursive JSON parsing (auto-expand all nested levels)  
✅ No multiple escape characters  
✅ Silent mode for listing (no redundant output)  
✅ Auto-filter empty sessions (message count = 0)  
✅ **Reverse chronological order** (latest sessions first for easy access)  
✅ **Direct index correspondence** (list numbers match export parameters exactly)  
✅ **Readable filenames** (using session names instead of IDs)  
✅ Command-line argument support (all/single/multiple)  

### 💡 Use Cases

- 📖 Study AI conversation history
- 📊 Analyze tool usage patterns
- 💾 Backup important conversations
- 🔍 Research agent behavior

### ⚠️ Notes

1. Exported data may contain sensitive information - handle with care
2. Ensure Cursor is not running during export
3. Database path: `%APPDATA%\Cursor\User\globalStorage\state.vscdb`

### 📄 License

MIT License - See [LICENSE](LICENSE) file for details

---

**Created**: 2025-10-29  
**Database Version**: Cursor state.vscdb  
**Field Count**: 84 (complete) / 11 (simplified)
