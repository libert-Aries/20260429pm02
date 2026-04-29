import re
import logging
from typing import List, Dict, Any, Tuple
from collections import defaultdict
from datetime import datetime

from config import Config

logger = logging.getLogger(__name__)


class ContentSummarizer:
    def __init__(self, max_length: int = None, min_length: int = None):
        self.max_length = max_length or Config.SUMMARY_MAX_LENGTH
        self.min_length = min_length or Config.SUMMARY_MIN_LENGTH
        self.stopwords = self._get_chinese_stopwords()
        self._jieba_available = self._check_jieba()
    
    def _check_jieba(self) -> bool:
        try:
            import jieba
            return True
        except ImportError:
            logger.warning("jieba library not installed. Using simple tokenization.")
            return False
    
    def _get_chinese_stopwords(self) -> set:
        return {
            '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
            '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看',
            '好', '自己', '这', '那', '她', '他', '它', '们', '这个', '那个', '什么',
            '怎么', '为什么', '哪', '哪里', '谁', '多少', '几', '多', '少', '来', '下来',
            '起来', '出去', '进来', '回去', '过来', '起来', '能', '会', '可以', '应该',
            '必须', '一定', '可能', '也许', '大概', '或者', '还是', '如果', '因为',
            '所以', '但是', '然而', '而且', '并且', '或者', '以及', '等', '等等',
            '的话', '时候', '时间', '今天', '明天', '昨天', '现在', '以后', '之前',
            '这里', '那里', '这样', '那样', '这么', '那么', '如何', '比如', '例如',
            '关于', '对于', '由于', '根据', '通过', '作为', '进行', '开始', '结束',
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'must', 'can', 'need', 'dare', 'ought',
            'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from',
            'as', 'into', 'through', 'during', 'before', 'after', 'above', 'below',
            'between', 'under', 'again', 'further', 'then', 'once', 'here',
            'there', 'when', 'where', 'why', 'how', 'all', 'each', 'few', 'more',
            'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own',
            'same', 'so', 'than', 'too', 'very', 's', 't', 'just', 'don', 'now'
        }
    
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
        return text.strip()
    
    def split_sentences(self, text: str) -> List[str]:
        sentence_endings = r'[。！？.!?]+'
        sentences = re.split(sentence_endings, text)
        sentences = [s.strip() for s in sentences if s.strip()]
        return sentences
    
    def split_words(self, text: str) -> List[str]:
        words = self.tokenize(text)
        
        filtered_words = []
        for word in words:
            word_lower = word.lower()
            if word_lower not in self.stopwords:
                if len(word) >= 2:
                    filtered_words.append(word)
                elif re.match(r'[a-zA-Z]+', word) and len(word) > 1:
                    filtered_words.append(word_lower)
        
        if not filtered_words:
            for word in words:
                word_lower = word.lower()
                if word_lower not in self.stopwords and word.strip():
                    filtered_words.append(word)
        
        return filtered_words
    
    def calculate_word_frequency(self, text: str) -> Dict[str, float]:
        words = self.split_words(text)
        freq = defaultdict(int)
        
        for word in words:
            freq[word] += 1
        
        if not freq:
            return {}
        
        max_freq = max(freq.values())
        normalized_freq = {word: count / max_freq for word, count in freq.items()}
        
        return normalized_freq
    
    def score_sentences(self, sentences: List[str], word_freq: Dict[str, float]) -> List[Tuple[int, float]]:
        sentence_scores = []
        
        for i, sentence in enumerate(sentences):
            if not sentence.strip():
                sentence_scores.append((i, 0.0))
                continue
            
            words = self.split_words(sentence)
            if not words:
                sentence_scores.append((i, 0.0))
                continue
            
            score = 0.0
            significant_words = 0
            
            for word in words:
                if word in word_freq:
                    word_score = word_freq[word]
                    if len(word) >= 2:
                        word_score *= 1.5
                    score += word_score
                    significant_words += 1
            
            if significant_words > 0:
                score = score / significant_words
            
            if len(sentence) > 20:
                score *= 1.2
            
            if i < 3:
                score *= 1.1
            
            sentence_scores.append((i, score))
        
        return sentence_scores
    
    def extract_summary(self, text: str) -> str:
        if not text or not text.strip():
            return ""
        
        sentences = self.split_sentences(text)
        if not sentences:
            return text[:self.max_length]
        
        word_freq = self.calculate_word_frequency(text)
        sentence_scores = self.score_sentences(sentences, word_freq)
        
        sentence_scores.sort(key=lambda x: x[1], reverse=True)
        
        top_sentences = []
        current_length = 0
        selected_indices = set()
        
        for idx, score in sentence_scores:
            if score <= 0:
                continue
            
            sentence = sentences[idx]
            if len(sentence) < 5:
                continue
            
            if current_length + len(sentence) <= self.max_length or len(top_sentences) == 0:
                top_sentences.append((idx, sentence))
                selected_indices.add(idx)
                current_length += len(sentence)
                
                if current_length >= self.min_length and len(top_sentences) >= 2:
                    break
        
        top_sentences.sort(key=lambda x: x[0])
        
        summary = "。".join([s[1] for s in top_sentences]) + "。"
        
        if not summary.strip():
            summary = text[:self.max_length]
        
        return summary
    
    def extract_topic(self, text: str, max_keywords: int = 3) -> str:
        if not text or not text.strip():
            return "未知主题"
        
        word_freq = self.calculate_word_frequency(text)
        if not word_freq:
            return "未知主题"
        
        def is_chinese_word(word):
            return bool(re.search(r'[\u4e00-\u9fff]', word))
        
        def word_score(word, freq):
            score = freq
            if len(word) >= 2:
                score *= 2
            if is_chinese_word(word):
                score *= 1.5
            return score
        
        sorted_words = sorted(word_freq.items(), key=lambda x: word_score(x[0], x[1]), reverse=True)
        
        chinese_words = []
        english_words = []
        other_words = []
        
        for word, freq in sorted_words:
            if len(word) >= 2:
                if is_chinese_word(word):
                    chinese_words.append((word, freq))
                elif re.match(r'[a-zA-Z]+', word):
                    english_words.append((word, freq))
                else:
                    other_words.append((word, freq))
        
        keywords = []
        
        for word, freq in chinese_words[:max_keywords]:
            keywords.append(word)
        
        remaining = max_keywords - len(keywords)
        if remaining > 0:
            for word, freq in english_words[:remaining]:
                keywords.append(word)
        
        remaining = max_keywords - len(keywords)
        if remaining > 0:
            for word, freq in other_words[:remaining]:
                keywords.append(word)
        
        if not keywords:
            for word, freq in sorted_words[:max_keywords]:
                keywords.append(word)
        
        if not keywords:
            return "未知主题"
        
        return "".join(keywords[:max_keywords])
    
    def summarize_document(self, document: Dict[str, Any]) -> Dict[str, Any]:
        if not document or not document.get('content'):
            return None
        
        content = document['content']
        filename = document.get('filename', 'unknown')
        
        topic = self.extract_topic(content)
        summary = self.extract_summary(content)
        
        result = {
            'filename': filename,
            'topic': topic,
            'summary': summary,
            'original_content_length': len(content),
            'summary_length': len(summary),
            'is_merged': document.get('is_merged', False),
            'document_count': document.get('document_count', 1),
            'filenames': document.get('filenames', [filename]),
            'summary_date': datetime.now().strftime(Config.DATE_FORMAT)
        }
        
        logger.info(f"Successfully summarized document: {filename}")
        logger.debug(f"Topic: {topic}, Summary length: {len(summary)}")
        
        return result
