import json
import logging
import os
from typing import Any, Dict, List, Tuple
import re
import hashlib

import chromadb
from chromadb.config import Settings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")), 
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class SimpleEmbeddingFunction:
    """Simple embedding function that doesn't require external models"""
    
    def __init__(self):
        # Use OpenAI embeddings if API key is available
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.use_openai = self.openai_api_key is not None
        
        if self.use_openai:
            try:
                import openai
                self.client = openai.OpenAI(api_key=self.openai_api_key)
                logger.info("Using OpenAI embeddings")
            except ImportError:
                logger.warning("OpenAI not available, using hash-based embeddings")
                self.use_openai = False
        
        if not self.use_openai:
            logger.info("Using simple hash-based embeddings")
    
    def name(self):
        """Return the name of this embedding function"""
        return "simple_embeddings"
    
    def __call__(self, input):
        """Generate embeddings for input texts"""
        # Handle both string and list inputs
        if isinstance(input, str):
            input_texts = [input]
        else:
            input_texts = input
            
        if self.use_openai:
            try:
                response = self.client.embeddings.create(
                    input=input_texts,
                    model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
                )
                embeddings = [data.embedding for data in response.data]
                return embeddings[0] if isinstance(input, str) else embeddings
            except Exception as e:
                logger.warning(f"OpenAI embedding failed: {e}, falling back to hash-based")
        
        # Fallback: simple hash-based embeddings (384 dimensions)
        embeddings = []
        for text in input_texts:
            # Create a deterministic hash-based embedding
            text_hash = hashlib.md5(str(text).encode()).hexdigest()
            # Convert hex to list of floats (normalize to [-1, 1])
            embedding = []
            for i in range(0, len(text_hash), 2):
                hex_pair = text_hash[i:i+2]
                val = int(hex_pair, 16) / 127.5 - 1.0  # Normalize to [-1, 1]
                embedding.append(val)
            
            # Pad or truncate to 384 dimensions
            while len(embedding) < 384:
                embedding.extend(embedding[:384-len(embedding)])
            embedding = embedding[:384]
            embeddings.append(embedding)
        
        return embeddings[0] if isinstance(input, str) else embeddings
    
    def embed_query(self, query: str):
        """Generate embedding for a single query string"""
        return self.__call__(query)


