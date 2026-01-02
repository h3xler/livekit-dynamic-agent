#!/bin/bash

echo "Starting LiveKit Dynamic Agent..."
echo "Dashboard API URL: ${DASHBOARD_API_URL:-http://livekit_dashboard:8000}"

# Start the agent
uv run python src/agent.py start
