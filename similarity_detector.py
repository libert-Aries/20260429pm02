import re
import logging
import hashlib
from typing import List, Dict, Any, Tuple
from collections import defaultdict

from config import Config

logger = logging.getLogger(__name__)


class SimilarityDetector:
    def __init__(self, threshold: float = None):
        self.threshold = threshold or Config.SIMILARITY_THRESHOLD
        self._jieba_available = self._check_jieba()
    
    def _check_jieba(self) -> bool:
        try:
            import jieba
            return True
        except ImportError:
            logger.warning("jieba library not installed. Using simple character-based tokenization for Chinese.")
            return False
    
    def tokenize(self, text: str) -> List[str]:
        if self._jieba_available:
            import jieba
            words = list(jieba.cut(text, cut_all=False))
            return [w.strip() for w in words if w.strip() and len(w.strip()) > 0]
        else:
            return self._simple_tokenize(text)
    
    def _simple_tokenize(self, text: str) -> List[str]:
        tokens = []
        english_pattern = re.compile(r'[a-zA-Z]+')
        number_pattern = re.compile(r'\d+')
        
        i = 0
        while i < len(text):
            char = text[i]
            
            english_match = english_pattern.match(text, i)
            if english_match:
                tokens.append(english_match.group().lower())
                i = english_match.end()
                continue
            
            number_match = number_pattern.match(text, i)
            if number_match:
                tokens.append(number_match.group())
                i = number_match.end()
                continue
            
            if '\u4e00' <= char <= '\u9fff':
                if i + 1 < len(text) and '\u4e00' <= text[i+1] <= '\u9fff':
                    bigram = text[i:i+2]
                    tokens.append(bigram)
                    i += 1
                else:
                    tokens.append(char)
                    i += 1
                continue
            
            if char.strip():
                tokens.append(char)
            
            i += 1
        
        return tokens
    
    def preprocess_text(self, text: str) -> str:
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.lower().strip()
    
    def get_token_frequency(self, text: str) -> Dict[str, int]:
        tokens = self.tokenize(text)
        freq = defaultdict(int)
        for token in tokens:
            if len(token) >= 1:
                freq[token] += 1
        return freq
    
    def ngram_similarity(self, text1: str, text2: str, n: int = 2) -> float:
        def get_ngrams(text, n):
            ngrams = set()
            for i in range(len(text) - n + 1):
                ngrams.add(text[i:i+n])
            return ngrams
        
        ngrams1 = get_ngrams(text1, n)
        ngrams2 = get_ngrams(text2, n)
        
        if not ngrams1 or not ngrams2:
            return 0.0
        
        intersection = ngrams1.intersection(ngrams2)
        union = ngrams1.union(ngrams2)
        
        return len(intersection) / len(union)
    
    def jaccard_similarity(self, text1: str, text2: str) -> float:
        tokens1 = set(self.tokenize(text1))
        tokens2 = set(self.tokenize(text2))
        
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = tokens1.intersection(tokens2)
        union = tokens1.union(tokens2)
        
        return len(intersection) / len(union)
    
    def cosine_similarity(self, text1: str, text2: str) -> float:
        freq1 = self.get_token_frequency(text1)
        freq2 = self.get_token_frequency(text2)
        
        if not freq1 or not freq2:
            return 0.0
        
        all_tokens = set(freq1.keys()).union(set(freq2.keys()))
        
        dot_product = 0
        magnitude1 = 0
        magnitude2 = 0
        
        for token in all_tokens:
            count1 = freq1.get(token, 0)
            count2 = freq2.get(token, 0)
            
            dot_product += count1 * count2
            magnitude1 += count1 ** 2
            magnitude2 += count2 ** 2
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 ** 0.5 * magnitude2 ** 0.5)
    
    def minhash_similarity(self, text1: str, text2: str, num_hashes: int = 100) -> float:
        def get_shingles(text, k=5):
            shingles = set()
            for i in range(len(text) - k + 1):
                shingles.add(text[i:i+k])
            return shingles
        
        shingles1 = get_shingles(text1)
        shingles2 = get_shingles(text2)
        
        if not shingles1 or not shingles2:
            return 0.0
        
        def minhash(shingles, seed):
            min_hash = float('inf')
            for shingle in shingles:
                h = hashlib.md5((str(seed) + shingle).encode()).hexdigest()
                hash_int = int(h, 16)
                if hash_int < min_hash:
                    min_hash = hash_int
            return min_hash
        
        matches = 0
        for seed in range(num_hashes):
            h1 = minhash(shingles1, seed)
            h2 = minhash(shingles2, seed)
            if h1 == h2:
                matches += 1
        
        return matches / num_hashes
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        preprocessed1 = self.preprocess_text(text1)
        preprocessed2 = self.preprocess_text(text2)
        
        if not preprocessed1 or not preprocessed2:
            return 0.0
        
        jaccard = self.jaccard_similarity(preprocessed1, preprocessed2)
        cosine = self.cosine_similarity(preprocessed1, preprocessed2)
        ngram = self.ngram_similarity(preprocessed1, preprocessed2, n=3)
        
        similarity = (jaccard * 0.3 + cosine * 0.4 + ngram * 0.3)
        
        return similarity
    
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
                logger.info(f"Similarity between {doc1['filename']} and {doc2['filename']}: {similarity:.4f}")
                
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
