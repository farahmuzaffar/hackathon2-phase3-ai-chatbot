"""
MCP Server for Phase III AI-Powered Todo Chatbot

This server implements the Model Context Protocol (MCP) tools that allow
the AI agent to interact with the Phase II backend for todo management operations.
"""
import os
import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import httpx
import jwt


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Todo Chatbot MCP Server", version="1.0.0")

# Security scheme for JWT
security = HTTPBearer()

# Get backend URL from environment or use default
BACKEND_URL = os.getenv("PHASE_II_BACKEND_URL", "http://localhost:8000")


async def validate_token(token: str) -> Dict[str, Any]:
    """
    Validate the JWT token with the Phase II backend
    In a real implementation, this would call the backend's validation endpoint
    For now, we'll just decode the token without verification for demo purposes
    """
    try:
        # In a real implementation, you would verify the token with the secret
        # payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        
        # For this demo, we'll just verify it's properly formatted
        # In production, you should validate with the actual secret
        payload = jwt.decode(token, options={"verify_signature": False})
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def make_backend_request(method: str, endpoint: str, token: str, json_data: Optional[Dict] = None):
    """
    Helper function to make requests to the Phase II backend
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            if method.upper() == "GET":
                response = await client.get(f"{BACKEND_URL}{endpoint}", headers=headers)
            elif method.upper() == "POST":
                response = await client.post(f"{BACKEND_URL}{endpoint}", headers=headers, json=json_data)
            elif method.upper() == "PUT":
                response = await client.put(f"{BACKEND_URL}{endpoint}", headers=headers, json=json_data)
            elif method.upper() == "DELETE":
                response = await client.delete(f"{BACKEND_URL}{endpoint}", headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
                
            # Log the response for debugging
            logger.info(f"Backend response: {response.status_code} for {method} {endpoint}")
            
            return response
        except httpx.RequestError as e:
            logger.error(f"Request error to backend: {str(e)}")
            raise HTTPException(status_code=502, detail=f"Backend request failed: {str(e)}")
        except httpx.TimeoutException:
            logger.error("Request timeout to backend")
            raise HTTPException(status_code=504, detail="Backend request timeout")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.post("/mcp/tools/create_task")
async def create_task(
    description: str,
    due_date: Optional[str] = None,
    priority: Optional[str] = "medium",
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """
    MCP tool to create a new task
    """
    try:
        # Validate token
        await validate_token(token.credentials)
        
        # Validate input parameters
        if not description or not description.strip():
            return {"success": False, "error": "Task description is required", "code": "VALIDATION_ERROR"}
        
        # Prepare request data
        request_data = {
            "description": description.strip(),
            "completed": False
        }
        
        if due_date:
            # Validate date format
            try:
                datetime.fromisoformat(due_date.replace('Z', '+00:00'))
                request_data["due_date"] = due_date
            except ValueError:
                return {"success": False, "error": "Invalid date format. Use ISO 8601 format.", "code": "VALIDATION_ERROR"}
        
        if priority and priority.lower() in ["low", "medium", "high"]:
            request_data["priority"] = priority.lower()
        elif priority:
            return {"success": False, "error": "Priority must be low, medium, or high", "code": "VALIDATION_ERROR"}
        
        # Make request to backend
        response = await make_backend_request("POST", "/api/tasks", token.credentials, request_data)
        
        if response.status_code == 200 or response.status_code == 201:
            response_data = response.json()
            return {
                "success": True,
                "task_id": response_data.get("id"),
                "message": "Task created successfully"
            }
        else:
            # Handle backend error
            try:
                error_detail = response.json()
            except:
                error_detail = {"detail": "Unknown error from backend"}
            
            logger.error(f"Backend error creating task: {error_detail}")
            return {
                "success": False,
                "error": f"Backend error: {error_detail.get('detail', 'Unknown error')}",
                "code": "BACKEND_ERROR"
            }
            
    except HTTPException as e:
        logger.error(f"HTTP Exception in create_task: {e.detail}")
        return {
            "success": False,
            "error": e.detail,
            "code": "AUTH_ERROR" if e.status_code == 401 else "BACKEND_ERROR"
        }
    except Exception as e:
        logger.error(f"Unexpected error in create_task: {str(e)}")
        return {
            "success": False,
            "error": f"Internal server error: {str(e)}",
            "code": "INTERNAL_ERROR"
        }


@app.post("/mcp/tools/list_tasks")
async def list_tasks(
    completed: Optional[bool] = None,
    priority: Optional[str] = None,
    due_after: Optional[str] = None,
    due_before: Optional[str] = None,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """
    MCP tool to list tasks with optional filtering
    """
    try:
        # Validate token
        await validate_token(token.credentials)
        
        # Validate priority if provided
        if priority and priority.lower() not in ["low", "medium", "high"]:
            return {
                "success": False,
                "error": "Priority must be low, medium, or high",
                "code": "VALIDATION_ERROR"
            }
        
        # Validate dates if provided
        if due_after:
            try:
                datetime.fromisoformat(due_after.replace('Z', '+00:00'))
            except ValueError:
                return {
                    "success": False,
                    "error": "Invalid due_after date format. Use ISO 8601 format.",
                    "code": "VALIDATION_ERROR"
                }
        
        if due_before:
            try:
                datetime.fromisoformat(due_before.replace('Z', '+00:00'))
            except ValueError:
                return {
                    "success": False,
                    "error": "Invalid due_before date format. Use ISO 8601 format.",
                    "code": "VALIDATION_ERROR"
                }
        
        # Build query parameters
        params = {}
        if completed is not None:
            params["completed"] = str(completed).lower()
        if priority:
            params["priority"] = priority.lower()
        if due_after:
            params["due_after"] = due_after
        if due_before:
            params["due_before"] = due_before
        
        # Build query string
        query_string = "&".join([f"{key}={value}" for key, value in params.items()])
        endpoint = f"/api/tasks"
        if query_string:
            endpoint += f"?{query_string}"
        
        # Make request to backend
        response = await make_backend_request("GET", endpoint, token.credentials)
        
        if response.status_code == 200:
            tasks = response.json()
            return {
                "success": True,
                "tasks": tasks
            }
        else:
            # Handle backend error
            try:
                error_detail = response.json()
            except:
                error_detail = {"detail": "Unknown error from backend"}
            
            logger.error(f"Backend error listing tasks: {error_detail}")
            return {
                "success": False,
                "error": f"Backend error: {error_detail.get('detail', 'Unknown error')}",
                "code": "BACKEND_ERROR"
            }
            
    except HTTPException as e:
        logger.error(f"HTTP Exception in list_tasks: {e.detail}")
        return {
            "success": False,
            "error": e.detail,
            "code": "AUTH_ERROR" if e.status_code == 401 else "BACKEND_ERROR"
        }
    except Exception as e:
        logger.error(f"Unexpected error in list_tasks: {str(e)}")
        return {
            "success": False,
            "error": f"Internal server error: {str(e)}",
            "code": "INTERNAL_ERROR"
        }


@app.post("/mcp/tools/update_task")
async def update_task(
    task_id: str,
    description: Optional[str] = None,
    due_date: Optional[str] = None,
    priority: Optional[str] = None,
    completed: Optional[bool] = None,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """
    MCP tool to update an existing task
    """
    try:
        # Validate token
        await validate_token(token.credentials)
        
        # Validate task_id
        if not task_id:
            return {"success": False, "error": "Task ID is required", "code": "VALIDATION_ERROR"}
        
        # Validate priority if provided
        if priority and priority.lower() not in ["low", "medium", "high"]:
            return {
                "success": False,
                "error": "Priority must be low, medium, or high",
                "code": "VALIDATION_ERROR"
            }
        
        # Validate date if provided
        if due_date:
            try:
                datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            except ValueError:
                return {
                    "success": False,
                    "error": "Invalid date format. Use ISO 8601 format.",
                    "code": "VALIDATION_ERROR"
                }
        
        # Prepare update data
        update_data = {}
        if description is not None:
            update_data["description"] = description.strip() if description.strip() else None
        if due_date is not None:
            update_data["due_date"] = due_date
        if priority is not None:
            update_data["priority"] = priority.lower()
        if completed is not None:
            update_data["completed"] = completed
        
        # Make request to backend
        response = await make_backend_request("PUT", f"/api/tasks/{task_id}", token.credentials, update_data)
        
        if response.status_code == 200:
            return {
                "success": True,
                "message": "Task updated successfully"
            }
        elif response.status_code == 404:
            return {
                "success": False,
                "error": "Task not found",
                "code": "NOT_FOUND_ERROR"
            }
        else:
            # Handle backend error
            try:
                error_detail = response.json()
            except:
                error_detail = {"detail": "Unknown error from backend"}
            
            logger.error(f"Backend error updating task: {error_detail}")
            return {
                "success": False,
                "error": f"Backend error: {error_detail.get('detail', 'Unknown error')}",
                "code": "BACKEND_ERROR"
            }
            
    except HTTPException as e:
        logger.error(f"HTTP Exception in update_task: {e.detail}")
        return {
            "success": False,
            "error": e.detail,
            "code": "AUTH_ERROR" if e.status_code == 401 else "BACKEND_ERROR"
        }
    except Exception as e:
        logger.error(f"Unexpected error in update_task: {str(e)}")
        return {
            "success": False,
            "error": f"Internal server error: {str(e)}",
            "code": "INTERNAL_ERROR"
        }


@app.post("/mcp/tools/delete_task")
async def delete_task(
    task_id: str,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """
    MCP tool to delete a task
    """
    try:
        # Validate token
        await validate_token(token.credentials)
        
        # Validate task_id
        if not task_id:
            return {"success": False, "error": "Task ID is required", "code": "VALIDATION_ERROR"}
        
        # Make request to backend
        response = await make_backend_request("DELETE", f"/api/tasks/{task_id}", token.credentials)
        
        if response.status_code == 200:
            return {
                "success": True,
                "message": "Task deleted successfully"
            }
        elif response.status_code == 404:
            return {
                "success": False,
                "error": "Task not found",
                "code": "NOT_FOUND_ERROR"
            }
        else:
            # Handle backend error
            try:
                error_detail = response.json()
            except:
                error_detail = {"detail": "Unknown error from backend"}
            
            logger.error(f"Backend error deleting task: {error_detail}")
            return {
                "success": False,
                "error": f"Backend error: {error_detail.get('detail', 'Unknown error')}",
                "code": "BACKEND_ERROR"
            }
            
    except HTTPException as e:
        logger.error(f"HTTP Exception in delete_task: {e.detail}")
        return {
            "success": False,
            "error": e.detail,
            "code": "AUTH_ERROR" if e.status_code == 401 else "BACKEND_ERROR"
        }
    except Exception as e:
        logger.error(f"Unexpected error in delete_task: {str(e)}")
        return {
            "success": False,
            "error": f"Internal server error: {str(e)}",
            "code": "INTERNAL_ERROR"
        }


@app.post("/mcp/tools/complete_task")
async def complete_task(
    task_id: str,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """
    MCP tool to mark a task as completed
    """
    try:
        # Validate token
        await validate_token(token.credentials)
        
        # Validate task_id
        if not task_id:
            return {"success": False, "error": "Task ID is required", "code": "VALIDATION_ERROR"}
        
        # Make request to backend - we'll update the task to set completed=true
        update_data = {"completed": True}
        response = await make_backend_request("PUT", f"/api/tasks/{task_id}", token.credentials, update_data)
        
        if response.status_code == 200:
            return {
                "success": True,
                "message": "Task marked as completed"
            }
        elif response.status_code == 404:
            return {
                "success": False,
                "error": "Task not found",
                "code": "NOT_FOUND_ERROR"
            }
        else:
            # Handle backend error
            try:
                error_detail = response.json()
            except:
                error_detail = {"detail": "Unknown error from backend"}
            
            logger.error(f"Backend error completing task: {error_detail}")
            return {
                "success": False,
                "error": f"Backend error: {error_detail.get('detail', 'Unknown error')}",
                "code": "BACKEND_ERROR"
            }
            
    except HTTPException as e:
        logger.error(f"HTTP Exception in complete_task: {e.detail}")
        return {
            "success": False,
            "error": e.detail,
            "code": "AUTH_ERROR" if e.status_code == 401 else "BACKEND_ERROR"
        }
    except Exception as e:
        logger.error(f"Unexpected error in complete_task: {str(e)}")
        return {
            "success": False,
            "error": f"Internal server error: {str(e)}",
            "code": "INTERNAL_ERROR"
        }


# Additional endpoints for MCP protocol compliance
@app.get("/.well-known/mcp/tools")
async def list_tools():
    """
    MCP protocol endpoint to list available tools
    """
    return {
        "tools": [
            {
                "name": "create_task",
                "description": "Creates a new task in the user's todo list"
            },
            {
                "name": "list_tasks",
                "description": "Retrieves the user's tasks with optional filtering"
            },
            {
                "name": "update_task",
                "description": "Updates an existing task's properties"
            },
            {
                "name": "delete_task",
                "description": "Deletes a task from the user's todo list"
            },
            {
                "name": "complete_task",
                "description": "Marks a task as completed"
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)