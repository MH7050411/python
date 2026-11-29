import os
from openai import OpenAI
from langchain_community.embeddings import OpenAIEmbeddings

# 【升级点 1：密钥安全】不再明文写死，全部从系统环境变量读取
# 硅基流动apikey
SILICON_API_KEY = os.getenv("SILICON_API_KEY")
# 高德apikey
AMAP_API_KEY = os.getenv("AMAP_API_KEY")

# RAG 向量化模型初始化
rag_embedding = OpenAIEmbeddings(
    api_key=SILICON_API_KEY,
    base_url="https://api.siliconflow.cn/v1",
    model="BAAI/bge-m3",
)