class VectorDatabase:
    """Real ChromaDB implementation for document storage and retrieval"""
    
    def __init__(self, collection_name: str = None):
        self.db_path = os.getenv("CHROMA_DB_PATH", "./chroma_db")
        self.collection_name = collection_name or os.getenv("CHROMA_COLLECTION_NAME", "techsolutions_kb")
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=self.db_path,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Initialize embedding function
        self.embedding_function = SimpleEmbeddingFunction()
        
        # Get or create collection
        try:
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                embedding_function=self.embedding_function,
                metadata={"description": "TechSolutions Knowledge Base"}
            )
            logger.info(f"Connected to ChromaDB collection: {self.collection_name}")
        except Exception as e:
            logger.error(f"Failed to connect to ChromaDB collection: {e}")
            raise

    def add_documents(self, documents: List[str], metadatas: List[Dict] = None, ids: List[str] = None):
        """Add documents to the vector database with embeddings"""
        try:
            if not documents:
                return
            
            # Generate IDs if not provided
            if not ids:
                existing_count = self.collection.count()
                ids = [f"doc_{existing_count + i}" for i in range(len(documents))]
            
            # Add to collection (ChromaDB will handle embedding generation)
            self.collection.add(
                documents=documents,
                metadatas=metadatas or [{}] * len(documents),
                ids=ids
            )
            
            logger.info(f"Added {len(documents)} documents to collection")
            
        except Exception as e:
            logger.error(f"Error adding documents to vector database: {e}")
            raise

    def query(self, query_text: str, n_results: int = 5, threshold: float = None) -> Dict[str, Any]:
        """Query the vector database for relevant documents"""
        try:
            # Search the collection
            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results
            )
            
            logger.info(f"Retrieved {len(results['documents'][0]) if results['documents'] else 0} documents for query")
            return {
                "documents": results.get("documents", [[]]),
                "metadatas": results.get("metadatas", [[]]),
                "distances": results.get("distances", [[]]),
                "ids": results.get("ids", [[]])
            }
            
        except Exception as e:
            logger.error(f"Error querying vector database: {e}")
            return {"documents": [[]], "metadatas": [[]], "distances": [[]], "ids": [[]]}

    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection"""
        try:
            count = self.collection.count()
            return {
                "name": self.collection_name,
                "count": count,
                "embedding_model": "openai/hash-based"
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {"name": self.collection_name, "count": 0, "embedding_model": "openai/hash-based"}


class SimpleTextSplitter:
    """Simple text splitter implementation"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks"""
        if not text:
            return []
        
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = min(start + self.chunk_size, text_len)
            
            # Try to break at sentence boundaries
            if end < text_len:
                # Look for sentence endings within the last 200 characters
                for i in range(end, max(start + self.chunk_size // 2, start), -1):
                    if i < len(text) and text[i] in '.!?\n':
                        end = i + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start forward, accounting for overlap
            if end >= text_len:
                break
            start = max(start + 1, end - self.chunk_overlap)
        
        return chunks


class DocumentProcessor:
    """Process and chunk documents for ingestion"""
    
    def __init__(self):
        self.chunk_size = int(os.getenv("CHUNK_SIZE", "1000"))
        self.chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "200"))
        
        self.text_splitter = SimpleTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )

    def process_json_file(self, file_path: str) -> Tuple[List[str], List[Dict]]:
        """Process JSON files (product catalog, FAQ, etc.)"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            documents = []
            metadatas = []
            
            if isinstance(data, list):
                for i, item in enumerate(data):
                    text = json.dumps(item, indent=2)
                    chunks = self.text_splitter.split_text(text)
                    
                    for j, chunk in enumerate(chunks):
                        documents.append(chunk)
                        metadatas.append({
                            "source": os.path.basename(file_path),
                            "type": "json",
                            "item_index": i,
                            "chunk_index": j
                        })
            
            elif isinstance(data, dict):
                for key, value in data.items():
                    text = f"{key}: {json.dumps(value, indent=2)}"
                    chunks = self.text_splitter.split_text(text)
                    
                    for j, chunk in enumerate(chunks):
                        documents.append(chunk)
                        metadatas.append({
                            "source": os.path.basename(file_path),
                            "type": "json",
                            "key": key,
                            "chunk_index": j
                        })
            
            logger.info(f"Processed JSON file {file_path}: {len(documents)} chunks")
            return documents, metadatas
            
        except Exception as e:
            logger.error(f"Error processing JSON file {file_path}: {e}")
            return [], []

    def process_markdown_file(self, file_path: str) -> Tuple[List[str], List[Dict]]:
        """Process Markdown files (documentation)"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Simple markdown processing - just strip markdown syntax
            import re
            # Remove markdown headers
            content = re.sub(r'^#+\s*', '', content, flags=re.MULTILINE)
            # Remove markdown links
            content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)
            # Remove markdown bold/italic
            content = re.sub(r'\*\*([^\*]+)\*\*', r'\1', content)
            content = re.sub(r'\*([^\*]+)\*', r'\1', content)
            text = content
            
            # Split into chunks
            chunks = self.text_splitter.split_text(text)
            
            documents = []
            metadatas = []
            
            for i, chunk in enumerate(chunks):
                documents.append(chunk)
                metadatas.append({
                    "source": os.path.basename(file_path),
                    "type": "markdown",
                    "chunk_index": i
                })
            
            logger.info(f"Processed Markdown file {file_path}: {len(documents)} chunks")
            return documents, metadatas
            
        except Exception as e:
            logger.error(f"Error processing Markdown file {file_path}: {e}")
            return [], []

    def process_jsonl_file(self, file_path: str) -> Tuple[List[str], List[Dict]]:
        """Process JSONL files (conversation history)"""
        try:
            documents = []
            metadatas = []
            
            with open(file_path, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    try:
                        data = json.loads(line.strip())
                        text = json.dumps(data, indent=2)
                        chunks = self.text_splitter.split_text(text)
                        
                        for j, chunk in enumerate(chunks):
                            documents.append(chunk)
                            metadatas.append({
                                "source": os.path.basename(file_path),
                                "type": "jsonl",
                                "line_number": i,
                                "chunk_index": j
                            })
                    except json.JSONDecodeError:
                        logger.warning(f"Skipping invalid JSON line {i} in {file_path}")
                        continue
            
            logger.info(f"Processed JSONL file {file_path}: {len(documents)} chunks")
            return documents, metadatas
            
        except Exception as e:
            logger.error(f"Error processing JSONL file {file_path}: {e}")
            return [], []


class DataManager:
    """Manage data ingestion and retrieval"""
    
    def __init__(self, collection_name: str = None):
        self.vector_db = VectorDatabase(collection_name)
        self.processor = DocumentProcessor()
        self.data_dir = "./data"

    def ingest_knowledge_base(self):
        """Ingest all knowledge base files into the vector database"""
        logger.info("Starting knowledge base ingestion...")
        
        # Clear existing collection (optional)
        try:
            self.vector_db.client.delete_collection(self.vector_db.collection_name)
            logger.info("Cleared existing collection")
        except Exception:
            pass  # Collection might not exist
        
        # Recreate collection with embedding function
        self.vector_db.collection = self.vector_db.client.create_collection(
            name=self.vector_db.collection_name,
            embedding_function=self.vector_db.embedding_function,
            metadata={"description": "TechSolutions Knowledge Base"}
        )
        
        total_documents = 0
        
        # Process each file in the data directory
        for filename in os.listdir(self.data_dir):
            file_path = os.path.join(self.data_dir, filename)
            
            if not os.path.isfile(file_path):
                continue
            
            documents = []
            metadatas = []
            
            if filename.endswith('.json'):
                docs, metas = self.processor.process_json_file(file_path)
                documents.extend(docs)
                metadatas.extend(metas)
            
            elif filename.endswith('.md'):
                docs, metas = self.processor.process_markdown_file(file_path)
                documents.extend(docs)
                metadatas.extend(metas)
            
            elif filename.endswith('.jsonl'):
                docs, metas = self.processor.process_jsonl_file(file_path)
                documents.extend(docs)
                metadatas.extend(metas)
            
            else:
                logger.warning(f"Unsupported file format: {filename}")
                continue
            
            # Add documents to vector database
            if documents:
                self.vector_db.add_documents(documents, metadatas)
                total_documents += len(documents)
        
        logger.info(f"Knowledge base ingestion completed. Total documents: {total_documents}")
        return total_documents

    def query_knowledge_base(self, query: str, n_results: int = 5) -> Dict[str, Any]:
        """Query the knowledge base"""
        return self.vector_db.query(query, n_results)

    def get_collection_info(self) -> Dict[str, Any]:
        """Get collection information"""
        return self.vector_db.get_collection_info()