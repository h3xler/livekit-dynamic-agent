# LiveKit Dynamic Agent

A dynamic voice AI agent that fetches its configuration from the LiveKit Dashboard API at runtime.

## Features

- **Dynamic Configuration**: Reads agent settings from Dashboard API when joining a room
- **Multi-Provider Support**: Google Gemini, OpenAI, (Anthropic planned)
- **Room Metadata Integration**: Automatically uses `agent_id` from room metadata
- **Fallback Support**: Uses default configuration if Dashboard is unavailable

## How It Works

1. Agent worker registers with LiveKit server
2. When a new room is created, the agent receives a job request
3. Agent checks room metadata for `agent_id`
4. Fetches configuration from Dashboard API (`/api/agents/{agent_id}`)
5. Initializes the appropriate model with the fetched config
6. Uses system_prompt and session_prompt from the config

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LIVEKIT_URL` | LiveKit server WebSocket URL | Required |
| `LIVEKIT_API_KEY` | LiveKit API key | Required |
| `LIVEKIT_API_SECRET` | LiveKit API secret | Required |
| `DASHBOARD_API_URL` | URL of the Dashboard API | `http://livekit_dashboard:8000` |
| `GOOGLE_API_KEY` | Google Gemini API key | Required for Google |
| `OPENAI_API_KEY` | OpenAI API key | Required for OpenAI |
| `DEFAULT_MODEL` | Fallback model | `gemini-2.5-flash-native-audio-preview` |
| `DEFAULT_VOICE` | Fallback voice | `Zephyr` |
| `DEFAULT_SYSTEM_PROMPT` | Fallback system prompt | "You are a helpful assistant..." |

## Docker Compose

Replace your existing `livekit_agent` service with:

```yaml
livekit_agent:
  build:
    context: https://github.com/YOUR_USERNAME/livekit-dynamic-agent.git
    dockerfile: Dockerfile
  environment:
    - LIVEKIT_URL=https://livekit.marslogistics.com
    - LIVEKIT_API_KEY=devkey
    - LIVEKIT_API_SECRET=secret
    - GOOGLE_API_KEY=your_google_api_key
    - DASHBOARD_API_URL=http://livekit_dashboard:8000
  depends_on:
    - livekit
    - livekit_dashboard
  restart: always
```

## Local Development

```bash
# Install dependencies
uv sync

# Download model files
uv run python src/agent.py download-files

# Run the agent
uv run python src/agent.py start
```
