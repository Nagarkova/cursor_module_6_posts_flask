# Customer Support Ticket System - API Guide

## Quick Start

### 1. Database Migration
```bash
flask db migrate -m "Add ticket system"
flask db upgrade
```

### 2. Create Agent User
```python
from models import User
from extensions import db

agent = User(
    username='agent1',
    email='agent@example.com',
    role='agent'
)
agent.set_password('password123')
db.session.add(agent)
db.session.commit()
```

## API Endpoints

### Create Ticket (FR-001)
```bash
POST /api/tickets
Authorization: Bearer {token}
Content-Type: application/json

{
  "subject": "Login issue",
  "description": "I cannot log into my account",
  "priority": "High",
  "category": "Technical"
}
```

### List Tickets (FR-002)
```bash
GET /api/tickets?status=Open&priority=High&page=1&per_page=20
Authorization: Bearer {token}
```

### Get Ticket Details
```bash
GET /api/tickets/{ticket_id}
Authorization: Bearer {token}
```

### Update Ticket Status (FR-003)
```bash
PATCH /api/tickets/{ticket_id}/status
Authorization: Bearer {token}
Content-Type: application/json

{
  "status": "In Progress",
  "notes": "Working on it"
}
```

### Update Priority (FR-006)
```bash
PATCH /api/tickets/{ticket_id}/priority
Authorization: Bearer {token}
Content-Type: application/json

{
  "priority": "Critical",
  "notes": "Escalated due to SLA"
}
```

### Assign Ticket (FR-004)
```bash
PATCH /api/tickets/{ticket_id}/assign
Authorization: Bearer {token}
Content-Type: application/json

{
  "assigned_agent_id": 2,
  "notes": "Assigned to senior agent"
}
```

### Add Comment (FR-005)
```bash
POST /api/tickets/{ticket_id}/comments
Authorization: Bearer {token}
Content-Type: application/json

{
  "content": "I've checked your account, please try resetting your password",
  "is_internal": false
}
```

### Upload Attachment (FR-010)
```bash
POST /api/tickets/{ticket_id}/attachments
Authorization: Bearer {token}
Content-Type: multipart/form-data

file: [binary file]
```

### Get Ticket History (FR-009)
```bash
GET /api/tickets/{ticket_id}/history
Authorization: Bearer {token}
```

### Search Tickets (FR-008)
```bash
GET /api/tickets/search?q=login&status=Open&priority=High
Authorization: Bearer {token}
```

### Get Statistics (FR-012)
```bash
GET /api/tickets/stats
Authorization: Bearer {token}
```

## Status Transitions

Valid status transitions:
- **Open** → In Progress, Cancelled
- **In Progress** → Resolved, Open
- **Resolved** → Closed
- **Closed** → (terminal)
- **Cancelled** → (terminal)

## Priority Levels

- **Critical**: Highest priority
- **High**: High priority
- **Medium**: Default priority
- **Low**: Lowest priority

## Categories

- Technical
- Billing
- Account
- Feature Request
- Bug Report
- Other

## Authorization Rules

### Regular Users
- Can create tickets
- Can view only their own tickets
- Can update status of their own tickets
- Can add comments to their tickets
- Can upload attachments to their tickets

### Agents
- Can view all tickets
- Can assign tickets
- Can change priority
- Can update status of any ticket
- Can add comments (including internal)
- Can upload attachments

### Admins
- Full access to all features

## File Upload Limits

- Maximum file size: 10MB
- Maximum attachments per ticket: 5
- Allowed file types: jpg, jpeg, png, gif, pdf, doc, docx, txt

## Error Codes

- **400**: Validation error or bad request
- **401**: Unauthorized (missing/invalid token)
- **403**: Forbidden (insufficient permissions)
- **404**: Ticket not found
- **500**: Internal server error

## Example Workflow

1. User creates ticket: `POST /api/tickets`
2. Agent views ticket: `GET /api/tickets/{id}`
3. Agent assigns to self: `PATCH /api/tickets/{id}/assign`
4. Agent adds comment: `POST /api/tickets/{id}/comments`
5. Agent updates status: `PATCH /api/tickets/{id}/status`
6. User views updates: `GET /api/tickets/{id}/history`
