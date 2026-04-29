import re
import logging
from typing import List, Dict, Any, Tuple
from collections import defaultdict

from config import Config

logger = logging.getLogger(__name__)


class SimilarityDetector:
    def __init__(self, threshold: float = None):
        self.threshold = threshold or Config.SIMILARITY_THRESHOLD
    
    def preprocess_text(self, text: str) -> str:
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.lower().strip()
    
    def get_word_frequency(self, text: str) -> Dict[str, int]:
        words = text.split()
        freq = defaultdict(int)
        for word in words:
            if len(word) > 1:
                freq[word] += 1
        return freq
    
    def jaccard_similarity(self, text1: str, text2: str) -> float:
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)
    
    def cosine_similarity(self, text1: str, text2: str) -> float:
        freq1 = self.get_word_frequency(text1)
        freq2 = self.get_word_frequency(text2)
        
        if not freq1 or not freq2:
            return 0.0
        
        all_words = set(freq1.keys()).union(set(freq2.keys()))
        
        dot_product = 0
        magnitude1 = 0
        magnitude2 = 0
        
        for word in all_words:
            count1 = freq1.get(word, 0)
            count2 = freq2.get(word, 0)
            
            dot_product += count1 * count2
            magnitude1 += count1 ** 2
            magnitude2 += count2 ** 2
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 ** 0.5 * magnitude2 ** 0.5)
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        preprocessed1 = self.preprocess_text(text1)
        preprocessed2 = self.preprocess_text(text2)
        
        jaccard = self.jaccard_similarity(preprocessed1, preprocessed2)
        cosine = self.cosine_similarity(preprocessed1, preprocessed2)
        
        return (jaccard + cosine) / 2
    
    def group_documents(self, documents: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        if not documents:
            return []
        
        groups = []
        visited = set()
        
        for i, doc1 in enumerate(documents):
            if i in visited:
                continue
            
            group = [doc1]
            visited.add(i)
            
            for j, doc2 in enumerate(documents):
                if i == j or j in visited:
                    continue
                
                similarity = self.calculate_similarity(doc1['content'], doc2['content'])
                logger.debug(f"Similarity between {doc1['filename']} and {doc2['filename']}: {similarity:.4f}")
                
                if similarity >= self.threshold:
                    group.append(doc2)
                    visited.add(j)
                    logger.info(f"Grouped {doc2['filename']} with {doc1['filename']} (similarity: {similarity:.4f})")
            
            groups.append(group)
        
        logger.info(f"Created {len(groups)} document groups from {len(documents)} documents")
        return groups
    
    def merge_documents(self, group: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not group:
            return None
        
        if len(group) == 1:
            return group[0]
        
        merged_content = "\n\n".join([doc['content'] for doc in group])
        filenames = [doc['filename'] for doc in group]
        
        return {
            'filename': f"merged_{'_'.join(filenames)}",
            'filenames': filenames,
            'content': merged_content,
            'is_merged': True,
            'document_count': len(group)
        }
