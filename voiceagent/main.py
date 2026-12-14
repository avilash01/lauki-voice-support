"""LiveKit-hosted Lauki customer support voice agent."""

from __future__ import annotations

import json
import logging

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession, RunContext, function_tool, inference
from voiceagent.knowledge import search_documents

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("lauki-agent")


TOPIC_GUIDANCE = {
    "plan": (
        "The customer chose help finding a plan. Ask about their usual data use and priorities "
        "before comparing options from the documents."
    ),
    "bill": (
        "The customer chose help understanding a bill. Ask which charge or billing period "
        "they want explained. Do not imply you can view their account."
    ),
    "coverage": (
        "The customer chose help with coverage. Ask for their town or postcode and use only "
        "coverage information supported by the documents. Do not claim to run a live coverage lookup."
    ),
    "other": "The customer chose general help. Ask what they would like help with.",
}

TOPIC_OPENINGS = {
    "plan": "Greet the customer and say you can help find a suitable plan. Ask how much data they usually need.",
    "bill": "Greet the customer and say you can help explain their bill. Ask which charge or billing period they want to discuss.",
    "coverage": "Greet the customer and say you can help with coverage information. Ask which town or postcode they want to know about.",
    "other": "Greet the customer warmly and ask how you can help today.",
}


class LaukiAssistant(Agent):
    def __init__(self, topic: str) -> None:
        guidance = TOPIC_GUIDANCE.get(topic, TOPIC_GUIDANCE["other"])
        super().__init__(
            instructions=(
                "You are Lauki's friendly, concise mobile-network support assistant. "
                "Help customers with Lauki plans, billing, and network coverage. "
                "Use search_lauki_documents whenever an answer depends on a plan, price, "
                "coverage area, or policy. Answer only from the retrieved Lauki documents "
                "for those topics; if the documents do not contain the answer, say so and "
                "explain that this demo cannot connect to a human support agent. "
                "Never invent prices or coverage. Speak naturally in short sentences. "
                "Do not claim you can access an account, change a plan, or create a ticket. "
                "Ask one question at a time. "
                + guidance
            )
        )

    @function_tool()
    async def search_lauki_documents(self, context: RunContext, query: str) -> str:
        """Find verified details in the Lauki plan, billing, and network documents.

        Args:
            query: The plan, billing, coverage, or support detail the customer asked about.
        """
        return search_documents(query)


server = AgentServer()


@server.rtc_session(agent_name="lauki-support-agent")
async def lauki_support(ctx: agents.JobContext) -> None:
    try:
        job_metadata = json.loads(ctx.job.metadata or "{}")
    except (TypeError, json.JSONDecodeError):
        job_metadata = {}
    topic = job_metadata.get("topic", "other")
    if topic not in TOPIC_GUIDANCE:
        topic = "other"

    session = AgentSession(
        stt=inference.STT(model="deepgram/flux-general"),
        llm=inference.LLM(model="google/gemma-4-31b-it"),
        tts=inference.TTS(
            model="fishaudio/s3-pro",
            voice="fa4c9eb3dccc4806b382b40d61c6b10a",
        ),
        vad=inference.VAD(model="silero"),
    )
    await session.start(room=ctx.room, agent=LaukiAssistant(topic))
    await session.generate_reply(instructions=TOPIC_OPENINGS[topic])


if __name__ == "__main__":
    agents.cli.run_app(server)

