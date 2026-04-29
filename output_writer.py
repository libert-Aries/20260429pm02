import os
import logging
import re
from datetime import datetime
from typing import List, Dict, Any

from config import Config

logger = logging.getLogger(__name__)


class OutputWriter:
    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or Config.OUTPUT_DIR
        self._ensure_output_dir()
    
    def _ensure_output_dir(self):
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            logger.info(f"Created output directory: {self.output_dir}")
    
    def _sanitize_filename(self, filename: str) -> str:
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        sanitized = sanitized.strip()
        if not sanitized:
            sanitized = "untitled"
        return sanitized[:100]
    
    def _generate_filename(self, summary: Dict[str, Any], index: int = 0) -> str:
        date_str = summary.get('summary_date', datetime.now().strftime(Config.DATE_FORMAT))
        topic = summary.get('topic', '未知主题')
        is_merged = summary.get('is_merged', False)
        
        base_name = self._sanitize_filename(topic)
        
        if is_merged:
            filename = f"{date_str}_{base_name}_合并总结.md"
        else:
            filename = f"{date_str}_{base_name}_总结.md"
        
        if index > 0:
            filename = f"{date_str}_{base_name}_总结_{index}.md"
        
        return filename
    
    def _format_markdown(self, summary: Dict[str, Any], index: int = 0) -> str:
        date_str = summary.get('summary_date', datetime.now().strftime(Config.DATE_FORMAT))
        topic = summary.get('topic', '未知主题')
        summary_text = summary.get('summary', '')
        filenames = summary.get('filenames', [])
        is_merged = summary.get('is_merged', False)
        document_count = summary.get('document_count', 1)
        original_length = summary.get('original_content_length', 0)
        summary_length = summary.get('summary_length', 0)
        
        markdown_lines = []
        
        markdown_lines.append(f"# {topic}")
        markdown_lines.append("")
        markdown_lines.append("## 基本信息")
        markdown_lines.append("")
        markdown_lines.append(f"- **日期**: {date_str}")
        markdown_lines.append(f"- **主题**: {topic}")
        
        if is_merged:
            markdown_lines.append(f"- **文档数量**: {document_count} 个")
            markdown_lines.append(f"- **源文件**:")
            for i, fname in enumerate(filenames, 1):
                markdown_lines.append(f"  {i}. {fname}")
        else:
            markdown_lines.append(f"- **源文件**: {filenames[0] if filenames else '未知'}")
        
        markdown_lines.append(f"- **原文长度**: {original_length} 字符")
        markdown_lines.append(f"- **摘要长度**: {summary_length} 字符")
        
        if original_length > 0:
            compression_rate = (1 - summary_length / original_length) * 100
            markdown_lines.append(f"- **压缩率**: {compression_rate:.1f}%")
        
        markdown_lines.append("")
        markdown_lines.append("---")
        markdown_lines.append("")
        
        markdown_lines.append("## 主要内容")
        markdown_lines.append("")
        markdown_lines.append(summary_text)
        markdown_lines.append("")
        
        markdown_lines.append("---")
        markdown_lines.append("")
        markdown_lines.append(f"*生成时间: {datetime.now().strftime(Config.DATETIME_FORMAT)}*")
        
        return "\n".join(markdown_lines)
    
    def write_summary(self, summary: Dict[str, Any], index: int = 0) -> str:
        if not summary:
            logger.warning("Empty summary, skipping output")
            return None
        
        filename = self._generate_filename(summary, index)
        file_path = os.path.join(self.output_dir, filename)
        
        counter = 1
        while os.path.exists(file_path):
            name, ext = os.path.splitext(filename)
            filename = f"{name}_{counter}{ext}"
            file_path = os.path.join(self.output_dir, filename)
            counter += 1
        
        markdown_content = self._format_markdown(summary, index)
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            logger.info(f"Successfully wrote summary to: {file_path}")
            return file_path
        
        except Exception as e:
            logger.error(f"Failed to write summary to {file_path}: {e}")
            return None
    
    def write_summaries(self, summaries: List[Dict[str, Any]]) -> List[str]:
        if not summaries:
            logger.warning("No summaries to write")
            return []
        
        output_files = []
        
        for i, summary in enumerate(summaries):
            file_path = self.write_summary(summary, i)
            if file_path:
                output_files.append(file_path)
        
        logger.info(f"Successfully wrote {len(output_files)} summary files")
        return output_files
