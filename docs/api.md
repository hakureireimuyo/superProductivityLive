3. Local REST API
The Local REST API allows external scripts and tools to interact with a running Super Productivity desktop app. It runs on http://127.0.0.1:3876 and is disabled by default. Enable it in Settings → Misc → Enable local REST API.

For development scripts, SP_FORCE_LOCAL_REST_API=1 npm start starts the local REST API without changing the persisted user setting. This override only works in NODE_ENV=DEV.

Prerequisites
Electron desktop app only (not available on web or mobile)
Must be enabled in settings, unless using the development override
App must be running with renderer ready
Authentication
No authentication required. The API only accepts connections from localhost (127.0.0.1).

Base URL
http://127.0.0.1:3876
Response Format
All responses are JSON with a consistent envelope:

// Success
{ "ok": true, "data": <response data> }

// Error
{ "ok": false, "error": { "code": "<ERROR_CODE>", "message": "<description>" } }
Health Check
Method	Path	Description
GET	/health	Check if server is running and renderer is ready
Response:

{ "ok": true, "data": { "server": "up", "rendererReady": true } }
Task Endpoints
Method	Path	Description
GET	/tasks	List tasks (with optional filters)
GET	/tasks/:id	Get task by ID
POST	/tasks	Create task
PATCH	/tasks/:id	Update task
DELETE	/tasks/:id	Delete task
POST	/tasks/:id/start	Start task (set as current)
POST	/tasks/:id/archive	Archive task
POST	/tasks/:id/restore	Restore archived task
GET /tasks Query Parameters:

Parameter	Type	Description
query	string	Filter by title (case-insensitive, contains)
projectId	string	Filter by project ID
tagId	string	Filter by tag ID. Use TODAY for tasks scheduled for today
includeDone	boolean	Include completed tasks (default: false)
source	string	"active" | "archived" | "all" (default: "active")
Examples:

# List all active tasks
curl http://127.0.0.1:3876/tasks

# List archived tasks
curl "http://127.0.0.1:3876/tasks?source=archived"

# Search tasks containing "meeting"
curl "http://127.0.0.1:3876/tasks?query=meeting"

# List tasks scheduled for today
curl "http://127.0.0.1:3876/tasks?tagId=TODAY"

# Create a task
curl -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries", "projectId": "INBOX_PROJECT"}'

# Create a subtask (parent must be a top-level task; the subtask inherits
# the parent's projectId and cannot have its own tags)
curl -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "milk", "parentId": "PARENT_TASK_ID"}'

# Update a task
curl -X PATCH http://127.0.0.1:3876/tasks/task-id \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated title"}'

# Archive a task
curl -X POST http://127.0.0.1:3876/tasks/task-id/archive
POST /tasks body fields:

Field	Notes
title (required)	Non-empty string
parentId	Create the task as a subtask of this top-level task. Returns 404 if parent missing, 400 if parent is itself a subtask. The new subtask inherits the parent's projectId and never has its own tags — supplying projectId or tagIds together with parentId returns 400 UNSUPPORTED_FIELD.
subTaskIds	Not supported on create — returns 400 UNSUPPORTED_FIELD. Create the parent first, then create each child with parentId.
other allowed fields	notes, isDone, timeEstimate, timeSpent, projectId, tagIds, dueDay, dueWithTime, plannedAt
PATCH /tasks/:id — restricted fields:

parentId and subTaskIds cannot be set via PATCH (returns 400 UNSUPPORTED_FIELD). Re-parenting an existing task is not supported by this API; delete and recreate the task instead.

Changing projectId on a top-level task moves the task and all of its subtasks atomically. The destination must be an existing active project; missing or archived destinations return 404 PROJECT_NOT_FOUND. A subtask's projectId is inherited from its parent and cannot be changed directly (400 UNSUPPORTED_FIELD); echoing its unchanged inherited value is accepted for GET-to-PATCH round trips. A project move can be combined with other writable fields in the same PATCH request.

Task Control Endpoints
Method	Path	Description
GET	/status	Get current task and task count
GET	/task-control/current	Get current task
POST	/task-control/current	Set current task
POST	/task-control/stop	Stop current task
POST /task-control/current Body:

{ "taskId": "task-id" }
// or to clear:
{ "taskId": null }
Examples:

# Get current task
curl http://127.0.0.1:3876/task-control/current

# Set current task
curl -X POST http://127.0.0.1:3876/task-control/current \
  -H "Content-Type: application/json" \
  -d '{"taskId": "task-id"}'

# Stop current task
curl -X POST http://127.0.0.1:3876/task-control/stop
Project Endpoints
Method	Path	Description
GET	/projects	List projects
GET /projects Query Parameters:

Parameter	Type	Description
query	string	Filter by title (case-insensitive, contains)
Example:

# List all projects
curl http://127.0.0.1:3876/projects
Tag Endpoints
Method	Path	Description
GET	/tags	List tags
GET /tags Query Parameters:

Parameter	Type	Description
query	string	Filter by title (case-insensitive, contains)
Example:

# List all tags
curl http://127.0.0.1:3876/tags
Local REST API Error Codes
Code	HTTP Status	Description
TASK_NOT_FOUND	404	Task does not exist
PROJECT_NOT_FOUND	404	Target project does not exist or is archived
INVALID_INPUT	400	Invalid request body, or a field has the wrong value type (see error.details)
UNSUPPORTED_FIELD	400	Field cannot be changed through this endpoint
NOT_FOUND	404	Route not found
INTERNAL_ERROR	500	Internal server error
Local REST API Notes
Electron only: The Local REST API is only available in the desktop app.
No auth: Security relies on localhost-only binding.
Port: Fixed at 3876; not configurable in v1.
Timeout: 15 seconds for renderer responses.
3. Local REST API
The Local REST API allows external scripts and tools to interact with a running Super Productivity desktop app. It runs on http://127.0.0.1:3876 and is disabled by default. Enable it in Settings → Misc → Enable local REST API.

