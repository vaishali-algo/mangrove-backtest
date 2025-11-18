"""
RAG Retrieval Demo - Query the vector database for semantic search.

Run this script inside the Docker container to demonstrate retrieval functionality.
"""

from MangroveApp.domains.ai_copilot.rag import QueryEmbedder, RAGRetrievalService

print("=" * 60)
print("RAG RETRIEVAL SERVICE - Query Demo")
print("=" * 60)

# Create retrieval service (connects to live vector DB)
service = RAGRetrievalService()

print("\nRetrieving context for: 'What signal patterns are best for entry points?'")
results = service.retrieve_context("What signal patterns are best for entry points?", doc_type="signal")

if results:
    print(f"\nFound {len(results)} relevant documents:\n")
    for doc in results:
        print(f"  - {doc['name']} ({doc['doc_type']})")
        print(f"    Similarity: {doc['similarity']:.3f}")
        print(f"    Source: {doc['source_file']}\n")
else:
    print("No results found")

