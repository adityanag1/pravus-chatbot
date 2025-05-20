import os
import shutil
import hashlib
import json
import pickle
from typing import Dict, List, Optional, Union
from datetime import datetime
import langdetect  # Add language detection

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
    """A simple embedding class using TF-IDF from scikit-learn with enhanced preprocessing."""
    
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            max_features=768,  # Match FAISS dimension
            stop_words='english',
            strip_accents='unicode',
            norm='l2',
            sublinear_tf=True,  # Apply sublinear scaling to term frequencies
            lowercase=True
        )
        self.fitted = False
        self.documents = []
    
    def preprocess_text(self, text):
        """Apply text preprocessing."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Basic cleaning
        text = text.replace('\n', ' ')
        text = text.replace('\t', ' ')
        
        return text
    
    def fit(self, texts):
        """Fit the vectorizer on texts with preprocessing."""
        # Ensure we have texts to fit on
        if not texts or len(texts) == 0:
            # Create a fallback text if none exists
            texts = ["dummy document for initialization"]
        
        # Preprocess all texts
        processed_texts = [self.preprocess_text(text) for text in texts]
        
        try:
            self.vectorizer.fit(processed_texts)
            self.fitted = True
            print(f"Successfully fitted vectorizer on {len(texts)} texts")
        except Exception as e:
            print(f"Error fitting vectorizer: {str(e)}")
            raise
    
    def embed_documents(self, texts):
        """Convert documents to vector embeddings with enhanced preprocessing."""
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
            # Preprocess all texts
            processed_texts = [self.preprocess_text(text) for text in texts]
            
            # Get TF-IDF vectors and convert to dense numpy array
            vectors = self.vectorizer.transform(processed_texts).toarray()
            
            # Safety check for empty vectors
            if vectors.shape[1] < 768:
                print(f"Warning: Vectors have incorrect shape {vectors.shape}, padding to 768")
                padded = np.zeros((vectors.shape[0], 768), dtype=np.float32)
                padded[:, :vectors.shape[1]] = vectors
                vectors = padded
                
            # Enhanced normalization with epsilon to avoid division by zero
            epsilon = 1e-6
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms[norms < epsilon] = epsilon  # Avoid division by zero more robustly
            normalized_vectors = vectors / norms
            
            return normalized_vectors
        except Exception as e:
            print(f"Error creating embeddings: {str(e)}")
            raise
    
    def embed_query(self, text):
        """Convert query to vector embedding with enhanced preprocessing."""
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
            # Preprocess query text
            processed_text = self.preprocess_text(text)
            
            # Get TF-IDF vector for query and convert to dense numpy array
            vector = self.vectorizer.transform([processed_text]).toarray()[0]
            
            # Safety check for vector size
            if len(vector) < 768:
                print(f"Warning: Vector has incorrect length {len(vector)}, padding to 768")
                padded = np.zeros(768, dtype=np.float32)
                padded[:len(vector)] = vector
                vector = padded
                
            # Enhanced normalization with epsilon
            epsilon = 1e-6
            norm = np.linalg.norm(vector)
            if norm < epsilon:
                return vector  # Return zero vector if norm is too small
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
        
        # Initialize language-specific indices
        self.language_indices = {
            'en': faiss.IndexFlatL2(768),
            'es': faiss.IndexFlatL2(768),
            'pl': faiss.IndexFlatL2(768),  # Add Polish support
            'hi': faiss.IndexFlatL2(768)   # Add Hindi support
        }
        
        # Load indices for each language
        for lang in self.language_indices.keys():
            index_path = os.path.join(self.vector_db_dir, f"manual_index_{lang}.faiss")
            if os.path.exists(index_path):
                self.language_indices[lang] = faiss.read_index(index_path)
        
        print(f"Initialized indices for languages: {list(self.language_indices.keys())}")
        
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
        """Save all language-specific indices to disk."""
        for lang, index in self.language_indices.items():
            index_path = os.path.join(self.vector_db_dir, f"manual_index_{lang}.faiss")
            faiss.write_index(index, index_path)
    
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
        """Save all state to disk: embeddings, indices, documents, and metadata."""
        print("Saving all state to disk...")
        self._save_embeddings()
        self._save_index()
        self._save_documents()
        self._save_metadata()
        print("All state saved successfully")
    
    def _extract_metadata_from_content(self, text: str) -> Dict[str, str]:
        """Extract brand and model information from document content."""
        metadata = {}
        
        try:
            # Convert text to lowercase for easier matching
            text_lower = text.lower()
            
            # Common brand indicators
            brand_indicators = [
                'manufacturer:', 'brand:', 'made by:', 'manufactured by:',
                'company:', 'corporation:', 'inc.:', 'ltd.:'
            ]
            
            # Common model indicators
            model_indicators = [
                'model:', 'model no:', 'model number:', 'product:', 
                'product no:', 'type:', 'series:', 'ref:'
            ]
            
            # Try to find brand
            for indicator in brand_indicators:
                if indicator in text_lower:
                    # Find the line containing the indicator
                    lines = text_lower.split('\n')
                    for line in lines:
                        if indicator in line:
                            # Extract text after the indicator
                            brand = line.split(indicator)[1].strip()
                            # Clean up the brand name
                            brand = brand.split()[0] if brand else None
                            if brand and len(brand) > 2:  # Avoid single letters or empty strings
                                metadata['brand'] = brand.title()
                            break
            
            # Try to find model
            for indicator in model_indicators:
                if indicator in text_lower:
                    # Find the line containing the indicator
                    lines = text_lower.split('\n')
                    for line in lines:
                        if indicator in line:
                            # Extract text after the indicator
                            model = line.split(indicator)[1].strip()
                            # Clean up the model name
                            model = model.split()[0] if model else None
                            if model and len(model) > 1:  # Avoid single letters
                                metadata['model'] = model.upper()
                            break
            
            # If still not found, try to find patterns in text
            if 'brand' not in metadata or 'model' not in metadata:
                # Look for common patterns in first few paragraphs
                first_page = text[:1000]  # Look in first 1000 characters
                
                # Common patterns like "BrandName ModelXYZ" or "BrandName™ ModelXYZ"
                import re
                patterns = [
                    r'([A-Z][a-zA-Z]+)[\s™®©]+([A-Z0-9-]+)',  # BrandName ModelXYZ
                    r'([A-Z][a-zA-Z]+)[\s™®©]+([A-Z0-9-]+\s[A-Z0-9-]+)',  # BrandName Model XYZ
                ]
                
                for pattern in patterns:
                    matches = re.findall(pattern, first_page)
                    if matches:
                        potential_brand, potential_model = matches[0]
                        if 'brand' not in metadata and len(potential_brand) > 2:
                            metadata['brand'] = potential_brand
                        if 'model' not in metadata and len(potential_model) > 1:
                            metadata['model'] = potential_model.strip()
                        break
            
            return metadata
            
        except Exception as e:
            print(f"Error extracting metadata from content: {str(e)}")
            return metadata

    def _detect_language(self, text: str) -> str:
        """Detect the language of the text."""
        try:
            return langdetect.detect(text)
        except:
            return 'en'  # Default to English if detection fails
    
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
            
            # Extract metadata from first page content
            first_page_text = pages[0].page_content if pages else ""
            extracted_metadata = self._extract_metadata_from_content(first_page_text)
            
            # Detect document language
            doc_language = self._detect_language(first_page_text)
            if doc_language not in self.language_indices:
                print(f"Unsupported language detected: {doc_language}, defaulting to English")
                doc_language = 'en'
            
            # Update metadata with extracted values and language
            metadata.update(extracted_metadata)
            metadata['language'] = doc_language
            
            # Enhanced text splitting with better chunking strategy
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=DEFAULT_CHUNK_SIZE,
                chunk_overlap=DEFAULT_CHUNK_OVERLAP,
                length_function=len,
                separators=["\n\n", "\n", ".", "!", "?", ";", ":", " ", ""],  # Order matters
                keep_separator=True
            )
            
            # Process each page and maintain metadata
            all_chunks = []
            for i, page in enumerate(pages):
                # Extract and clean the text
                page_text = page.page_content
                
                # Preserve important formatting
                page_text = page_text.replace('\n\n', '[PARA]')  # Mark paragraphs
                page_text = page_text.replace('\n', ' ')  # Replace single newlines
                page_text = page_text.replace('[PARA]', '\n\n')  # Restore paragraphs
                
                # Create the page document with cleaned text
                page_doc = Document(
                    page_content=page_text,
                    metadata=page.metadata
                )
                
                # Split into chunks
                chunks = text_splitter.split_documents([page_doc])
                
                for j, chunk in enumerate(chunks):
                    # Enhanced metadata
                    chunk.metadata.update({
                        'file_id': file_id,
                        'page': i + 1,
                        'chunk': j + 1,
                        'total_chunks_in_page': len(chunks),
                        'filename': os.path.basename(file_path),
                        'brand': metadata.get('brand', 'Unknown'),
                        'model': metadata.get('model', 'Unknown'),
                        'timestamp': datetime.now().isoformat(),
                        'is_start_of_page': j == 0,
                        'is_end_of_page': j == len(chunks) - 1
                    })
                    
                    # Add context from adjacent chunks if available
                    if j > 0:
                        chunk.metadata['prev_chunk_preview'] = chunks[j-1].page_content[-100:]
                    if j < len(chunks) - 1:
                        chunk.metadata['next_chunk_preview'] = chunks[j+1].page_content[:100]
                    
                    all_chunks.append(chunk)
            
            # Get embeddings for all chunks at once
            texts = [chunk.page_content for chunk in all_chunks]
            embeddings = self.embeddings.embed_documents(texts)
            
            # Add to language-specific FAISS index
            self.language_indices[doc_language].add(np.array(embeddings).astype('float32'))
            
            # Update documents and metadata
            start_idx = len(self.documents)
            self.documents.extend(all_chunks)
            
            # Enhanced metadata storage
            self.metadata[file_id] = {
                'filename': os.path.basename(file_path),
                'brand': metadata.get('brand', 'Unknown'),
                'model': metadata.get('model', 'Unknown'),
                'timestamp': datetime.now().isoformat(),
                'num_pages': len(pages),
                'num_chunks': len(all_chunks),
                'start_idx': start_idx,
                'end_idx': start_idx + len(all_chunks),
                'chunks_per_page': [len(text_splitter.split_documents([page])) for page in pages],
                'total_tokens': sum(len(chunk.page_content.split()) for chunk in all_chunks),
                'language': doc_language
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
            
            # Rebuild language-specific indices
            for lang in self.language_indices:
                print(f"Rebuilding language-specific index for {lang}")
                self.language_indices[lang] = faiss.IndexFlatL2(768)  # Create new empty index
            
            if self.documents:  # Only rebuild if we have documents
                # Get embeddings for all remaining documents
                texts = [doc.page_content for doc in self.documents]
                try:
                    # Refit the vectorizer on remaining documents
                    self.embeddings = SimpleEmbeddings()
                    for lang in self.language_indices:
                        embeddings = self.embeddings.embed_documents(texts)
                        self.language_indices[lang].add(np.array(embeddings).astype('float32'))
                except Exception as e:
                    print(f"Error rebuilding embeddings: {str(e)}")
                    raise
            
            # Save updated state
            self._save_state()
            
            print(f"Successfully deleted document {file_id} and rebuilt indices")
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
        language: str = 'en',
        brand: Optional[str] = None,
        model: Optional[str] = None,
        k: int = 4,
        include_deleted: bool = False
    ) -> List[Document]:
        """
        Search for similar documents to the query with language support.
        
        Args:
            query: The search query
            language: The language to search in (defaults to English)
            brand: Optional filter for specific brand
            model: Optional filter for specific model
            k: Number of results to return
            include_deleted: Whether to include documents marked as deleted
            
        Returns:
            docs: List of Documents similar to the query
        """
        if not self.documents:
            return []
        
        # Use the appropriate language index
        if language not in self.language_indices:
            print(f"Unsupported language: {language}, falling back to English")
            language = 'en'
        
        index = self.language_indices[language]
        
        # Clean and preprocess the query
        query = self.embeddings.preprocess_text(query)
        
        # Embed the query
        query_embedding = self.embeddings.embed_query(query)
        
        # Search the language-specific index
        search_k = min(k * 10, len(self.documents))
        D, I = index.search(
            np.array([query_embedding], dtype=np.float32), 
            k=search_k
        )
        
        # Filter documents by language and other criteria
        docs_with_scores = []
        for i, doc_idx in enumerate(I[0]):
            if doc_idx < len(self.documents):
                doc = self.documents[doc_idx]
                score = D[0][i]
                
                # Skip documents in different languages
                if doc.metadata.get('language', 'en') != language:
                    continue
                
                # Skip deleted documents unless explicitly included
                file_id = doc.metadata.get('file_id')
                if not include_deleted and file_id and self.metadata.get(file_id, {}).get('is_deleted', False):
                    continue
                
                # Apply brand/model filters if provided
                if brand and doc.metadata.get('brand') != brand:
                    continue
                if model and doc.metadata.get('model') != model:
                    continue
                
                docs_with_scores.append((doc, score))
        
        # Group documents by manual and page
        manual_groups = {}
        for doc, score in docs_with_scores:
            file_id = doc.metadata.get('file_id')
            page = doc.metadata.get('page')
            manual_key = f"{doc.metadata.get('brand', 'Unknown')} {doc.metadata.get('model', 'Unknown')}"
            page_key = f"{manual_key}_page_{page}"
            
            if manual_key not in manual_groups:
                manual_groups[manual_key] = {}
            if page_key not in manual_groups[manual_key]:
                manual_groups[manual_key][page_key] = []
            
            manual_groups[manual_key][page_key].append((doc, score))
        
        # Sort documents within each page by relevance score
        for manual in manual_groups.values():
            for page_docs in manual.values():
                page_docs.sort(key=lambda x: x[1])  # Sort by distance score
        
        # Select top documents ensuring context
        result_docs = []
        if manual_groups:
            # Calculate how many docs to take from each manual
            docs_per_manual = max(2, k // len(manual_groups))
            
            for manual_key, manual in manual_groups.items():
                manual_docs = []
                
                # Sort pages by their best matching document score
                sorted_pages = sorted(
                    manual.items(),
                    key=lambda x: min(doc[1] for doc in x[1])  # Use best score from each page
                )
                
                for page_key, page_docs in sorted_pages:
                    # Get the best matching chunks from this page
                    for doc, score in page_docs:
                        # Add context from surrounding chunks if available
                        if doc.metadata.get('prev_chunk_preview'):
                            doc.metadata['context_before'] = doc.metadata['prev_chunk_preview']
                        if doc.metadata.get('next_chunk_preview'):
                            doc.metadata['context_after'] = doc.metadata['next_chunk_preview']
                        
                        manual_docs.append(doc)
                        if len(manual_docs) >= docs_per_manual:
                            break
                    
                    if len(manual_docs) >= docs_per_manual:
                        break
                
                result_docs.extend(manual_docs)
                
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
            all(index.ntotal == 0 for index in self.language_indices.values())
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
            
            # Reset all language indices
            for lang in self.language_indices:
                self.language_indices[lang] = faiss.IndexFlatL2(768)
            
            self.embeddings = SimpleEmbeddings()
            
            # Clear files from disk
            vector_db_files = [
                "documents.json",
                "metadata.json",
                "vectorizer.pkl"
            ]
            
            # Add language-specific index files
            vector_db_files.extend([f"manual_index_{lang}.faiss" for lang in self.language_indices])
            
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
        
        # Count documents by language
        language_counts = {}
        for doc in self.documents:
            lang = doc.metadata.get('language', 'en')
            language_counts[lang] = language_counts.get(lang, 0) + 1
        
        return {
            'total_documents': len(self.documents),
            'total_manuals': len(self.metadata),
            'documents_by_language': language_counts,
            'supported_languages': list(self.language_indices.keys()),
            'manuals': [{
                'file_id': file_id,
                'filename': data['filename'],
                'brand': data.get('brand', 'Unknown'),
                'model': data.get('model', 'Unknown'),
                'language': data.get('language', 'en'),
                'num_chunks': data['num_chunks'],
                'num_pages': data['num_pages']
            } for file_id, data in self.metadata.items()]
        } 