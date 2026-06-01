import os
import re
from typing import List, Dict

from pymilvus import (
    connections, Collection, FieldSchema,
    CollectionSchema, DataType, utility
)
from sentence_transformers import SentenceTransformer


class MilvusRAGRetriever:
    def __init__(
        self,
        dim: int = 768,
        collection_name: str = "rag_collection",
        host: str = "localhost",
        port: str = "19530",
        data_path: str = "./ragdb",
        model_path: str = None   # ✅ 改这里
    ):

        self.dim = dim
        self.collection_name = collection_name
        self.data_path = data_path

        connections.connect("default", host=host, port=port)

        # ================== 自动找公共模型 ==================
        if model_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            model_path = os.path.join(base_dir, "bge_model")

        if not os.path.exists(model_path):
            raise ValueError(f"Model path not found: {model_path}")

        self.model = SentenceTransformer(
            model_path,
            device="cpu"
        )

        # ================== Collection ==================
        self.collection = self._init_collection()

        # ⚠️ 必须先 load 才能读 num_entities
        self.collection.load()

        # ✅ 只在空库时建库
        # if self.collection.num_entities == 0:
        #     print("[RAG] empty collection, building index...")
        #     self.build_index()

    # ================== Collection ==================
    def _init_collection(self):
        if self.collection_name in utility.list_collections():
            return Collection(self.collection_name)

        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self.dim),
            FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="source", dtype=DataType.VARCHAR, max_length=512),
        ]

        schema = CollectionSchema(fields, "RAG collection")
        collection = Collection(self.collection_name, schema)

        collection.create_index(
            "embedding",
            {
                "index_type": "IVF_FLAT",
                "metric_type": "COSINE",
                "params": {"nlist": 128}
            }
        )

        return collection

    # ================== Chunking ==================
    def _chunk_text(self, text: str, max_len=300):
        sentences = re.split(r'(?<=[。！？.!?])', text)

        chunks, current = [], ""

        for sent in sentences:
            if len(current) + len(sent) <= max_len:
                current += sent
            else:
                if current:
                    chunks.append(current)
                current = sent

        if current:
            chunks.append(current)

        # overlap
        final_chunks = []
        overlap = 80

        for i in range(len(chunks)):
            if i == 0:
                final_chunks.append(chunks[i])
            else:
                final_chunks.append(chunks[i-1][-overlap:] + chunks[i])

        return final_chunks

    # ================== 建库 ==================
    def build_index(self):

        texts, sources = [], []

        for file in os.listdir(self.data_path):
            if not file.endswith(".txt"):
                continue

            with open(os.path.join(self.data_path, file), "r", encoding="utf-8") as f:
                raw_text = f.read()

            chunks = self._chunk_text(raw_text)

            for i, chunk in enumerate(chunks):
                texts.append("表示段落：" + chunk)
                sources.append(f"{file}#chunk{i}")

        if not texts:
            print("[RAG] No documents found")
            return

        embeddings = self.model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True
        ).tolist()

        self.collection.insert([embeddings, texts, sources])

        print(f"[RAG] Indexed {len(texts)} chunks")

    # ================== 检索 ==================
    def search(self, query: str, top_k: int = 3, score_threshold: float = 0.5):

        query_vec = self.model.encode(
            ["为这个句子生成表示以用于检索相关文章：" + query],
            normalize_embeddings=True
        )[0].tolist()

        results = self.collection.search(
            data=[query_vec],
            anns_field="embedding",
            param={"metric_type": "COSINE", "params": {"nprobe": 10}},
            limit=min(10, top_k * 5),
            output_fields=["text", "source"]
        )

        candidates = []
        seen_texts = set()

        for hit in results[0]:
            text = hit.entity.get("text")
            score = hit.score

            # ===== 1. 阈值过滤 =====
            if score < score_threshold:
                continue

            # ===== 2. 去重 =====
            if text in seen_texts:
                continue
            seen_texts.add(text)

            candidates.append({
                "text": text,
                "source": hit.entity.get("source"),
                "score": score
            })

        # ===== 排序 + 截断 =====
        candidates = sorted(candidates, key=lambda x: x["score"], reverse=True)

        return candidates[:top_k]