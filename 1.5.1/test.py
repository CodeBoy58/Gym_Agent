from pymilvus import connections, Collection, utility

connections.connect(
    alias="default",
    host="127.0.0.1",
    port="19530"
)

print("Collections:", utility.list_collections())

collection = Collection("rag_collection")

collection.load()

results = collection.query(
    expr="",
    limit=10,
    output_fields=["id", "text", "embedding"]
)

def format_embedding(emb, n=5):
    return [round(x, 4) for x in emb[:n]]

for i, item in enumerate(results, 1):
    text = item.get("text", "")          # ✅ 不再截断
    emb = format_embedding(item.get("embedding", []))
    _id = item.get("id", "")

    print(f"""
===== 数据 {i} =====
ID: {_id}
文本: {text}
向量(前5个): {emb}
""")