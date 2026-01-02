"""
LiveKit Dynamic Agent - Fetches configuration from Dashboard API
Supports multiple model providers: Google Gemini, OpenAI, Anthropic
"""

import asyncio
import json
import logging
import os
import httpx
from livekit import agents, rtc
from livekit.agents import JobContext, WorkerOptions, AgentSession, Agent
from livekit.plugins import silero

logger = logging.getLogger("dynamic-agent")

# Dashboard API URL - set via environment variable
DASHBOARD_API_URL = os.environ.get("DASHBOARD_API_URL", "http://livekit_dashboard:8000")


class DynamicAssistant(Agent):
    """Agent that uses configuration from Dashboard"""
    
    def __init__(self, instructions: str = "You are a helpful assistant.") -> None:
        super().__init__(instructions=instructions)


async def fetch_agent_config(agent_id: str = None) -> dict:
    """Fetch agent configuration from Dashboard API"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            if agent_id:
                url = f"{DASHBOARD_API_URL}/api/agents/{agent_id}"
            else:
                url = f"{DASHBOARD_API_URL}/api/agents/default"
            
            response = await client.get(url)
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"Failed to fetch agent config: {response.status_code}")
                return None
    except Exception as e:
        logger.error(f"Error fetching agent config: {e}")
        return None


def get_default_config() -> dict:
    """Return default configuration if Dashboard is unavailable"""
    return {
        "id": "default",
        "name": "Default Agent",
        "model_provider": "google",
        "model": os.environ.get("DEFAULT_MODEL", "gemini-2.5-flash-native-audio-preview"),
        "voice": os.environ.get("DEFAULT_VOICE", "Zephyr"),
        "system_prompt": os.environ.get("DEFAULT_SYSTEM_PROMPT", "You are a helpful assistant. Keep responses brief and clear."),
        "session_prompt": os.environ.get("DEFAULT_SESSION_PROMPT", "Hello! How can I help you today?"),
        "temperature": float(os.environ.get("DEFAULT_TEMPERATURE", "0.6")),
        "noise_cancellation": True,
    }


def create_model_from_config(config: dict):
    """Create the appropriate model based on provider in config"""
    provider = config.get("model_provider", "google")
    model_name = config.get("model", "gemini-2.5-flash-native-audio-preview")
    voice = config.get("voice", "Zephyr")
    system_prompt = config.get("system_prompt", "You are a helpful assistant.")
    temperature = config.get("temperature", 0.6)
    
    if provider == "google":
        from livekit.plugins import google
        from google.genai import types
        
        return google.realtime.RealtimeModel(
            model=model_name,
            voice=voice,
            instructions=system_prompt,
            temperature=temperature,
            thinking_config=types.ThinkingConfig(include_thoughts=False),
        )
    
    elif provider == "openai":
        from livekit.plugins import openai
        
        return openai.realtime.RealtimeModel(
            model=model_name,
            voice=voice,
            instructions=system_prompt,
            temperature=temperature,
        )
    
    elif provider == "anthropic":
        # Anthropic doesn't have realtime yet, fallback to TTS pipeline
        from livekit.plugins import anthropic
        logger.warning("Anthropic realtime not available, using default Google model")
        from livekit.plugins import google
        from google.genai import types
        
        return google.realtime.RealtimeModel(
            model="gemini-2.5-flash-native-audio-preview",
            voice="Zephyr",
            instructions=system_prompt,
            temperature=temperature,
            thinking_config=types.ThinkingConfig(include_thoughts=False),
        )
    
    else:
        # Default to Google
        from livekit.plugins import google
        from google.genai import types
        
        logger.warning(f"Unknown provider {provider}, using Google Gemini")
        return google.realtime.RealtimeModel(
            model="gemini-2.5-flash-native-audio-preview",
            voice="Zephyr",
            instructions=system_prompt,
            temperature=temperature,
            thinking_config=types.ThinkingConfig(include_thoughts=False),
        )


def prewarm(proc: agents.JobProcess):
    """Preload VAD model"""
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    """Main entrypoint - fetches config dynamically and creates agent"""
    await ctx.connect()
    logger.info(f"Connected to room: {ctx.room.name}")
    
    # Extract agent_id from room metadata
    agent_id = None
    config = None
    
    try:
        if ctx.room.metadata:
            metadata = json.loads(ctx.room.metadata)
            agent_id = metadata.get("agent_id")
            logger.info(f"Found agent_id in room metadata: {agent_id}")
    except json.JSONDecodeError:
        logger.warning("Could not parse room metadata")
    
    # Fetch configuration from Dashboard
    if agent_id:
        config = await fetch_agent_config(agent_id)
        if config:
            logger.info(f"Using agent config: {config.get('name', 'Unknown')}")
    
    # Fallback to default agent or default config
    if not config:
        config = await fetch_agent_config()  # Try default agent
    
    if not config:
        logger.warning("Could not fetch config from Dashboard, using default")
        config = get_default_config()
    
    # Create model based on config
    try:
        model = create_model_from_config(config)
    except Exception as e:
        logger.error(f"Error creating model: {e}")
        # Fallback to default
        config = get_default_config()
        model = create_model_from_config(config)
    
    # Create agent session
    session = AgentSession(
        llm=model,
        vad=ctx.proc.userdata["vad"]
    )
    
    # Create assistant with system prompt
    assistant = DynamicAssistant(
        instructions=config.get("system_prompt", "You are a helpful assistant.")
    )
    
    # Start the agent
    await session.start(room=ctx.room, agent=assistant)
    
    # Send session prompt (greeting)
    session_prompt = config.get("session_prompt", "Hello! How can I help you today?")
    if session_prompt:
        await session.generate_reply(instructions=session_prompt)
    
    logger.info(f"Agent '{config.get('name', 'Dynamic')}' started successfully")


if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
    )
