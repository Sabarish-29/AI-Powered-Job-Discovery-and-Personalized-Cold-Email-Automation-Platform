from __future__ import annotations

import os
import uuid
from typing import List

import chromadb
import pandas as pd


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
VECTORSTORE_DIR_PRIMARY = os.path.join(BASE_DIR, "vectorstore_v2")
VECTORSTORE_DIR_FALLBACK = os.path.join(BASE_DIR, "vectorstore_autogen")


class Portfolio:
    def __init__(self, file_path: str = os.path.join("app", "resource", "my_portfolio.csv")) -> None:
        self.file_path = file_path
        self.data = pd.read_csv(file_path)
        # Prefer the newer vectorstore path to avoid schema mismatches
        try:
            self.chroma_client = chromadb.PersistentClient(VECTORSTORE_DIR_PRIMARY)
            self.collection = self.chroma_client.get_or_create_collection(name="portfolio")
        except Exception:
            # Fallback to a fresh store if the existing one is incompatible
            self.chroma_client = chromadb.PersistentClient(VECTORSTORE_DIR_FALLBACK)
            self.collection = self.chroma_client.get_or_create_collection(name="portfolio")

    def load_portfolio(self) -> None:
        if not self.collection.count():
            docs: List[str] = []
            metas: List[dict] = []
            ids: List[str] = []
            for _, row in self.data.iterrows():
                tech = str(row["Techstack"]) if not pd.isna(row["Techstack"]) else ""
                link = str(row["Links"]) if not pd.isna(row["Links"]) else ""
                if not tech:
                    continue
                docs.append(tech)
                metas.append({"links": link})
                ids.append(str(uuid.uuid4()))
            if docs:
                self.collection.add(documents=docs, metadatas=metas, ids=ids)

    def query_links(self, skills: List[str]) -> List[dict]:
        try:
            query = skills or ["portfolio"]
            res = self.collection.query(query_texts=query, n_results=2)
            # res["metadatas"] is a list of lists per query; flatten
            metadatas = res.get("metadatas") or []
            if metadatas and isinstance(metadatas[0], list):
                return metadatas[0]
            return metadatas
        except Exception:
            return []