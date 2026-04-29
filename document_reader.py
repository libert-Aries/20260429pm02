import os
import logging
from typing import List, Dict, Any
from abc import ABC, abstractmethod

from config import Config

logger = logging.getLogger(__name__)


class BaseDocumentReader(ABC):
    @abstractmethod
    def read(self, file_path: str) -> str:
        pass


class TxtReader(BaseDocumentReader):
    def read(self, file_path: str) -> str:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='gbk') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading txt file {file_path}: {e}")
            return ""


class MdReader(TxtReader):
    pass


class DocxReader(BaseDocumentReader):
    def read(self, file_path: str) -> str:
        try:
            from docx import Document
            doc = Document(file_path)
            return "\n".join([paragraph.text for paragraph in doc.paragraphs])
        except ImportError:
            logger.error("python-docx library not installed. Cannot read docx files.")
            return ""
        except Exception as e:
            logger.error(f"Error reading docx file {file_path}: {e}")
            return ""


class PdfReader(BaseDocumentReader):
    def read(self, file_path: str) -> str:
        try:
            import pdfplumber
            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text
        except ImportError:
            logger.error("pdfplumber library not installed. Cannot read pdf files.")
            return ""
        except Exception as e:
            logger.error(f"Error reading pdf file {file_path}: {e}")
            return ""


class DocumentReader:
    def __init__(self):
        self.readers: Dict[str, BaseDocumentReader] = {
            '.txt': TxtReader(),
            '.md': MdReader(),
            '.docx': DocxReader(),
            '.pdf': PdfReader(),
        }
    
    def read_document(self, file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        reader = self.readers.get(ext)
        
        if not reader:
            logger.warning(f"Unsupported file format: {ext}")
            return ""
        
        return reader.read(file_path)
    
    def read_all_documents(self, input_dir: str = None) -> List[Dict[str, Any]]:
        input_dir = input_dir or Config.INPUT_DIR
        documents = []
        
        if not os.path.exists(input_dir):
            logger.warning(f"Input directory does not exist: {input_dir}")
            return documents
        
        for filename in os.listdir(input_dir):
            file_path = os.path.join(input_dir, filename)
            if os.path.isfile(file_path):
                ext = os.path.splitext(filename)[1].lower()
                if ext in Config.SUPPORTED_EXTENSIONS:
                    content = self.read_document(file_path)
                    if content.strip():
                        documents.append({
                            'filename': filename,
                            'file_path': file_path,
                            'content': content,
                            'extension': ext
                        })
                        logger.info(f"Successfully read document: {filename}")
                    else:
                        logger.warning(f"Empty content or failed to read: {filename}")
        
        return documents
