"""
Content Processor Module
Processes crawled website content and prepares it for AI training.
"""

from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
import os


class ContentProcessor:
    """Processes and chunks website content for AI training."""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the content processor.
        
        Args:
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def process_crawled_data(self, crawled_data: List[Dict[str, str]]) -> List[Document]:
        """
        Process crawled website data into documents.
        
        Args:
            crawled_data: List of crawled page data
            
        Returns:
            List of processed documents
        """
        documents = []
        
        for page in crawled_data:
            # Combine title, description, and content
            full_content = f"{page['title']}\n\n{page['description']}\n\n{page['content']}"
            
            # Add product information if available
            if page.get('product_info'):
                product_info = page['product_info']
                product_text = self._format_product_info(product_info)
                full_content = f"{full_content}\n\n{product_text}"
            
            # Create document with metadata
            doc = Document(
                page_content=full_content,
                metadata={
                    'url': page['url'],
                    'title': page['title'],
                    'source': 'website_crawl'
                }
            )
            documents.append(doc)
        
        print(f"Created {len(documents)} documents from crawled data")
        return documents
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into smaller chunks.
        
        Args:
            documents: List of documents to chunk
            
        Returns:
            List of chunked documents
        """
        chunked_docs = self.text_splitter.split_documents(documents)
        print(f"Split into {len(chunked_docs)} chunks")
        return chunked_docs
    
    def _format_product_info(self, product_info: Dict[str, str]) -> str:
        """Format product information as text."""
        parts = []
        
        if 'platform' in product_info:
            parts.append(f"Platform: {product_info['platform']}")
        
        if 'product_title' in product_info:
            parts.append(f"Product: {product_info['product_title']}")
        
        if 'price' in product_info:
            parts.append(f"Price: {product_info['price']}")
        
        if 'product_description' in product_info:
            parts.append(f"Description: {product_info['product_description']}")
        
        return "\n".join(parts)
    
    def create_vector_store(
        self,
        documents: List[Document],
        embeddings,
        persist_directory: str = "./data/chroma_db"
    ) -> Chroma:
        """
        Create a vector store from documents.
        
        Args:
            documents: List of documents
            embeddings: Embedding model to use
            persist_directory: Directory to persist the vector store
            
        Returns:
            Chroma vector store
        """
        os.makedirs(persist_directory, exist_ok=True)
        
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            persist_directory=persist_directory
        )
        
        print(f"Created vector store with {len(documents)} documents")
        return vectorstore
