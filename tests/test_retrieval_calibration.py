
from support_rag.ingestion.text_chunker import chunk_pages
from support_rag.retrieval.embedding_model import EmbeddingModel
from support_rag.retrieval.vector_store import VectorStore
from support_rag.retrieval.retriever import Retriever


def test_check_retrieval_distances(tmp_path):
    embedding_model = EmbeddingModel()

    vector_store = VectorStore(
        storage_path=str(tmp_path / "calibration_db")
    )

    pages = [
        {
            "page_number": 1,
            "text": (
                "Customers can request a refund within 14 days "
                "of purchase. Refund requests must include the "
                "original order number."
            )
        },
        {
            "page_number": 2,
            "text": (
                "Our customer support team operates from "
                "9 AM to 5 PM, Monday through Friday."
            )
        },
        {
            "page_number": 3,
            "text": (
                "Standard delivery takes 3 to 5 business days. "
                "Express delivery takes 1 to 2 business days."
            )
        },
        {
            "page_number": 4,
            "text": (
                "Customers can pay using Visa, Mastercard, "
                "and bank transfers."
            )
        },
        {
            "page_number": 5,
            "text": (
                "Products include a one-year limited warranty "
                "covering manufacturing defects."
            )
        }
    ]

    chunks = chunk_pages(pages)

    embeddings = embedding_model.embed_documents(
        [chunk["text"] for chunk in chunks]
    )

    vector_store.add_documents(chunks, embeddings)

    retriever = Retriever(
        embedding_model=embedding_model,
        vector_store=vector_store
    )

    questions = [
        # Answerable questions
        ("What is the refund period?", "Answerable"),
        ("How do I request my money back?", "Answerable"),
        ("When does customer support open?", "Answerable"),
        ("How long does standard delivery take?", "Answerable"),
        ("Which cards can I use for payment?", "Answerable"),
        ("How long is the product warranty?", "Answerable"),
        ("Refund kitne din ke andar mil sakta hai?", "Answerable"),
        ("Customer support kis waqt khulti hai?", "Answerable"),
        ("Delivery mein kitne din lagte hain?", "Answerable"),
        ("Payment ke liye kaun se cards use kar sakte hain?", "Answerable"),

        # Related but unsupported questions
        ("Can I get a refund after 30 days?", "Unsupported"),
        ("Is support available on Sundays?", "Unsupported"),
        ("Does express delivery cost extra?", "Unsupported"),
        ("Does the warranty cover accidental damage?", "Unsupported"),
        ("Can I pay using PayPal?", "Unsupported"),
        ("Can I request a refund without an order number?", "Unsupported"),

        # Unrelated questions
        ("Where is the company headquarters?", "Unrelated"),
        ("How can I apply for a job?", "Unrelated"),
        ("Who is the company CEO?", "Unrelated"),
        ("Does the company provide health insurance?", "Unrelated"),
        ("How many employees work at the company?", "Unrelated"),
        ("Company ka office kahan hai?", "Unrelated"),
        ("Job ke liye apply kaise karun?", "Unrelated"),
    ]

    print("\n--- ANSWER SUPPORT CALIBRATION ---")

    for question, expected in questions:
        results = retriever.retrieve(question, top_k=1)

        print(f"\nExpected: {expected}")
        print(f"Question: {question}")

        if results:
            print(f"Distance: {results[0]['distance']:.4f}")
            print(f"Retrieved page: {results[0]['page_number']}")
            print(f"Retrieved text: {results[0]['text']}")
        else:
            print("No results found.")
