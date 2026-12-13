"""Compatibility entry point for older local run instructions."""

from livekit.agents import cli

from voiceagent.main import server


if __name__ == "__main__":
    cli.run_app(server)
