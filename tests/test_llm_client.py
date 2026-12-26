from support_rag.generation.llm_client import LLMClient


def test_llm_client_generate_response():
    llm_client = LLMClient()

    response = llm_client.generate_response(
        system_prompt="You are a helpful customer support assistant.",
        user_prompt="Reply with exactly: LLM client is working!"
    )

    assert isinstance(response, str)
    assert len(response.strip()) > 0

    print("LLM response:", response)