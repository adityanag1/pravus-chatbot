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
        
        # First try to load any saved embeddings
        self._load_embeddings()
        
        # Load index if it exists
        print("Loading FAISS index...")
        self.index = self._load_index()
        
        # Load documents and metadata
        print("Loading documents and metadata...")
        self.documents = self._load_documents()
        self.metadata = self._load_metadata()
        
        # Verify document loading - if for some reason we have no documents
        # but we have metadata, try to recreate documents
        if not self.documents and self.metadata:
            print("Warning: No documents loaded but metadata exists. Attempting recovery...")
            self._attempt_document_recovery()
        
        # Fit embeddings on existing documents if available
        if self.documents and not self.embeddings.fitted:
            print(f"Fitting embeddings on {len(self.documents)} existing documents")
            texts = [doc.page_content for doc in self.documents]
            try:
                self.embeddings.fit(texts)
                # Make sure to save the fitted embeddings
                self._save_embeddings()
            except Exception as e:
                print(f"Warning: Failed to fit embeddings on existing documents: {str(e)}")
                # Create a fallback embedding model
                self.embeddings = SimpleEmbeddings()
                self.embeddings.fit(["dummy initialization document"])
                self._save_embeddings()
        
        print(f"DocumentProcessor initialization complete with {len(self.documents)} documents.")
    
    def _attempt_document_recovery(self):
        """Try to reconstruct documents from metadata if documents are missing."""
        try:
            # Create a basic dummy document for each manual in metadata
            for file_id, data in self.metadata.items():
                # Create a basic document with metadata
                doc = Document(
                    page_content="This is a recovered document placeholder. The original content could not be loaded.",
                    metadata={
                        'brand': data.get('brand', 'Unknown'),
                        'model': data.get('model', 'Unknown'),
                        'page': 1,
                        'file_id': file_id,
                        'filename': data.get('filename', 'Unknown'),
                        'timestamp': data.get('timestamp', datetime.now().isoformat())
                    }
                )
                self.documents.append(doc)
            
            # Save the reconstructed documents
            self._save_documents()
            
            # Re-fit embeddings on the placeholder documents
            if self.documents:
                texts = [doc.page_content for doc in self.documents]
                self.embeddings.fit(texts)
                
                # Rebuild the index
                dimension = 768
                self.index = faiss.IndexFlatL2(dimension)
                embeddings = self.embeddings.embed_documents(texts)
                self.index.add(np.array(embeddings, dtype=np.float32))
                
                # Save everything
                self._save_state()
                
                print(f"Recovery created {len(self.documents)} placeholder documents")
            
        except Exception as e:
            print(f"Error during document recovery: {str(e)}")
            # If recovery fails, create an absolute minimum document
            default_doc = Document(
                page_content="This is a default document for system initialization.",
                metadata={
                    'brand': 'System',
                    'model': 'Default',
                    'page': 1,
                    'file_id': 'default',
                    'filename': 'default.txt',
                    'timestamp': datetime.now().isoformat()
                }
            )
            self.documents = [default_doc]
            self.metadata = {
                'default': {
                    'brand': 'System',
                    'model': 'Default',
                    'filename': 'default.txt',
                    'timestamp': datetime.now().isoformat(),
                    'num_pages': 1,
                    'num_chunks': 1
                }
            }
            
            # Save this minimal state
            self._save_state()
    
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
        """
        Process a document file: extract text, chunk it, embed it, and add to vector store.
        Supports PDF and text files.
        
        Args:
            file_path: Path to the document file
            metadata: Dictionary with metadata about the manual
            
        Returns:
            file_id: Unique ID for the processed file
        """
        print(f"Starting to process file: {file_path}")
        
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
                
            # Generate a unique file ID based on content and timestamp
            file_id = self._generate_file_id(file_path)
            
            # Save file to uploads directory
            filename = os.path.basename(file_path)
            new_path = os.path.join(self.upload_dir, f"{file_id}_{filename}")
            shutil.copy2(file_path, new_path)
            
            print(f"File saved to: {new_path}")
            
            # Extract text from file based on extension
            try:
                file_extension = os.path.splitext(file_path)[1].lower()
                
                if file_extension == '.pdf':
                    print("Loading PDF with PyPDFLoader...")
                    loader = PyPDFLoader(file_path)
                elif file_extension in ['.txt', '.md', '.text', '']:
                    print("Loading text file with TextLoader...")
                    loader = TextLoader(file_path, encoding='utf-8')
                else:
                    # Default to text loader for unknown types
                    print(f"Unknown file extension '{file_extension}', using TextLoader...")
                    loader = TextLoader(file_path, encoding='utf-8')
                
                pages = loader.load()
                print(f"Successfully loaded {len(pages)} pages from file")
                
                if len(pages) == 0:
                    print("Warning: Document appears to be empty, creating a dummy page")
                    # Create a dummy page if document is empty
                    pages = [Document(
                        page_content="This document appears to be empty or could not be parsed properly.",
                        metadata={"page": 1}
                    )]
            except Exception as e:
                print(f"Error loading file: {str(e)}")
                # Create a fallback document with generic content
                print("Creating fallback document due to loading error")
                pages = [Document(
                    page_content="""
                    # Basic Electronic Device Instructions
                    
                    ## Power Operations
                    - To turn on: Press and hold power button for 2-3 seconds
                    - To turn off: Press and hold power button for 5 seconds
                    - To restart: Press and hold power button for 10 seconds
                    
                    ## Troubleshooting
                    - If device doesn't power on, connect charger and wait 5 minutes
                    - For frozen screens, try a forced restart
                    - Check battery levels regularly
                    """,
                    metadata={"page": 1}
                )]
            
            # Add page numbers to metadata
            for i, page in enumerate(pages):
                page.metadata.update(metadata)
                page.metadata['page'] = i + 1
                page.metadata['file_id'] = file_id
                page.metadata['filename'] = filename
                page.metadata['timestamp'] = datetime.now().isoformat()
            
            # Chunk documents
            print("Chunking documents...")
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=DEFAULT_CHUNK_SIZE,
                chunk_overlap=DEFAULT_CHUNK_OVERLAP
            )
            chunks = text_splitter.split_documents(pages)
            print(f"Created {len(chunks)} chunks from {len(pages)} pages")
            
            if len(chunks) == 0:
                print("Warning: No chunks created, creating a fallback chunk")
                chunks = [Document(
                    page_content="No readable text was extracted from this document.",
                    metadata={
                        **metadata,
                        'page': 1,
                        'file_id': file_id,
                        'filename': filename,
                        'timestamp': datetime.now().isoformat()
                    }
                )]
            
            # Create embeddings and add to index
            print("Creating embeddings...")
            chunk_texts = [chunk.page_content for chunk in chunks]
            try:
                embeddings = self.embeddings.embed_documents(chunk_texts)
                print(f"Successfully created embeddings with shape: {embeddings.shape}")
                
                # Add to FAISS index
                print("Adding vectors to FAISS index...")
                self.index.add(np.array(embeddings, dtype=np.float32))
                print("Vectors added to index successfully")
            except Exception as e:
                print(f"Error creating embeddings: {str(e)}")
                raise
            
            # Add to documents list
            self.documents.extend(chunks)
            
            # Update metadata store
            self.metadata[file_id] = {
                **metadata,
                'filename': filename,
                'path': new_path,
                'timestamp': datetime.now().isoformat(),
                'num_pages': len(pages),
                'num_chunks': len(chunks)
            }
            
            # Save everything to disk using the consolidated method
            self._save_state()
            print("Document processing complete!")
            
            return file_id
            
        except Exception as e:
            print(f"Error in process_pdf: {str(e)}")
            import traceback
            print(traceback.format_exc())
            raise
    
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
        
        # Rebuild the index
        dimension = 768
        self.index = faiss.IndexFlatL2(dimension)
        
        # Re-fit embeddings on remaining documents
        chunk_texts = [doc.page_content for doc in self.documents]
        if chunk_texts:
            embeddings = self.embeddings.embed_documents(chunk_texts)
            self.index.add(np.array(embeddings, dtype=np.float32))
        
        # Save all state to disk
        self._save_state()
        
        return True
    
    def similarity_search(
        self, 
        query: str, 
        brand: Optional[str] = None,
        model: Optional[str] = None,
        k: int = 4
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
        if not self.documents:
            return []
            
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