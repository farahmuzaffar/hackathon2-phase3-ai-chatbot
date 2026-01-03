# Phase III: AI-Powered Todo Chatbot

This project implements an AI-powered todo chatbot that connects to the Phase II backend through an MCP (Model Context Protocol) server.

## Architecture

The system consists of three main components:

1. **AI Agent**: Interprets natural language commands and translates them into MCP tool calls
2. **MCP Server**: Exposes todo management capabilities as tools for the AI agent
3. **Phase II Backend**: Existing FastAPI backend with JWT authentication and task CRUD APIs

## Prerequisites

- Python 3.8+
- Phase II backend running (assumed to be available at `http://localhost:8000`)

## Setup

### MCP Server

1. Navigate to the `mcp-server` directory:
   ```bash
   cd mcp-server
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set environment variables:
   ```bash
   export PHASE_II_BACKEND_URL=http://localhost:8000  # URL of your Phase II backend
   ```

4. Run the server:
   ```bash
   python server.py
   ```
   
   The server will start on `http://localhost:8001`

### AI Agent

1. Navigate to the `ai-agent` directory:
   ```bash
   cd ai-agent
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set environment variables:
   ```bash
   export MCP_SERVER_URL=http://localhost:8001  # URL of your MCP server
   export JWT_TOKEN=your-jwt-token-here        # Valid JWT token from Phase II backend
   ```

4. Run the agent:
   ```bash
   python agent.py
   ```

## Usage

Once both the MCP server and AI agent are running, you can interact with the chatbot using natural language commands:

- "Add a task to buy groceries" - Creates a new task
- "Show me my tasks" - Lists all tasks
- "Mark the grocery task as completed" - Marks a task as completed
- "Update my meeting task to tomorrow" - Updates a task
- "Delete the old task" - Deletes a task

## MCP Tools

The MCP server exposes the following tools:

- `create_task`: Creates a new task
- `list_tasks`: Retrieves tasks with optional filtering
- `update_task`: Updates an existing task
- `delete_task`: Deletes a task
- `complete_task`: Marks a task as completed

## Security

- All communication between components is secured with JWT tokens
- The AI agent must provide a valid JWT token with each MCP tool call
- The MCP server validates tokens before forwarding requests to the backend
- No direct database access is allowed from the AI agent or MCP server

## Troubleshooting

- Ensure the Phase II backend is running before starting the MCP server
- Verify that JWT tokens are valid and not expired
- Check that environment variables are properly set
- Review logs for error details