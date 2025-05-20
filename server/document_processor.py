import os
import shutil
import hashlib
import json
import pickle
from typing import Dict, List, Optional, Union
from datetime import datetime

import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import PyPDFLoader, TextLoader
from langchain.schema import Document
from sklearn.feature_extraction.text import TfidfVectorizer
import faiss

from config import (
    UPLOAD_FOLDER,
    VECTOR_DB_PATH,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_CHUNK_OVERLAP
)

class SimpleEmbeddings:
    """A simple embedding class using TF-IDF from scikit-learn."""
    
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            max_features=768,  # Match FAISS dimension
            stop_words='english'
        )
        self.fitted = False
        self.documents = []
    
    def fit(self, texts):
        """Fit the vectorizer on texts."""
        # Ensure we have texts to fit on
        if not texts or len(texts) == 0:
            # Create a fallback text if none exists
            texts = ["dummy document for initialization"]
        
        try:
            self.vectorizer.fit(texts)
            self.fitted = True
            print(f"Successfully fitted vectorizer on {len(texts)} texts")
        except Exception as e:
            print(f"Error fitting vectorizer: {str(e)}")
            raise
    
    def embed_documents(self, texts):
        """Convert documents to vector embeddings."""
        if not texts or len(texts) == 0:
            print("Warning: No texts to embed")
            # Return a zero vector
            return np.zeros((1, 768), dtype=np.float32)
            
        if not self.fitted:
            print("Fitting vectorizer on input texts")
            self.fit(texts)
        
        # Store documents for future embedding
        self.documents.extend(texts)
        
        try:
            # Get TF-IDF vectors and convert to dense numpy array
            vectors = self.vectorizer.transform(texts).toarray()
            
            # Safety check for empty vectors
            if vectors.shape[1] < 768:
                print(f"Warning: Vectors have incorrect shape {vectors.shape}, padding to 768")
                padded = np.zeros((vectors.shape[0], 768), dtype=np.float32)
                padded[:, :vectors.shape[1]] = vectors
                vectors = padded
                
            # Normalize vectors to unit length (cosine similarity)
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms[norms == 0] = 1  # Avoid division by zero
            normalized_vectors = vectors / norms
            
            return normalized_vectors
        except Exception as e:
            print(f"Error creating embeddings: {str(e)}")
            raise
    
    def embed_query(self, text):
        """Convert query to vector embedding."""
        if not text:
            print("Warning: Empty query text")
            return np.zeros(768, dtype=np.float32)
            
        if not self.fitted:
            # If not fitted yet, fit on the query (not ideal but needed as fallback)
            if not self.documents:
                print("Warning: No documents found for embedding, using query as training")
                self.fit([text])
            else:
                print(f"Fitting vectorizer on {len(self.documents)} stored documents")
                self.fit(self.documents)
        
        try:
            # Get TF-IDF vector for query and convert to dense numpy array
            vector = self.vectorizer.transform([text]).toarray()[0]
            
            # Safety check for vector size
            if len(vector) < 768:
                print(f"Warning: Vector has incorrect length {len(vector)}, padding to 768")
                padded = np.zeros(768, dtype=np.float32)
                padded[:len(vector)] = vector
                vector = padded
                
            # Normalize vector to unit length
            norm = np.linalg.norm(vector)
            if norm == 0:
                return vector  # Return zero vector if norm is zero
            return vector / norm
        except Exception as e:
            print(f"Error embedding query: {str(e)}")
            # Fall back to a zero vector
            return np.zeros(768, dtype=np.float32)

