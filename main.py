import os
import sys
import logging
import signal
import argparse
from datetime import datetime
from typing import List, Dict, Any

from config import Config
from document_reader import DocumentReader
from similarity_detector import SimilarityDetector
from content_summarizer import ContentSummarizer
from output_writer import OutputWriter
from scheduler import TaskScheduler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('document_summarizer.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


class DocumentSummarizerApp:
    def __init__(self):
        self.config = Config()
        self.document_reader = DocumentReader()
        self.similarity_detector = SimilarityDetector()
        self.content_summarizer = ContentSummarizer()
        self.output_writer = OutputWriter()
        self.scheduler = TaskScheduler()
        self._running = False
    
    def _setup_signal_handlers(self):
        def signal_handler(sig, frame):
            logger.info('Received shutdown signal. Stopping...')
            self._running = False
            if self.scheduler.is_running():
                self.scheduler.stop()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def process_documents(self) -> List[str]:
        logger.info("=" * 60)
        logger.info("Starting document processing...")
        logger.info(f"Processing time: {datetime.now().strftime(Config.DATETIME_FORMAT)}")
        logger.info("=" * 60)
        
        try:
            logger.info("Step 1: Reading documents from input directory...")
            documents = self.document_reader.read_all_documents()
            
            if not documents:
                logger.warning("No documents found in input directory.")
                return []
            
            logger.info(f"Successfully read {len(documents)} documents.")
            
            logger.info("\nStep 2: Grouping similar documents...")
            groups = self.similarity_detector.group_documents(documents)
            
            logger.info(f"Created {len(groups)} document groups.")
            
            logger.info("\nStep 3: Merging similar documents and generating summaries...")
            summaries = []
            
            for i, group in enumerate(groups, 1):
                logger.info(f"\nProcessing group {i}/{len(groups)}...")
                
                merged_doc = self.similarity_detector.merge_documents(group)
                if merged_doc is None:
                    logger.warning(f"Failed to merge documents in group {i}")
                    continue
                
                summary = self.content_summarizer.summarize_document(merged_doc)
                if summary:
                    summaries.append(summary)
                    if summary.get('is_merged', False):
                        logger.info(f"Generated merged summary for {summary['document_count']} documents")
                    else:
                        logger.info(f"Generated summary for: {summary['filename']}")
            
            if not summaries:
                logger.warning("No summaries were generated.")
                return []
            
            logger.info(f"\nStep 4: Writing {len(summaries)} summaries to output files...")
            output_files = self.output_writer.write_summaries(summaries)
            
            logger.info("\n" + "=" * 60)
            logger.info("Document processing completed successfully!")
            logger.info(f"Total documents processed: {len(documents)}")
            logger.info(f"Total groups created: {len(groups)}")
            logger.info(f"Total summaries generated: {len(summaries)}")
            logger.info(f"Output files created: {len(output_files)}")
            logger.info("=" * 60)
            
            return output_files
        
        except Exception as e:
            logger.error(f"Error during document processing: {e}", exc_info=True)
            return []
    
    def run_once(self):
        logger.info("Running in one-time execution mode...")
        self.config.ensure_directories()
        return self.process_documents()
    
    def run_scheduled(self, schedule_time: str = None):
        logger.info("Running in scheduled mode...")
        self.config.ensure_directories()
        self._setup_signal_handlers()
        
        schedule_time = schedule_time or Config.SCHEDULE_TIME
        
        logger.info(f"Scheduling daily task at {schedule_time}")
        
        self.scheduler.schedule_daily_task(self.process_documents, schedule_time)
        self.scheduler.start()
        
        self._running = True
        try:
            while self._running:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt. Stopping scheduler...")
            self.scheduler.stop()


def main():
    parser = argparse.ArgumentParser(
        description='Document Summarizer - Automatically read, summarize, and analyze documents',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python main.py                    Run once immediately
  python main.py --schedule         Run in scheduled mode (daily at 08:00)
  python main.py --schedule 09:00   Run in scheduled mode (daily at 09:00)
  python main.py --help             Show this help message
        '''
    )
    
    parser.add_argument(
        '--schedule',
        nargs='?',
        const=Config.SCHEDULE_TIME,
        metavar='TIME',
        help='Run in scheduled mode. Optionally specify time in HH:MM format (default: 08:00)'
    )
    
    parser.add_argument(
        '--input',
        type=str,
        default=None,
        help='Specify custom input directory (default: ./input)'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Specify custom output directory (default: ./output)'
    )
    
    parser.add_argument(
        '--threshold',
        type=float,
        default=None,
        help='Specify similarity threshold (0.0-1.0, default: 0.7)'
    )
    
    args = parser.parse_args()
    
    if args.input:
        Config.INPUT_DIR = args.input
    
    if args.output:
        Config.OUTPUT_DIR = args.output
    
    if args.threshold is not None:
        if 0.0 <= args.threshold <= 1.0:
            Config.SIMILARITY_THRESHOLD = args.threshold
        else:
            logger.warning("Threshold must be between 0.0 and 1.0. Using default value.")
    
    app = DocumentSummarizerApp()
    
    if args.schedule:
        app.run_scheduled(args.schedule)
    else:
        app.run_once()


if __name__ == '__main__':
    main()
