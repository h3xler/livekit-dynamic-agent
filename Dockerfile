FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install uv package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app
COPY . .

# Install dependencies and download model files
RUN uv sync
RUN uv run python src/agent.py download-files

# Make entrypoint executable
RUN chmod +x entrypoint.sh

# Run the agent
ENTRYPOINT ["./entrypoint.sh"]