class DocumentProcessor:
    """Handles PDF processing, chunking, and embedding."""
    
    def __init__(self):
        self.upload_dir = UPLOAD_FOLDER
        self.vector_db_dir = VECTOR_DB_PATH
        
        # Create directories if they don't exist
        os.makedirs(self.upload_dir, exist_ok=True)
        os.makedirs(self.vector_db_dir, exist_ok=True)
        
        print("Initializing DocumentProcessor...")
        
        # Initialize embedding model with simple TF-IDF embeddings
        self.embeddings = SimpleEmbeddings()
        
        # Load index if it exists, or create a new one
        print("Loading FAISS index...")
        self.index = self._load_index()
        if self.index is None:
            print("Creating new FAISS index...")
            self.index = faiss.IndexFlatL2(768)  # Initialize with correct dimensions
        
        # Load documents and metadata
        print("Loading documents and metadata...")
        self.documents = self._load_documents() or []
        self.metadata = self._load_metadata() or {}
        
        # Only fit embeddings if we have actual documents
        if self.documents:
            print(f"Fitting embeddings on {len(self.documents)} existing documents")
            texts = [doc.page_content for doc in self.documents]
            try:
                self.embeddings.fit(texts)
                self._save_embeddings()
            except Exception as e:
                print(f"Warning: Failed to fit embeddings on existing documents: {str(e)}")
                self.embeddings = SimpleEmbeddings()
        
        print(f"DocumentProcessor initialization complete with {len(self.documents)} documents.")
    
    def _load_index(self):
        """Load FAISS index if it exists, otherwise create a new one."""
        index_path = os.path.join(self.vector_db_dir, "manual_index.faiss")
        
        if os.path.exists(index_path):
            return faiss.read_index(index_path)
        
        # Create a new empty index with 768 dimensions
        dimension = 768
        index = faiss.IndexFlatL2(dimension)
        return index
    
    def _save_embeddings(self):
        """Save the fitted vectorizer to disk."""
        try:
            model_path = os.path.join(self.vector_db_dir, "vectorizer.pkl")
            with open(model_path, 'wb') as f:
                pickle.dump(self.embeddings.vectorizer, f)
            print(f"Successfully saved vectorizer to {model_path}")
        except Exception as e:
            print(f"Error saving vectorizer: {str(e)}")
            # Don't raise the exception as this is not critical
    
    def _load_embeddings(self):
        """Load the fitted vectorizer from disk if it exists."""
        model_path = os.path.join(self.vector_db_dir, "vectorizer.pkl")
        try:
            if os.path.exists(model_path):
                with open(model_path, 'rb') as f:
                    self.embeddings.vectorizer = pickle.load(f)
                self.embeddings.fitted = True
                print(f"Successfully loaded vectorizer from {model_path}")
            else:
                print("No saved vectorizer found, will create a new one")
        except Exception as e:
            print(f"Error loading vectorizer: {str(e)}")
            # Don't raise the exception, just continue with a new vectorizer
    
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
    
    def _save_state(self):
        """Save all state to disk: embeddings, index, documents, and metadata."""
        print("Saving all state to disk...")
        self._save_embeddings()
        self._save_index()
        self._save_documents()
        self._save_metadata()
        print("All state saved successfully")
    
    def process_pdf(self, file_path: str, metadata: Dict) -> str:
        """Process a PDF file and add it to the vector store."""
        try:
            # Generate a unique file ID
            file_id = self._generate_file_id(file_path)
            
            # Load and process the PDF
            loader = PyPDFLoader(file_path)
            pages = loader.load()
            
            if not pages:
                raise ValueError("No content found in PDF")
            
            # Split into chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=DEFAULT_CHUNK_SIZE,
                chunk_overlap=DEFAULT_CHUNK_OVERLAP
            )
            
            # Process each page and maintain metadata
            all_chunks = []
            for i, page in enumerate(pages):
                chunks = text_splitter.split_documents([page])
                for chunk in chunks:
                    # Update chunk metadata
                    chunk.metadata.update({
                        'file_id': file_id,
                        'page': i + 1,
                        'filename': os.path.basename(file_path),
                        'brand': metadata.get('brand', 'Unknown'),
                        'model': metadata.get('model', 'Unknown'),
                        'timestamp': datetime.now().isoformat()
                    })
                    all_chunks.append(chunk)
            
            # Get embeddings for all chunks at once
            texts = [chunk.page_content for chunk in all_chunks]
            embeddings = self.embeddings.embed_documents(texts)
            
            # Add to FAISS index
            self.index.add(np.array(embeddings).astype('float32'))
            
            # Update documents and metadata
            start_idx = len(self.documents)
            self.documents.extend(all_chunks)
            
            # Store metadata
            self.metadata[file_id] = {
                'filename': os.path.basename(file_path),
                'brand': metadata.get('brand', 'Unknown'),
                'model': metadata.get('model', 'Unknown'),
                'timestamp': datetime.now().isoformat(),
                'num_pages': len(pages),
                'num_chunks': len(all_chunks),
                'start_idx': start_idx,
                'end_idx': start_idx + len(all_chunks)
            }
            
            # Save state
            self._save_state()
            
            return file_id
            
        except Exception as e:
            print(f"Error processing PDF: {str(e)}")
            raise
    
    def delete_document(self, file_id: str) -> bool:
        """
        Completely delete a document and its associated data from the system.
        
        Args:
            file_id: Unique ID of the file to delete
            
        Returns:
            success: Whether the deletion was successful
        """
        if file_id not in self.metadata:
            return False
        
        try:
            # Get document indices for this file
            start_idx = self.metadata[file_id]['start_idx']
            end_idx = self.metadata[file_id]['end_idx']
            num_chunks = end_idx - start_idx
            
            # Remove documents from the list
            self.documents = self.documents[:start_idx] + self.documents[end_idx:]
            
            # Update metadata indices for all files that come after this one
            for meta in self.metadata.values():
                if meta['start_idx'] > start_idx:
                    meta['start_idx'] -= num_chunks
                    meta['end_idx'] -= num_chunks
            
            # Remove from metadata
            del self.metadata[file_id]
            
            # Rebuild FAISS index
            print("Rebuilding FAISS index...")
            self.index = faiss.IndexFlatL2(768)  # Create new empty index
            
            if self.documents:  # Only rebuild if we have documents
                # Get embeddings for all remaining documents
                texts = [doc.page_content for doc in self.documents]
                try:
                    # Refit the vectorizer on remaining documents
                    self.embeddings = SimpleEmbeddings()
                    embeddings = self.embeddings.embed_documents(texts)
                    
                    # Add to new index
                    self.index.add(np.array(embeddings).astype('float32'))
                except Exception as e:
                    print(f"Error rebuilding embeddings: {str(e)}")
                    raise
            
            # Save updated state
            self._save_state()
            
            print(f"Successfully deleted document {file_id} and rebuilt index")
            return True
            
        except Exception as e:
            print(f"Error deleting document: {str(e)}")
            return False
    
    def get_all_manuals(self) -> List[Dict]:
        """Get metadata for all non-deleted manuals in the system."""
        return [
            {
                'file_id': file_id,
                'filename': data['filename'],
                'brand': data.get('brand', 'Unknown'),
                'model': data.get('model', 'Unknown'),
                'timestamp': data['timestamp']
            }
            for file_id, data in self.metadata.items()
            if not data.get('is_deleted', False)  # Only return non-deleted files
        ]
    
    def similarity_search(
        self, 
        query: str, 
        brand: Optional[str] = None,
        model: Optional[str] = None,
        k: int = 4,
        include_deleted: bool = False
    ) -> List[Document]:
        """
        Search for similar documents to the query.
        
        Args:
            query: The search query
            brand: Optional filter for specific brand
            model: Optional filter for specific model
            k: Number of results to return
            include_deleted: Whether to include documents marked as deleted
            
        Returns:
            docs: List of Documents similar to the query
        """
        if not self.documents:
            return []
            
        # Embed the query
        query_embedding = self.embeddings.embed_query(query)
        
        # Search the index - get more results for filtering and grouping
        search_k = min(k * 8, len(self.documents))  # Increase search scope significantly
        D, I = self.index.search(
            np.array([query_embedding], dtype=np.float32), 
            k=search_k
        )
        
        # Create a mapping of document indices to their distances
        distance_map = {idx: dist for idx, dist in zip(I[0], D[0])}
        
        # Get the documents for the indices and track their original indices
        docs_with_scores = []
        for i, doc_idx in enumerate(I[0]):
            if doc_idx < len(self.documents):
                docs_with_scores.append((self.documents[doc_idx], D[0][i]))
        
        # Group documents by manual
        manual_groups = {}
        for doc, score in docs_with_scores:
            file_id = doc.metadata.get('file_id')
            
            # Skip deleted documents unless explicitly included
            if not include_deleted and file_id and self.metadata.get(file_id, {}).get('is_deleted', False):
                continue
                
            # Apply brand/model filters if provided
            if brand and doc.metadata.get('brand') != brand:
                continue
            if model and doc.metadata.get('model') != model:
                continue
            
            manual_key = f"{doc.metadata.get('brand', 'Unknown')} {doc.metadata.get('model', 'Unknown')}"
            if manual_key not in manual_groups:
                manual_groups[manual_key] = []
            manual_groups[manual_key].append((doc, score))
        
        # Sort documents within each manual group by relevance score
        for group in manual_groups.values():
            group.sort(key=lambda x: x[1])  # Sort by distance score
        
        # Select top documents from each manual group
        result_docs = []
        if manual_groups:
            docs_per_manual = max(2, k // len(manual_groups))
            
            for group in manual_groups.values():
                result_docs.extend([doc for doc, _ in group[:docs_per_manual]])
                
                if len(result_docs) >= k:
                    break
        
        # Return the top k results
        return result_docs[:k]
    
    def _generate_file_id(self, file_path: str) -> str:
        """Generate a unique ID for a file based on content and timestamp."""
        # Read the first 8KB of the file for the hash
        with open(file_path, 'rb') as f:
            content = f.read(8 * 1024)
        
        # Create a hash based on content and current time
        time_component = str(datetime.now().timestamp()).encode()
        return hashlib.md5(content + time_component).hexdigest()
    
    def is_db_empty(self) -> bool:
        """Check if the vector database is completely empty."""
        return (
            len(self.documents) == 0 and
            len(self.metadata) == 0 and
            self.index.ntotal == 0
        )
    
    def clear_database(self) -> bool:
        """
        Clear all data from the vector database and associated storage.
        
        Returns:
            success: Whether the clearing operation was successful
        """
        try:
            print("Clearing vector database...")
            
            # Clear in-memory data
            self.documents = []
            self.metadata = {}
            self.index = faiss.IndexFlatL2(768)  # New empty index
            self.embeddings = SimpleEmbeddings()  # Reset embeddings
            
            # Clear files from disk
            vector_db_files = [
                "manual_index.faiss",
                "vectorizer.pkl",
                "documents.json",
                "metadata.json"
            ]
            
            for filename in vector_db_files:
                file_path = os.path.join(self.vector_db_dir, filename)
                if os.path.exists(file_path):
                    os.remove(file_path)
                    print(f"Deleted {filename}")
            
            # Save empty state
            self._save_state()
            
            print("Database cleared successfully")
            return True
            
        except Exception as e:
            print(f"Error clearing database: {str(e)}")
            return False
    
    def get_database_stats(self) -> Dict:
        """
        Get current statistics about the database.
        
        Returns:
            Dict containing database statistics
        """
        active_manuals = [m for m in self.metadata.values()]
        
        return {
            'total_documents': len(self.documents),
            'total_manuals': len(self.metadata),
            'vector_index_size': self.index.ntotal,
            'manuals': [{
                'file_id': file_id,
                'filename': data['filename'],
                'brand': data.get('brand', 'Unknown'),
                'model': data.get('model', 'Unknown'),
                'num_chunks': data['num_chunks'],
                'num_pages': data['num_pages']
            } for file_id, data in self.metadata.items()]
        } 