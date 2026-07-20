"""
=============================================================
TextLoader 演示
=============================================================

TextLoader 是 LangChain 的文档加载器，用于从本地文件系统读取文本文件。
这是 RAG 流程的第一步：数据加载。
=============================================================
"""

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import CharacterTextSplitter

print("=" * 60)
print("📄 TextLoader 演示")
print("=" * 60)

# 第一步：创建 TextLoader 实例
loader = TextLoader("documents/example.txt", encoding="utf-8")
print("\n1. 创建 TextLoader 实例：")
print(f"   - 文件路径: documents/example.txt")
print(f"   - 编码格式: utf-8")

# 第二步：加载文档
documents = loader.load()
print(f"\n2. 加载文档完成，共 {len(documents)} 个 Document 对象")

# 第三步：查看文档内容
if documents:
    doc = documents[0]
    print(f"\n3. Document 对象结构：")
    print(f"   - page_content (内容): {doc.page_content[:100]}...")
    print(f"   - metadata (元信息): {doc.metadata}")

# 第四步：文本分块（RAG 的第二步）
text_splitter = CharacterTextSplitter(
    chunk_size=200,
    chunk_overlap=20,
    separator="\n"
)
split_docs = text_splitter.split_documents(documents)
print(f"\n4. 文本分块完成，共 {len(split_docs)} 个 chunk")

for i, chunk in enumerate(split_docs, 1):
    print(f"\n   Chunk {i} ({len(chunk.page_content)} 字):")
    print(f"   {chunk.page_content}")

print("\n" + "=" * 60)
print("📖 TextLoader 要点总结：")
print("   1. TextLoader 读取本地文本文件，返回 Document 对象列表")
print("   2. Document 包含 page_content（文本内容）和 metadata（元信息）")
print("   3. 加载后通常配合 TextSplitter 进行文本分块")
print("   4. 这是 RAG 流程的第一步：数据加载")
print("=" * 60)