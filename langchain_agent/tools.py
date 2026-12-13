"""Backward-compatible retrieval helpers for older imports."""

from voiceagent.knowledge import search_documents


def retrieve_context(question: str) -> str:
    return search_documents(question)


async def search_plans(query: str) -> str:
    return search_documents("Lauki mobile plans " + query)


async def get_plan_details(plan_name: str) -> str:
    return search_documents("plan price data voice SMS validity benefits " + plan_name)

