from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
from typing import List, Dict

class RerankingService:
    def __init__(self):
        self.model_name = "cross-encoder/ms-marco-MiniLM-L-6-v2"
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        self.model.eval()
    
    def rerank(self, query: str, documents: List[Dict], top_k: int = 5) -> List[Dict]:
        """Rerank documents based on relevance to query"""
        if not documents:
            return []
        
        # Prepare pairs
        pairs = [(query, doc["text"]) for doc in documents]
        
        # Tokenize
        features = self.tokenizer(
            pairs,
            padding=True,
            truncation=True,
            return_tensors="pt",
            max_length=512
        )
        
        # Get scores
        with torch.no_grad():
            scores = self.model(**features).logits.squeeze(-1)
        
        # Convert scores to probabilities
        scores = torch.sigmoid(scores).numpy()
        
        # Combine scores with documents
        reranked = []
        for doc, score in zip(documents, scores):
            doc["rerank_score"] = float(score)
            reranked.append(doc)
        
        # Sort by rerank score
        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
        
        return reranked[:top_k]