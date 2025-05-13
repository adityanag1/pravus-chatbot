import os
import shutil
import hashlib
import json
from typing import Dict, List, Optional, Union
from datetime import datetime

import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import PyPDFLoader
from langchain.schema import Document
from langchain.embeddings import HuggingFaceEmbeddings
import faiss

from config import (
    UPLOAD_FOLDER,
    VECTOR_DB_PATH,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_EMBEDDING_MODEL
)

class DocumentProcessor:
    """Handles PDF processing, chunking, and embedding."""
    
    def __init__(self):
        self.upload_dir = UPLOAD_FOLDER
        self.vector_db_dir = VECTOR_DB_PATH
        
        # Create directories if they don't exist
        os.makedirs(self.upload_dir, exist_ok=True)
        os.makedirs(self.vector_db_dir, exist_ok=True)
        
        # Initialize embedding model
        self.embeddings = HuggingFaceEmbeddings(model_name=DEFAULT_EMBEDDING_MODEL)
        
        # Load index if it exists
        self.index = self._load_index()
        self.documents = self._load_documents()
        self.metadata = self._load_metadata()
    
    def _load_index(self):
        """Load FAISS index if it exists, otherwise create a new one."""
        index_path = os.path.join(self.vector_db_dir, "manual_index.faiss")
        
        if os.path.exists(index_path):
            return faiss.read_index(index_path)
        
        # Create a new empty index with 768 dimensions (matches the embedding model)
        dimension = 768
        index = faiss.IndexFlatL2(dimension)
        return index
    
    def _load_documents(self) -> List[Document]:
        """Load document chunks if they exist."""
        doc_path = os.path.join(self.vector_db_dir, "documents.json")
        
        if os.path.exists(doc_path):
            with open(doc_path, 'r', encoding='utf-8') as f:
                docs_data = json.load(f)
                
            return [
                Document(
                    page_content=doc['page_content'],
                    metadata=doc['metadata']
                )
                for doc in docs_data
            ]
        
        return []
    
    def _load_metadata(self) -> Dict:
        """Load manual metadata if it exists."""
        meta_path = os.path.join(self.vector_db_dir, "metadata.json")
        
        if os.path.exists(meta_path):
            with open(meta_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return {}
    
    def _save_index(self):
        """Save the FAISS index to disk."""
        index_path = os.path.join(self.vector_db_dir, "manual_index.faiss")
        faiss.write_index(self.index, index_path)
    
    def _save_documents(self):
        """Save document chunks to disk."""
        doc_path = os.path.join(self.vector_db_dir, "documents.json")
        
        docs_data = [
            {
                'page_content': doc.page_content,
                'metadata': doc.metadata
            }
            for doc in self.documents
        ]
        
        with open(doc_path, 'w', encoding='utf-8') as f:
            json.dump(docs_data, f, ensure_ascii=False, indent=2)
    
    def _save_metadata(self):
        """Save manual metadata to disk."""
        meta_path = os.path.join(self.vector_db_dir, "metadata.json")
        
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)
    
    def process_pdf(self, file_path: str, metadata: Dict) -> str:
        """
        Process a PDF file: extract text, chunk it, embed it, and add to vector store.
        
        Args:
            file_path: Path to the PDF file
            metadata: Dictionary with metadata about the manual
            
        Returns:
            file_id: Unique ID for the processed file
        """
        # Generate a unique file ID based on content and timestamp
        file_id = self._generate_file_id(file_path)
        
        # Save PDF to uploads directory
        filename = os.path.basename(file_path)
        new_path = os.path.join(self.upload_dir, f"{file_id}_{filename}")
        shutil.copy2(file_path, new_path)
        
        # Extract text from PDF
        loader = PyPDFLoader(file_path)
        pages = loader.load()
        
        # Add page numbers to metadata
        for i, page in enumerate(pages):
            page.metadata.update(metadata)
            page.metadata['page'] = i + 1
            page.metadata['file_id'] = file_id
            page.metadata['filename'] = filename
            page.metadata['timestamp'] = datetime.now().isoformat()
        
        # Chunk documents
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=DEFAULT_CHUNK_SIZE,
            chunk_overlap=DEFAULT_CHUNK_OVERLAP
        )
        chunks = text_splitter.split_documents(pages)
        
        # Create embeddings and add to index
        for chunk in chunks:
            embedding = self.embeddings.embed_query(chunk.page_content)
            self.index.add(np.array([embedding], dtype=np.float32))
            
            # Add to documents list
            self.documents.append(chunk)
        
        # Update metadata store
        self.metadata[file_id] = {
            **metadata,
            'filename': filename,
            'path': new_path,
            'timestamp': datetime.now().isoformat(),
            'num_pages': len(pages),
            'num_chunks': len(chunks)
        }
        
        # Save everything to disk
        self._save_index()
        self._save_documents()
        self._save_metadata()
        
        return file_id
    
    def delete_document(self, file_id: str) -> bool:
        """
        Delete a document and its embeddings from the system.
        
        This is a simplified implementation. In a production system,
        you'd need to track which embeddings belong to which file
        to selectively remove them from the index. Here we just rebuild
        the entire index.
        
        Args:
            file_id: Unique ID of the file to delete
            
        Returns:
            success: Whether the deletion was successful
        """
        if file_id not in self.metadata:
            return False
        
        # Get file path and delete it
        file_path = self.metadata[file_id]['path']
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Remove from metadata
        del self.metadata[file_id]
        
        # Filter out documents for this file
        self.documents = [
            doc for doc in self.documents
            if doc.metadata.get('file_id') != file_id
        ]
        
        # Rebuild the index (simplified approach)
        dimension = 768
        self.index = faiss.IndexFlatL2(dimension)
        
        for doc in self.documents:
            embedding = self.embeddings.embed_query(doc.page_content)
            self.index.add(np.array([embedding], dtype=np.float32))
        
        # Save changes
        self._save_index()
        self._save_documents()
        self._save_metadata()
        
        return True
    
    def similarity_search(
        self, 
        query: str, 
        brand: Optional[str] = None,
        model: Optional[str] = None,
        k: int = DEFAULT_CHUNK_SIZE
    ) -> List[Document]:
        """
        Search for similar documents to the query.
        
        Args:
            query: The search query
            brand: Optional filter for specific brand
            model: Optional filter for specific model
            k: Number of results to return
            
        Returns:
            docs: List of Documents similar to the query
        """
        # Embed the query
        query_embedding = self.embeddings.embed_query(query)
        
        # Search the index
        D, I = self.index.search(
            np.array([query_embedding], dtype=np.float32), 
            k=min(k * 2, len(self.documents))  # Get more results than needed for filtering
        )
        
        # Get the documents for the indices
        docs = [self.documents[i] for i in I[0] if i < len(self.documents)]
        
        # Filter by brand and model if provided
        if brand or model:
            filtered_docs = []
            for doc in docs:
                if brand and doc.metadata.get('brand') != brand:
                    continue
                if model and doc.metadata.get('model') != model:
                    continue
                filtered_docs.append(doc)
            docs = filtered_docs
        
        # Return the top k results
        return docs[:k]
    
    def get_all_manuals(self) -> List[Dict]:
        """Get metadata for all manuals in the system."""
        return [
            {
                'file_id': file_id,
                'filename': data['filename'],
                'brand': data.get('brand', 'Unknown'),
                'model': data.get('model', 'Unknown'),
                'timestamp': data['timestamp']
            }
            for file_id, data in self.metadata.items()
        ]
    
    def _generate_file_id(self, file_path: str) -> str:
        """Generate a unique ID for a file based on content and timestamp."""
        # Read the first 8KB of the file for the hash
        with open(file_path, 'rb') as f:
            content = f.read(8 * 1024)
        
        # Create a hash based on content and current time
        time_component = str(datetime.now().timestamp()).encode()
        return hashlib.md5(content + time_component).hexdigest() 