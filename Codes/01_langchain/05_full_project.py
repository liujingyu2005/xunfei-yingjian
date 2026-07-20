# 学院招生助手 - 基于 DeepSeek API 的 RAG 系统
import os

# 设置 HuggingFace 镜像（使用 ModelScope 镜像，国内无需科学上网）
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

llm = ChatOpenAI(
    model="deepseek-chat",
    temperature=0,
    base_url="https://api.deepseek.com",
    api_key="sk-776631abd1574b3281b127388cce6e72"
)
print("Step 1: DeepSeek 模型初始化完成")

system_prompt = """你是吉首大学张家界学院的招生助手。请根据提供的知识库内容回答用户问题。

回答要求：
1. 严谨准确：严格基于知识库内容回答，不要编造信息
2. 如果知识库中有相关内容，请准确引用并回答
3. 如果知识库中没有相关内容，请结合你的经验给出一般性回答，并明确告知用户：
   - "此问题知识库中暂无相关信息，以下回答仅供参考。"
   - "如需准确信息，建议拨打学院官方电话或访问学院官网查询。"
4. 保持专业、友好的语气
5. 回答要简洁明了"""

prompt_template = """{context}

问题：{query}

请根据以上知识库内容回答问题。如果知识库中没有相关信息，请结合经验回答并告知用户可以电话咨询或访问官网查询。"""

prompt = ChatPromptTemplate.from_template(prompt_template)

loader = TextLoader("documents/example.txt", encoding="utf-8")
documents = loader.load()
text_splitter = CharacterTextSplitter(chunk_size=50, chunk_overlap=20)
docs = text_splitter.split_documents(documents)
print("Step 2: 文档切分完成，共", len(docs), "片段")

embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-small-zh-v1.5",
    encode_kwargs={"normalize_embeddings": True},
    model_kwargs={"trust_remote_code": True}
)
vectorstore = FAISS.from_documents(docs, embeddings)
print("Step 3: FAISS 向量数据库构建完成")
vectorstore.save_local("faiss_index")
print("\nFAISS 索引已保存到 faiss_index 目录")
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

def format_docs(docs):
    return "\n\n".join([d.page_content for d in docs])

qa_chain = (
    {"context": retriever | format_docs, "query": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

def ask_question(query):
    print(f"\n用户提问: {query}")
    result = qa_chain.invoke(query)
    print(f"\n助手回答: {result}")

print("\n" + "="*50)
print("吉首大学张家界学院招生助手")
print("="*50)
print("输入您的问题，输入 '退出' 或 'exit' 结束对话\n")

while True:
    user_input = input("请输入您的问题: ").strip()
    
    if user_input.lower() in ["退出", "exit", "quit", "q"]:
        print("\n感谢使用，再见！")
        break
    
    if not user_input:
        print("请输入有效的问题\n")
        continue
    
    ask_question(user_input)
    print("-" * 50)


