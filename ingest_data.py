#!/usr/bin/env python3
"""
Data ingestion script for TechSolutions Knowledge Base
Ingests documents into ChromaDB with embeddings for RAG
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_utils import DataManager

def main():
    """Main ingestion function"""
    print("🚀 Starting TechSolutions Knowledge Base Ingestion")
    print("=" * 60)
    
    # Check if we have necessary files
    required_files = [
        "data/product_catalog.json",
        "data/faq.json", 
        "data/tech_documentation.md",
        "data/customer_conversations.jsonl"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print("❌ Missing required data files:")
        for file_path in missing_files:
            print(f"   - {file_path}")
        print("\nPlease ensure all data files are present before running ingestion.")
        return False
    
    try:
        # Initialize data manager
        print("📦 Initializing Data Manager...")
        data_manager = DataManager()
        
        # Run ingestion
        print("🔄 Starting knowledge base ingestion...")
        total_docs = data_manager.ingest_knowledge_base()
        
        # Get collection info
        collection_info = data_manager.get_collection_info()
        
        print("=" * 60)
        print("✅ Ingestion completed successfully!")
        print(f"📊 Collection: {collection_info['name']}")
        print(f"📚 Total documents ingested: {total_docs}")
        print(f"🤖 Embedding model: {collection_info['embedding_model']}")
        print("=" * 60)
        
        # Test query
        print("🔍 Testing vector retrieval...")
        test_results = data_manager.query_knowledge_base("Cloud Manager Pro features", n_results=2)
        
        if test_results['documents']:
            print(f"✅ Retrieved {len(test_results['documents'])} relevant documents")
            print("📄 Sample result:")
            print(f"   {test_results['documents'][0][:200]}...")
        else:
            print("⚠️ No documents retrieved in test query")
        
        return True
        
    except Exception as e:
        print(f"❌ Ingestion failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)