For development scripts, SP_FORCE_LOCAL_REST_API=1 npm start starts the local REST API without changing the persisted user setting. This override only works in NODE_ENV=DEV.

Prerequisites
Electron desktop app only (not available on web or mobile)
Must be enabled in settings, unless using the development override
App must be running with renderer ready
Authentication
No authentication required. The API only accepts connections from localhost (127.0.0.1).

Base URL
http://127.0.0.1:3876
Response Format
All responses are JSON with a consistent envelope:

// Success
{ "ok": true, "data": <response data> }

// Error
{ "ok": false, "error": { "code": "<ERROR_CODE>", "message": "<description>" } }
Health Check
Method	Path	Description
GET	/health	Check if server is running and renderer is ready
Response:

{ "ok": true, "data": { "server": "up", "rendererReady": true } }
Task Endpoints
Method	Path	Description
GET	/tasks	List tasks (with optional filters)
GET	/tasks/:id	Get task by ID
POST	/tasks	Create task
PATCH	/tasks/:id	Update task
DELETE	/tasks/:id	Delete task
POST	/tasks/:id/start	Start task (set as current)
POST	/tasks/:id/archive	Archive task
POST	/tasks/:id/restore	Restore archived task
GET /tasks Query Parameters:

Parameter	Type	Description
query	string	Filter by title (case-insensitive, contains)
projectId	string	Filter by project ID
tagId	string	Filter by tag ID. Use TODAY for tasks scheduled for today
includeDone	boolean	Include completed tasks (default: false)
source	string	"active" | "archived" | "all" (default: "active")
Examples:

# List all active tasks
curl http://127.0.0.1:3876/tasks

# List archived tasks
curl "http://127.0.0.1:3876/tasks?source=archived"

# Search tasks containing "meeting"
curl "http://127.0.0.1:3876/tasks?query=meeting"

# List tasks scheduled for today
curl "http://127.0.0.1:3876/tasks?tagId=TODAY"

# Create a task
curl -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries", "projectId": "INBOX_PROJECT"}'

# Create a subtask (parent must be a top-level task; the subtask inherits
# the parent's projectId and cannot have its own tags)
curl -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "milk", "parentId": "PARENT_TASK_ID"}'

# Update a task
curl -X PATCH http://127.0.0.1:3876/tasks/task-id \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated title"}'

# Archive a task
curl -X POST http://127.0.0.1:3876/tasks/task-id/archive
POST /tasks body fields:

Field	Notes
title (required)	Non-empty string
parentId	Create the task as a subtask of this top-level task. Returns 404 if parent missing, 400 if parent is itself a subtask. The new subtask inherits the parent's projectId and never has its own tags — supplying projectId or tagIds together with parentId returns 400 UNSUPPORTED_FIELD.
subTaskIds	Not supported on create — returns 400 UNSUPPORTED_FIELD. Create the parent first, then create each child with parentId.
other allowed fields	notes, isDone, timeEstimate, timeSpent, projectId, tagIds, dueDay, dueWithTime, plannedAt
PATCH /tasks/:id — restricted fields:

parentId and subTaskIds cannot be set via PATCH (returns 400 UNSUPPORTED_FIELD). Re-parenting an existing task is not supported by this API; delete and recreate the task instead.

Changing projectId on a top-level task moves the task and all of its subtasks atomically. The destination must be an existing active project; missing or archived destinations return 404 PROJECT_NOT_FOUND. A subtask's projectId is inherited from its parent and cannot be changed directly (400 UNSUPPORTED_FIELD); echoing its unchanged inherited value is accepted for GET-to-PATCH round trips. A project move can be combined with other writable fields in the same PATCH request.

Task Control Endpoints
Method	Path	Description
GET	/status	Get current task and task count
GET	/task-control/current	Get current task
POST	/task-control/current	Set current task
POST	/task-control/stop	Stop current task
POST /task-control/current Body:

{ "taskId": "task-id" }
// or to clear:
{ "taskId": null }
Examples:

# Get current task
curl http://127.0.0.1:3876/task-control/current

# Set current task
curl -X POST http://127.0.0.1:3876/task-control/current \
  -H "Content-Type: application/json" \
  -d '{"taskId": "task-id"}'

# Stop current task
curl -X POST http://127.0.0.1:3876/task-control/stop
Project Endpoints
Method	Path	Description
GET	/projects	List projects
GET /projects Query Parameters:

Parameter	Type	Description
query	string	Filter by title (case-insensitive, contains)
Example:

# List all projects
curl http://127.0.0.1:3876/projects
Tag Endpoints
Method	Path	Description
GET	/tags	List tags
GET /tags Query Parameters:

Parameter	Type	Description
query	string	Filter by title (case-insensitive, contains)
Example:

# List all tags
curl http://127.0.0.1:3876/tags
Local REST API Error Codes
Code	HTTP Status	Description
TASK_NOT_FOUND	404	Task does not exist
PROJECT_NOT_FOUND	404	Target project does not exist or is archived
INVALID_INPUT	400	Invalid request body, or a field has the wrong value type (see error.details)
UNSUPPORTED_FIELD	400	Field cannot be changed through this endpoint
NOT_FOUND	404	Route not found
INTERNAL_ERROR	500	Internal server error
Local REST API Notes
Electron only: The Local REST API is only available in the desktop app.
No auth: Security relies on localhost-only binding.
Port: Fixed at 3876; not configurable in v1.
Timeout: 15 seconds for renderer responses.
