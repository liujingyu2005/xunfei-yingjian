# Agent培训项目

这是一个关于AI Agent开发的培训项目，包含多个模块和示例代码。

## 项目结构

- `Codes/00-model-download/` - 模型下载和本地LLM使用
- `Codes/01_langchain/` - LangChain基础教程
- `Codes/02-langchain-agent-tutorial/` - LangChain Agent教程
- `Codes/03-mcp-tutorial/` - MCP (Model Context Protocol) 教程

## 环境要求

- Python 3.11+
- Conda环境

## 安装步骤

1. 创建并激活conda环境：
```bash
conda create -n agent-env python=3.11 -y
conda activate agent-env
```

2. 安装依赖：
```bash
cd Codes
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 模型下载

运行模型下载脚本：
```bash
python Codes/00-model-download/download_model.py
```

这将下载Qwen2.5-1.5B模型到本地。

## 使用说明

### 本地LLM使用

```bash
python Codes/00-model-download/llm_chat.py
```

### LangChain基础

查看 `Codes/01_langchain/` 目录中的示例文件。

### Agent开发

查看 `Codes/02-langchain-agent-tutorial/` 目录中的Agent教程。

## 注意事项

- 模型文件较大（约3GB），请确保有足够的磁盘空间
- 如果遇到内存不足的问题，请增加Windows虚拟内存或使用更小的模型
- `.env` 文件包含敏感信息，请勿上传到GitHub

## 许可证

MIT License