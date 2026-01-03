# MCP Tools Specification

## Purpose

This specification defines the Model Context Protocol (MCP) tools that enable the AI agent to interact with the Phase II backend for todo management operations. These tools serve as the exclusive interface between the AI agent and the backend system.

## MCP Server Requirements

- The MCP server must implement the MCP protocol specification
- All tools must validate inputs before making backend calls
- Proper error handling and response formatting required
- JWT token management for authenticated backend communication
- No direct database access - all operations must go through Phase II HTTP endpoints

## Tool Specifications

### 1. create_task

**Purpose**: Creates a new task in the user's todo list

**Input Parameters**:
- `description` (string, required): The task description
- `due_date` (string, optional): Due date in ISO 8601 format (YYYY-MM-DD)
- `priority` (string, optional): Priority level (low, medium, high)
- `token` (string, required): JWT authentication token

**Example Request**:
```json
{
  "description": "Buy groceries",
  "due_date": "2023-12-25",
  "priority": "medium",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response**:
- Success: `{ "success": true, "task_id": "12345", "message": "Task created successfully" }`
- Error: `{ "success": false, "error": "Error message" }`

**Backend Endpoint**: POST `/api/tasks` to Phase II backend
**Authentication**: Bearer token in Authorization header

### 2. list_tasks

**Purpose**: Retrieves the user's tasks with optional filtering

**Input Parameters**:
- `token` (string, required): JWT authentication token
- `completed` (boolean, optional): Filter by completion status
- `priority` (string, optional): Filter by priority (low, medium, high)
- `due_after` (string, optional): Filter tasks due after date (YYYY-MM-DD)
- `due_before` (string, optional): Filter tasks due before date (YYYY-MM-DD)

**Example Request**:
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "completed": false,
  "priority": "high"
}
```

**Response**:
- Success: `{ "success": true, "tasks": [{"id": "1", "description": "Task 1", "completed": false, "due_date": "2023-12-25", "priority": "high"}] }`
- Error: `{ "success": false, "error": "Error message" }`

**Backend Endpoint**: GET `/api/tasks` to Phase II backend
**Authentication**: Bearer token in Authorization header

### 3. update_task

**Purpose**: Updates an existing task's properties

**Input Parameters**:
- `task_id` (string, required): The ID of the task to update
- `description` (string, optional): New task description
- `due_date` (string, optional): New due date in ISO 8601 format
- `priority` (string, optional): New priority level (low, medium, high)
- `completed` (boolean, optional): New completion status
- `token` (string, required): JWT authentication token

**Example Request**:
```json
{
  "task_id": "12345",
  "description": "Buy groceries and milk",
  "completed": true,
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response**:
- Success: `{ "success": true, "message": "Task updated successfully" }`
- Error: `{ "success": false, "error": "Error message" }`

**Backend Endpoint**: PUT `/api/tasks/{task_id}` to Phase II backend
**Authentication**: Bearer token in Authorization header

### 4. delete_task

**Purpose**: Deletes a task from the user's todo list

**Input Parameters**:
- `task_id` (string, required): The ID of the task to delete
- `token` (string, required): JWT authentication token

**Example Request**:
```json
{
  "task_id": "12345",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response**:
- Success: `{ "success": true, "message": "Task deleted successfully" }`
- Error: `{ "success": false, "error": "Error message" }`

**Backend Endpoint**: DELETE `/api/tasks/{task_id}` to Phase II backend
**Authentication**: Bearer token in Authorization header

### 5. complete_task

**Purpose**: Marks a task as completed

**Input Parameters**:
- `task_id` (string, required): The ID of the task to mark as completed
- `token` (string, required): JWT authentication token

**Example Request**:
```json
{
  "task_id": "12345",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response**:
- Success: `{ "success": true, "message": "Task marked as completed" }`
- Error: `{ "success": false, "error": "Error message" }`

**Backend Endpoint**: PUT `/api/tasks/{task_id}/complete` to Phase II backend
**Authentication**: Bearer token in Authorization header

## Error Handling

### Common Error Responses

All tools must return standardized error responses:

- Authentication Error: `{ "success": false, "error": "Authentication failed", "code": "AUTH_ERROR" }`
- Validation Error: `{ "success": false, "error": "Invalid input parameters", "code": "VALIDATION_ERROR" }`
- Backend Error: `{ "success": false, "error": "Backend service unavailable", "code": "BACKEND_ERROR" }`
- Not Found Error: `{ "success": false, "error": "Task not found", "code": "NOT_FOUND_ERROR" }`

### HTTP Status Code Mapping

- 200 OK: Successful operation
- 400 Bad Request: Validation errors
- 401 Unauthorized: Authentication failures
- 404 Not Found: Task not found
- 500 Internal Server Error: Backend service errors

## Security Requirements

- All MCP tools must validate the JWT token before making backend calls
- Tokens must be passed securely in the Authorization header
- No tokens should be logged or stored by the MCP server
- Input validation required for all parameters to prevent injection attacks
- Rate limiting should be implemented to prevent abuse

## Performance Requirements

- Response time for all tools should be under 2 seconds
- MCP server should handle concurrent requests appropriately
- Proper connection pooling when communicating with the backend
- Caching should not be implemented at the MCP layer (backend handles caching)

## Implementation Notes

- MCP server must implement proper logging for debugging and monitoring
- Health check endpoint should be available at `/health`
- Metrics endpoint should be available for monitoring
- Proper request/response serialization and deserialization
- Follow RESTful API design principles for MCP endpoints