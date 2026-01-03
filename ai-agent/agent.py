"""
AI Agent for Phase III AI-Powered Todo Chatbot

This agent interprets natural language commands and translates them into
MCP tool calls to manage todo tasks through the MCP server.
"""
import os
import json
import logging
import asyncio
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta
import openai
from pydantic import BaseModel, Field


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Task(BaseModel):
    id: str
    description: str
    completed: bool = False
    due_date: Optional[str] = None
    priority: str = "medium"


class TodoChatAgent:
    def __init__(self, mcp_server_url: str, token: str):
        """
        Initialize the AI agent with MCP server connection details
        """
        self.mcp_server_url = mcp_server_url
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        # Initialize OpenAI client (or compatible alternative)
        # For this implementation, we'll use a mock approach since we don't have actual OpenAI credentials
        # In a real implementation, you would initialize the OpenAI client here
        self.client = None  # Placeholder - would be openai.OpenAI() in real implementation

        # Intent patterns for natural language understanding
        self.intent_patterns = {
            "create_task": [
                r"add.*task.*",
                r"create.*task.*",
                r"new.*task.*",
                r"i need to.*",
                r"remind me to.*",
                r"schedul.*",
                r"make a note.*"
            ],
            "list_tasks": [
                r"show.*task",
                r"what.*to do",
                r"my.*list",
                r"display.*task",
                r"list.*task",
                r"view.*task"
            ],
            "update_task": [
                r"update.*task",
                r"change.*task",
                r"modify.*task",
                r"edit.*task",
                r"adjust.*task"
            ],
            "delete_task": [
                r"delete.*task",
                r"remove.*task",
                r"cancel.*task",
                r"get rid of.*task"
            ],
            "complete_task": [
                r"complete.*task",
                r"finish.*task",
                r"done.*task",
                r"mark.*done",
                r"check off.*",
                r"accomplish.*task"
            ]
        }

        # Priority keywords
        self.priority_keywords = {
            "high": ["high", "urgent", "asap", "important", "critical", "priority"],
            "low": ["low", "later", "whenever", "optional", "not urgent"]
        }

    async def process_message(self, user_message: str) -> str:
        """
        Process a user message and return an appropriate response
        """
        try:
            # Identify intent from user message
            intent = self.identify_intent(user_message)

            if intent == "create_task":
                return await self.handle_create_task(user_message)
            elif intent == "list_tasks":
                return await self.handle_list_tasks(user_message)
            elif intent == "update_task":
                return await self.handle_update_task(user_message)
            elif intent == "delete_task":
                return await self.handle_delete_task(user_message)
            elif intent == "complete_task":
                return await self.handle_complete_task(user_message)
            else:
                return "I didn't understand that. You can ask me to add, list, update, delete, or complete tasks."

        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            return f"Sorry, I encountered an error processing your request: {str(e)}"

    def identify_intent(self, message: str) -> str:
        """
        Identify the user's intent from their message
        """
        message_lower = message.lower()

        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower):
                    return intent

        # If no specific intent is found, return a default
        return "unknown"

    def extract_task_description(self, message: str) -> str:
        """
        Extract the task description from a user message
        """
        # Remove common prefixes that indicate task creation
        prefixes = [
            r"add.*task.*to\s+",
            r"create.*task.*to\s+",
            r"new.*task.*to\s+",
            r"i need to\s+",
            r"remind me to\s+",
            r"schedule.*to\s+",
            r"make a note.*to\s+",
            r"add\s+",
            r"create\s+",
            r"schedule\s+"
        ]

        message_clean = message.lower().strip()

        for prefix in prefixes:
            match = re.match(prefix, message_clean)
            if match:
                message_clean = message_clean[match.end():]
                break

        # Remove common suffixes
        suffixes = [r"\s+for.*tomorrow", r"\s+by.*", r"\s+on.*", r"\s+at.*"]
        for suffix in suffixes:
            message_clean = re.sub(suffix, "", message_clean)

        return message_clean.strip()

    def extract_priority(self, message: str) -> str:
        """
        Extract priority level from message
        """
        message_lower = message.lower()

        for priority, keywords in self.priority_keywords.items():
            for keyword in keywords:
                if keyword in message_lower:
                    return priority

        # Default to medium priority
        return "medium"

    def extract_date(self, message: str) -> Optional[str]:
        """
        Extract date from message using regex patterns
        """
        # Pattern for dates in various formats
        date_patterns = [
            r"on (\d{1,2}/\d{1,2}/\d{4})",  # MM/DD/YYYY
            r"on (\d{4}-\d{2}-\d{2})",      # YYYY-MM-DD
            r"by (\d{1,2}/\d{1,2}/\d{4})",
            r"by (\d{4}-\d{2}-\d{2})",
            r"for (\d{1,2}/\d{1,2}/\d{4})",
            r"for (\d{4}-\d{2}-\d{2})",
            r"tomorrow",
            r"next week",
            r"next month"
        ]

        message_lower = message.lower()

        for pattern in date_patterns:
            match = re.search(pattern, message_lower)
            if match:
                date_str = match.group(1) if match.group(1) else match.group(0)

                # Handle special cases like "tomorrow"
                if date_str == "tomorrow":
                    tomorrow = date.today() + timedelta(days=1)
                    return tomorrow.isoformat()
                elif date_str == "next week":
                    next_week = date.today() + timedelta(weeks=1)
                    return next_week.isoformat()
                elif date_str == "next month":
                    # Simple implementation - add 30 days
                    next_month = date.today() + timedelta(days=30)
                    return next_month.isoformat()

                # Validate and return the date
                try:
                    # Convert MM/DD/YYYY to YYYY-MM-DD if needed
                    if "/" in date_str:
                        parts = date_str.split("/")
                        if len(parts) == 3:
                            month, day, year = parts
                            # Ensure two-digit formatting
                            month = month.zfill(2)
                            day = day.zfill(2)
                            date_str = f"{year}-{month}-{day}"

                    # Validate the date format
                    datetime.fromisoformat(date_str)
                    return date_str
                except ValueError:
                    continue  # Try next pattern

        return None

    async def call_mcp_tool(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call an MCP tool via HTTP request to the MCP server
        """
        import httpx

        tool_url = f"{self.mcp_server_url}/mcp/tools/{tool_name}"

        # Add the token to the parameters
        params_with_token = {**params, "token": self.token}

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(tool_url, json=params_with_token, headers=self.headers)

                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"MCP tool call failed: {response.status_code} - {response.text}")
                    return {
                        "success": False,
                        "error": f"MCP tool call failed with status {response.status_code}",
                        "code": "MCP_ERROR"
                    }
        except Exception as e:
            logger.error(f"Error calling MCP tool: {str(e)}")
            return {
                "success": False,
                "error": f"Error calling MCP tool: {str(e)}",
                "code": "CONNECTION_ERROR"
            }

    async def handle_create_task(self, message: str) -> str:
        """
        Handle create task intent
        """
        # Extract task details from message
        description = self.extract_task_description(message)
        priority = self.extract_priority(message)
        due_date = self.extract_date(message)

        if not description:
            return "Could you please provide more details about the task you want to add?"

        # Call the create_task MCP tool
        params = {
            "description": description,
            "priority": priority
        }

        if due_date:
            params["due_date"] = due_date

        result = await self.call_mcp_tool("create_task", params)

        if result.get("success"):
            return f"I've added '{description}' to your task list."
        else:
            error = result.get("error", "Unknown error")
            return f"Sorry, I couldn't add the task: {error}"

    async def handle_list_tasks(self, message: str) -> str:
        """
        Handle list tasks intent
        """
        # Determine if user wants all tasks or just incomplete ones
        completed_filter = None
        if "completed" in message.lower():
            completed_filter = True
        elif "incomplete" in message.lower() or "not done" in message.lower():
            completed_filter = False

        # Call the list_tasks MCP tool
        params = {}
        if completed_filter is not None:
            params["completed"] = completed_filter

        result = await self.call_mcp_tool("list_tasks", params)

        if result.get("success"):
            tasks = result.get("tasks", [])
            if not tasks:
                return "You don't have any tasks on your list."

            # Format the task list for the user
            task_list = []
            for i, task in enumerate(tasks, 1):
                status = "✓" if task.get("completed") else "○"
                due_info = f" (due: {task.get('due_date')})" if task.get('due_date') else ""
                priority_info = f" [{task.get('priority', 'medium')}] " if task.get('priority') else " "

                task_list.append(f"{i}. {status}{priority_info}{task.get('description')}{due_info}")

            return "Here are your tasks:\n" + "\n".join(task_list)
        else:
            error = result.get("error", "Unknown error")
            return f"Sorry, I couldn't retrieve your tasks: {error}"

    async def handle_update_task(self, message: str) -> str:
        """
        Handle update task intent
        """
        # Extract task ID and new details
        # This is a simplified implementation - in a real system, you'd need more sophisticated NLU
        task_id = self.extract_task_id(message)
        new_description = self.extract_task_description(message)
        new_priority = self.extract_priority(message)
        new_due_date = self.extract_date(message)

        if not task_id:
            # If no specific task ID is provided, we might need to list tasks first
            # For simplicity in this implementation, we'll ask the user to be more specific
            return "Please specify which task you want to update by mentioning its name or number."

        # Prepare update parameters
        params = {"task_id": task_id}
        if new_description:
            params["description"] = new_description
        if new_priority != "medium":  # Only update if priority is specified
            params["priority"] = new_priority
        if new_due_date:
            params["due_date"] = new_due_date

        result = await self.call_mcp_tool("update_task", params)

        if result.get("success"):
            return f"I've updated the task with ID {task_id}."
        else:
            error = result.get("error", "Unknown error")
            return f"Sorry, I couldn't update the task: {error}"

    async def handle_delete_task(self, message: str) -> str:
        """
        Handle delete task intent
        """
        # Extract task ID
        task_id = self.extract_task_id(message)

        if not task_id:
            return "Please specify which task you want to delete by mentioning its name or number."

        # Call the delete_task MCP tool
        params = {"task_id": task_id}
        result = await self.call_mcp_tool("delete_task", params)

        if result.get("success"):
            return f"I've deleted the task with ID {task_id}."
        else:
            error = result.get("error", "Unknown error")
            return f"Sorry, I couldn't delete the task: {error}"

    async def handle_complete_task(self, message: str) -> str:
        """
        Handle complete task intent
        """
        # Extract task ID
        task_id = self.extract_task_id(message)

        if not task_id:
            return "Please specify which task you want to mark as completed by mentioning its name or number."

        # Call the complete_task MCP tool
        params = {"task_id": task_id}
        result = await self.call_mcp_tool("complete_task", params)

        if result.get("success"):
            return f"I've marked the task with ID {task_id} as completed."
        else:
            error = result.get("error", "Unknown error")
            return f"Sorry, I couldn't mark the task as completed: {error}"

    def extract_task_id(self, message: str) -> Optional[str]:
        """
        Extract task ID from message (simplified implementation)
        In a real implementation, this would be more sophisticated
        """
        # Look for numeric IDs in the message
        id_match = re.search(r'\b(\d+)\b', message)
        if id_match:
            return id_match.group(1)

        # Look for specific task names (simplified approach)
        # In a real implementation, you would match against known task names
        return None


# Example usage
async def main():
    # Example configuration
    mcp_server_url = os.getenv("MCP_SERVER_URL", "http://localhost:8001")
    token = os.getenv("JWT_TOKEN", "your-jwt-token-here")

    agent = TodoChatAgent(mcp_server_url, token)

    # Example interactions
    print("Todo Chatbot Agent - Type 'quit' to exit")

    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ['quit', 'exit', 'bye']:
            break

        response = await agent.process_message(user_input)
        print(f"Bot: {response}")


if __name__ == "__main__":
    import asyncio
    from datetime import timedelta

    asyncio.run(main())