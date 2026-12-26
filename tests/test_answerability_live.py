
from support_rag.generation.answerability_checker import AnswerabilityChecker


def test_live_answerability_classification():
    checker = AnswerabilityChecker()

    test_cases = [
        {
            "question": "What is the refund period?",
            "expected": "supported",
            "chunks": [
                {
                    "text": (
                        "Customers can request a refund within "
                        "14 days of purchase. Refund requests "
                        "must include the original order number."
                    ),
                    "page_number": 1,
                    "distance": 0.13
                }
            ]
        },
        {
            "question": "Can I get a refund after 30 days?",
            "expected": "contradicted",
            "chunks": [
                {
                    "text": (
                        "Customers can request a refund within "
                        "14 days of purchase."
                    ),
                    "page_number": 1,
                    "distance": 0.11
                }
            ]
        },
        {
            "question": "Is customer support available on Sundays?",
            "expected": "contradicted",
            "chunks": [
                {
                    "text": (
                        "Our customer support team operates from "
                        "9 AM to 5 PM, Monday through Friday."
                    ),
                    "page_number": 2,
                    "distance": 0.17
                }
            ]
        },
        {
            "question": "Does express delivery cost extra?",
            "expected": "insufficient",
            "chunks": [
                {
                    "text": (
                        "Standard delivery takes 3 to 5 business "
                        "days. Express delivery takes 1 to 2 "
                        "business days."
                    ),
                    "page_number": 3,
                    "distance": 0.14
                }
            ]
        },
        {
            "question": "Can I pay using PayPal?",
            "expected": "insufficient",
            "chunks": [
                {
                    "text": (
                        "Customers can pay using Visa, Mastercard, "
                        "and bank transfers."
                    ),
                    "page_number": 4,
                    "distance": 0.16
                }
            ]
        },
        {
            "question": "Does the warranty cover accidental damage?",
            "expected": "insufficient",
            "chunks": [
                {
                    "text": (
                        "Products include a one-year limited "
                        "warranty covering manufacturing defects."
                    ),
                    "page_number": 5,
                    "distance": 0.16
                }
            ]
        },
        {
            "question": "Refund kitne din ke andar mil sakta hai?",
            "expected": "supported",
            "chunks": [
                {
                    "text": (
                        "Customers can request a refund within "
                        "14 days of purchase."
                    ),
                    "page_number": 1,
                    "distance": 0.20
                }
            ]
        }
    ]

    print("\n--- LIVE ANSWERABILITY RESULTS ---")

    for case in test_cases:
        result = checker.check_answerability(
            question=case["question"],
            retrieved_chunks=case["chunks"]
        )

        print(f"\nQuestion: {case['question']}")
        print(f"Expected: {case['expected']}")
        print(f"Actual:   {result['status']}")
        print(f"Explanation: {result['explanation']}")

        if result["status"] == case["expected"]:
            print("Result: MATCH")
        else:
            print("Result: MISMATCH")
