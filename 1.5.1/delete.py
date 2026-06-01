from pymilvus import connections, utility

# ✅ 先连接 Milvus
connections.connect(
    alias="default",
    host="127.0.0.1",
    port="19530"
)

# ✅ 再删除 collection
utility.drop_collection("rag_collection")

print("✅ 删除成功")