# REST API Reference Guide - VedaSphere

## 1. Global Setup and Authentication

- **Base URL:** `http://localhost:8000`
- **Response Format:** `application/json`
- **Authentication Scheme:** HTTP Bearer Token.
  - To access protected endpoints, include the header:
    ```http
    Authorization: Bearer <JWT_ACCESS_TOKEN>
    ```

---

## 2. Authentication Endpoints (`/auth`)

### 2.1. Register Account
- **Endpoint:** `POST /auth/register`
- **Access:** Public
- **Request Body (JSON):**
  ```json
  {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "password": "strongpassword123",
    "job_title": "Software Engineer",
    "department": "Engineering"
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "id": 5,
    "name": "Jane Doe",
    "email": "jane@example.com",
    "role": "user",
    "job_title": "Software Engineer",
    "department": "Engineering",
    "created_at": "2026-05-27T10:00:00Z"
  }
  ```

### 2.2. Login
- **Endpoint:** `POST /auth/login`
- **Access:** Public
- **Request Body (Form URL Encoded / OAuth2 standard):**
  - `username`: `jane@example.com`
  - `password`: `strongpassword123`
- **Response (200 OK):**
  ```json
  {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": {
      "id": 5,
      "name": "Jane Doe",
      "email": "jane@example.com",
      "role": "user"
    }
  }
  ```

### 2.3. Get Profile Info
- **Endpoint:** `GET /auth/me`
- **Access:** Authenticated Users
- **Response (200 OK):**
  ```json
  {
    "id": 5,
    "name": "Jane Doe",
    "email": "jane@example.com",
    "role": "user",
    "job_title": "Software Engineer",
    "department": "Engineering",
    "google_id": null,
    "avatar_url": null
  }
  ```

---

## 3. Project Endpoints (`/projects`)

### 3.1. List Projects
- **Endpoint:** `GET /projects`
- **Access:** Authenticated Users
- **Description:** Admins see only projects they created. Regular users see only projects they have been explicitly granted access to via Project Access records.
- **Response (200 OK):**
  ```json
  [
    {
      "id": 1,
      "name": "Project Alpha",
      "description": "Internal onboarding documentation",
      "created_by": 1,
      "created_at": "2026-05-27T08:00:00Z",
      "document_count": 4,
      "chat_count": 12
    }
  ]
  ```

### 3.2. Create Project
- **Endpoint:** `POST /projects`
- **Access:** Admin Only
- **Request Body (JSON):**
  ```json
  {
    "name": "Project Beta",
    "description": "API Integration guides"
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "id": 2,
    "name": "Project Beta",
    "description": "API Integration guides",
    "created_by": 1,
    "created_at": "2026-05-27T10:15:00Z",
    "document_count": 0,
    "chat_count": 0
  }
  ```

### 3.3. Delete Project
- **Endpoint:** `DELETE /projects/{project_id}`
- **Access:** Admin Only (must be the owner)
- **Description:** Deletes project metadata, uploaded files, chat history, and drops the project's vector collection.
- **Response (204 No Content):** (Empty response)

---

## 4. Document Endpoints

### 4.1. Upload Document
- **Endpoint:** `POST /projects/{project_id}/upload`
- **Access:** Admin Only
- **Request (Multipart Form Data):**
  - `file`: (binary file)
- **Response (201 Created):**
  ```json
  {
    "id": 12,
    "project_id": 2,
    "filename": "API_Reference.pdf",
    "file_type": "pdf",
    "file_size": 204850,
    "chunk_count": 14,
    "uploaded_at": "2026-05-27T10:20:00Z"
  }
  ```

### 4.2. List Project Documents
- **Endpoint:** `GET /projects/{project_id}/documents`
- **Access:** Authenticated Users (with project access)
- **Response (200 OK):**
  ```json
  [
    {
      "id": 12,
      "project_id": 2,
      "filename": "API_Reference.pdf",
      "file_type": "pdf",
      "file_size": 204850,
      "chunk_count": 14,
      "uploaded_at": "2026-05-27T10:20:00Z"
    }
  ]
  ```

---

## 5. RAG Chat Endpoints (`/chat`)

### 5.1. Query Project Chat (RAG)
- **Endpoint:** `POST /chat/{project_id}`
- **Access:** Authenticated Users (with project access)
- **Request Body (JSON):**
  ```json
  {
    "question": "What is the token expiration duration?"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "answer": "According to the security policy, JSON Web Tokens (JWT) expire 24 hours after issuance.",
    "sources": [
      {
        "document": "security_policy.pdf",
        "page": 3,
        "content": "All tokens issued by the authentication service must expire in 24 hours...",
        "relevance_score": 0.912
      }
    ]
  }
  ```

### 5.2. Get Chat History
- **Endpoint:** `GET /chat/history/{project_id}`
- **Access:** Authenticated Users (with project access)
- **Response (200 OK):**
  ```json
  [
    {
      "id": 41,
      "project_id": 2,
      "question": "What is the token expiration duration?",
      "answer": "According to the security policy, JSON Web Tokens (JWT) expire 24 hours after issuance.",
      "sources": [...],
      "created_at": "2026-05-27T10:22:00Z"
    }
  ]
  ```

