"""LiveKit CLI entry point for the hosted agent."""

from livekit.agents import cli

from voiceagent.main import server


if __name__ == "__main__":
    cli.run_app(server)

