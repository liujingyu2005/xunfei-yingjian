# 2026年7月第2周工作周报

**汇报周期**：2026年7月21日 - 2026年7月25日  
**汇报人**：AI Agent

---

## 📋 本周工作概述

本周主要围绕两个核心项目展开：**RAG知识库问答系统**（`ai_voice_project`）和**LangGraph/LangChain学习实践**（`langgragh`）。两个项目相互支撑，一方面完善RAG系统的功能和稳定性，另一方面深入学习LangChain核心组件并应用于实际项目中。

---

## 🎯 一、RAG知识库问答系统（ai_voice_project）

### 1.1 核心功能完善

| 功能模块 | 完成情况 | 详情说明 |
|---------|---------|---------|
| 知识库文档入库 | ✅ | 将11个讯飞产品文档（T2说明书、AI学习机T90Pro、词典笔P30Pro、智能办公本Air3Pro、智能离线翻译器、翻译机4.0等）成功入库，知识库规模达436个chunks |
| 流式问答API | ✅ | 实现 `/api/qa-stream` 端点，支持实时推送AI推理过程（Plan-and-Solve → ReAct → Reflection） |
| LangChain Agent | ✅ | 集成LangChain Agent作为默认问答引擎，支持工具调用和推理链 |
| 文件/URL入库 | ✅ | 支持Markdown、PDF、Word等格式文件入库，支持URL链接解析入库 |

### 1.2 技术优化

**模型管理优化**：
- 将BGE模型（`bge-large-zh-v1.5`、`bge-reranker-large`）从系统缓存迁移至项目目录，实现项目自包含
- 新增 `rag_pipeline/model_paths.py`，统一解析本地模型快照路径
- 本地Qwen模型（`Qwen2.5-1.5B-Instruct`）成功加载并运行

**检索策略增强**：
- 新增查询变换策略模块（`query_transform.py`），支持HyDE、Query Rewrite、Multi-Query Expansion三种检索策略
- 实现RRF结果合并算法，提升检索准确性

**启动流程优化**：
- 重构 `start.bat` 和 `start-local-llm.bat`，支持一键启动前端构建、后端服务和本地LLM API
- 自动检测本地模型完整性，缺失时自动降级

### 1.3 问题修复

| 问题 | 解决方案 |
|-----|---------|
| 前端连接拒绝（ERR_CONNECTION_REFUSED） | 确保后端服务正确监听8000端口，重启服务后恢复 |
| Python环境模块缺失 | 统一使用 `ai_voice` conda环境的Python解释器 |
| Git跟踪依赖目录 | 修正 `.gitignore` 策略，移除对 `frontend/node_modules` 的跟踪 |

### 1.4 接口测试结果

本周完成所有API接口测试，核心接口均正常运行：

| 接口 | 状态 |
|-----|------|
| `/api/health` | ✅ 正常 |
| `/api/stats` | ✅ 正常 |
| `/api/search` | ✅ 正常 |
| `/api/qa` | ✅ 正常（RAG检索+LLM生成） |
| `/api/qa-stream` | ✅ 正常（流式推送） |
| `/api/ingest` | ✅ 正常（文件入库） |
| `/api/documents` | ✅ 正常 |

---

## 🎯 二、LangChain/LangGraph学习实践（langgragh）

### 2.1 LangChain核心组件学习

**第1课：LLM的局限性**
- 验证了LLM的三大硬伤：知识截止、无法计算、无法访问私有数据
- 理解了LangChain作为"LLM工具箱"的核心价值

**第2课：Models模型组件**
- 掌握 `ChatOpenAI` 统一接口的使用
- 理解 `temperature` 参数对输出的影响（0=确定性模式，1.0=创造性模式）
- 学会三种消息角色（System/Human/AI）的组合使用
- 掌握流式输出（`stream()`）的实现方式

**第3课：Prompts提示词工程**
- 掌握 `ChatPromptTemplate` 模板化提示词
- 实现多角色提示词（System + Human组合）
- 学习Few-Shot提示技术，通过示例引导AI输出格式
- 开发实用模板：代码审查助手

**第4课：Chains链式调用**
- 掌握LCEL（LangChain Expression Language）管道语法
- 实现最简链：Prompt | LLM | Parser
- 实现多步骤链：翻译 → 总结
- 实现并行链：同时分析优点、缺点、应用场景
- 掌握 `batch()` 批量处理功能

### 2.2 API配置迁移

- 将LLM API从DeepSeek迁移至**讯飞星火Spark Lite**
- 配置正确的 `apipassword` 和 `base_url`
- 修正模型名称（`spark-lite` → `lite`）
- 修复LangChain新版本导入路径问题（`langchain_core`、`langchain_text_splitters`）

### 2.3 LangGraph入门实践

- 实现基础LangGraph工作流（`langgraph_demo.py`）
- 创建 `StateGraph`，定义节点和边
- 实现消息状态管理（`MessagesState`）
- 编译并执行图结构，验证节点间数据流转

---

## 🔗 三、项目融合与知识应用

本周两个项目形成了良好的知识闭环：

```
LangChain学习 → 技术实践 → RAG项目优化
    │                │              │
    ▼                ▼              ▼
  Chains链式    文档加载器     Agent集成
  调用学习      实践应用       至核心流程
    │                │              │
    └────────────────┴──────────────┘
              相互促进
```

**具体应用案例**：
1. 将LangChain Chains知识应用于RAG检索流程，实现多步骤推理链
2. 将Prompt工程知识应用于Agent提示词优化，提升回答质量
3. 将流式输出技术应用于前端问答界面，实现实时推理过程展示

---

## 📈 四、本周成果统计

| 指标 | 数值 | 说明 |
|-----|-----|------|
| 知识库文档数 | 11个 | 讯飞全系列智能硬件产品文档 |
| 向量Chunks数 | 436个 | 知识库总规模 |
| API接口数 | 9个 | 健康检查、统计、搜索、问答、入库等 |
| LangChain课程 | 4课 | Models/Prompts/Chains/LLM局限性 |
| 技术文档 | 6篇 | 日报 + 项目文档 |

---

## 🎯 五、下周工作计划

1. **RAG系统优化**：
   - 优化本地LLM推理速度（当前CPU推理较慢）
   - 增加GPU加速支持
   - 完善前端用户体验

2. **LangGraph进阶学习**：
   - 学习状态图的高级用法
   - 实现工具调用节点
   - 构建完整的Agent工作流

3. **项目融合**：
   - 将LangGraph应用于RAG系统的Agent模块
   - 实现更复杂的多步骤推理流程

4. **文档完善**：
   - 更新项目README文档
   - 补充技术架构说明

---

## 📝 六、问题与风险

| 问题 | 影响 | 计划解决方式 |
|-----|-----|-------------|
| 本地Qwen模型CPU推理较慢（120秒超时） | 影响问答响应速度 | 配置GPU加速或切换外部LLM |
| 项目依赖较多，环境配置复杂 | 影响部署效率 | 完善Docker部署方案 |
| 知识库文档质量参差不齐 | 影响回答准确性 | 统一文档格式和内容标准 |

---

**汇报日期**：2026年7月25日