---

## 6. Access Control Endpoints (`/access` & `/users`)

### 6.1. List All Users
- **Endpoint:** `GET /users`
- **Access:** Admin Only
- **Description:** Lists all regular users (excluding other admins) to select users for access.
- **Response (200 OK):**
  ```json
  [
    {
      "id": 5,
      "name": "Jane Doe",
      "email": "jane@example.com",
      "department": "Engineering",
      "job_title": "Software Engineer"
    }
  ]
  ```

### 6.2. List Project Access List
- **Endpoint:** `GET /access/{project_id}`
- **Access:** Admin Only
- **Response (200 OK):**
  ```json
  [
    {
      "id": 5,
      "name": "Jane Doe",
      "email": "jane@example.com",
      "granted_at": "2026-05-27T09:00:00Z"
    }
  ]
  ```

### 6.3. Grant Project Access to User
- **Endpoint:** `POST /access/{project_id}`
- **Access:** Admin Only
- **Request Body (JSON):**
  ```json
  {
    "user_id": 5
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "detail": "Access granted to Jane Doe"
  }
  ```

### 6.4. Revoke Project Access from User
- **Endpoint:** `DELETE /access/{project_id}/{user_id}`
- **Access:** Admin Only
- **Response (204 No Content):** (Empty response)

### 6.5. Grant Project Access to Group
- **Endpoint:** `POST /access/{project_id}/group`
- **Access:** Admin Only
- **Request Body (JSON):**
  ```json
  {
    "group_id": 2
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "detail": "Access granted to 4 member(s) from 'Engineering Group'. 1 already had access."
  }
  ```

---

## 7. Group Management Endpoints (`/groups`)

### 7.1. List Groups
- **Endpoint:** `GET /groups`
- **Access:** Admin Only
- **Response (200 OK):**
  ```json
  [
    {
      "id": 2,
      "name": "Engineering Group",
      "description": "Backend developers and QA",
      "created_by": 1,
      "created_at": "2026-05-27T08:30:00Z",
      "member_count": 5
    }
  ]
  ```

### 7.2. Create Group
- **Endpoint:** `POST /groups`
- **Access:** Admin Only
- **Request Body (JSON):**
  ```json
  {
    "name": "Marketing Team",
    "description": "Public relations and copywriters"
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "id": 3,
    "name": "Marketing Team",
    "description": "Public relations and copywriters",
    "created_by": 1,
    "created_at": "2026-05-27T10:30:00Z",
    "member_count": 0
  }
  ```

### 7.3. Get Group Details with Members
- **Endpoint:** `GET /groups/{group_id}`
- **Access:** Admin Only
- **Response (200 OK):**
  ```json
  {
    "id": 2,
    "name": "Engineering Group",
    "description": "Backend developers and QA",
    "created_by": 1,
    "created_at": "2026-05-27T08:30:00Z",
    "members": [
      {
        "id": 5,
        "name": "Jane Doe",
        "email": "jane@example.com",
        "job_title": "Software Engineer",
        "department": "Engineering"
      }
    ]
  }
  ```

### 7.4. Add Member to Group
- **Endpoint:** `POST /groups/{group_id}/members`
- **Access:** Admin Only
- **Request Body (JSON):**
  ```json
  {
    "user_id": 5
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "detail": "Jane Doe added to group"
  }
  ```

---

## 8. GitHub Integration Endpoints (`/github`)

### 8.1. Exchange OAuth Code for Token
- **Endpoint:** `POST /github/auth`
- **Access:** Authenticated Users
- **Request Body (JSON):**
  ```json
  {
    "code": "github_auth_code_from_callback"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "message": "GitHub account connected successfully"
  }
  ```

### 8.2. Check Connection Status
- **Endpoint:** `GET /github/status`
- **Access:** Authenticated Users
- **Response (200 OK):**
  ```json
  {
    "connected": true
  }
  ```

### 8.3. List User Repositories
- **Endpoint:** `GET /github/repos`
- **Access:** Authenticated Users (GitHub connected)
- **Response (200 OK):**
  ```json
  [
    {
      "id": 894380,
      "name": "enterprise-chat-system",
      "full_name": "jane-doe/enterprise-chat-system",
      "description": "Vector search dashboard",
      "private": true,
      "default_branch": "main",
      "updated_at": "2026-05-27T10:00:00Z"
    }
  ]
  ```

### 8.4. Import and Index Repository
- **Endpoint:** `POST /github/import`
- **Access:** Authenticated Users (with project access + GitHub connected)
- **Request Body (JSON):**
  ```json
  {
    "project_id": 2,
    "repo_full_name": "jane-doe/enterprise-chat-system",
    "branch": "main"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "message": "Repository imported successfully",
    "documents_created": 43,
    "chunks_created": 218,
    "repo": "jane-doe/enterprise-chat-system"
  }
  ```

### 8.5. Disconnect GitHub Account
- **Endpoint:** `DELETE /github/disconnect`
- **Access:** Authenticated Users
- **Response (200 OK):**
  ```json
  {
    "message": "GitHub account disconnected"
  }
  ```
