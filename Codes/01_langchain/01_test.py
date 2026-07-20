from langchain_openai import ChatOpenAI
import os
os.environ["OPENAI_API_KEY"] = 'c395c84fa0890d261d45fec2249e5e55'
llm = ChatOpenAI(model_name="Spark Lite", max_tokens=1024, base_url="https://spark-api-open.xf-yun.com/v1/chat/completions")
response = llm.invoke("怎么评价人工智能")
print(response.content)