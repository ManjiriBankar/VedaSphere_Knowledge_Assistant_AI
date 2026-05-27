# System Architecture Document (SAD) - VedaSphere

## 1. High-Level Architecture Overview

VedaSphere is designed as a modular, containerized multi-tier application. It consists of a React Single-Page Application (SPA) frontend, an asynchronous FastAPI backend service, a PostgreSQL relational database for metadata and access logs, and a persistent ChromaDB instance for isolated vector storage.

```mermaid
graph TD
    subgraph Client Layer
        FE[React Frontend - Vite/Tailwind]
    end

    subgraph Application Layer
        BE[FastAPI Backend - Uvicorn]
        DP[Document Processor]
        GP[GitHub Ingester]
        RAG[RAG Pipeline]
    end

    subgraph Data Layer
        DB[(PostgreSQL)]
        VC[(ChromaDB - Isolated Collections)]
    end

    FE -->|HTTP / JSON + JWT| BE
    BE -->|Async ORM| DB
    BE -->|Read/Write Vectors| VC
    BE --> DP
    BE --> GP
    DP -->|Vision LLM| OpenAI[OpenAI / Gemini API]
    GP -->|Git Clone| TempDir[Temp Sandbox Directory]
    RAG -->|Similarity Search| VC
    RAG -->|LLM Chat| OpenAI
```

---

## 2. Component breakdown

### 2.1. React Frontend (`frontend/`)
Built with **React 18** and **Vite** for rapid bundling, the frontend uses:
- **Tailwind CSS:** For sleek, responsive UI layouts (Glassmorphic style).
- **React Router:** Handles path-based navigation (e.g., `/dashboard`, `/projects/:id/chat`).
- **Auth Context (`AuthContext.jsx`):** Manages user session state, stores JWT tokens in local storage, and handles Google OAuth flow responses.
- **API Clients (`services/`):** Dedicated Axios-based modules (`projects.js`, `documents.js`, `chat.js`, `api.js`) for clean communication with the backend.

### 2.2. FastAPI Backend (`backend/`)
Built with **FastAPI** to support asynchronous operations, utilizing:
- **Uvicorn:** ASGI web server for fast concurrent connections.
- **SQLAlchemy (Async Engine):** Communicates with PostgreSQL asynchronously to prevent CPU blockages during db requests.
- **Alembic:** Database migration tool for managing schema updates.
- **Pydantic (Schemas):** Standardizes inputs and outputs, enforcing type safety and payload validation.

---

## 3. Database Schema and ER Diagram

The PostgreSQL database maintains relational metadata, group memberships, and access controls.

```mermaid
erDiagram
    USERS {
        int id PK
        string name
        string email UNIQUE
        string password_hash
        string role
        string google_id
        string avatar_url
        string github_token
        datetime created_at
    }
    PROJECTS {
        int id PK
        string name
        string description
        int created_by FK
        datetime created_at
    }
    PROJECT_ACCESS {
        int id PK
        int project_id FK
        int user_id FK
        datetime granted_at
    }
    DOCUMENTS {
        int id PK
        int project_id FK
        string filename
        string filepath
        string file_type
        int file_size
        int chunk_count
        datetime uploaded_at
    }
    CHATS {
        int id PK
        int project_id FK
        int user_id FK
        string question
        string answer
        json sources
        datetime created_at
    }
    GROUPS {
        int id PK
        string name
        string description
        int created_by FK
        datetime created_at
    }
    GROUP_MEMBERS {
        int id PK
        int group_id FK
        int user_id FK
        datetime joined_at
    }

    USERS ||--o{ PROJECTS : "creates"
    USERS ||--o{ PROJECT_ACCESS : "granted"
    PROJECTS ||--o{ PROJECT_ACCESS : "receives"
    PROJECTS ||--o{ DOCUMENTS : "owns"
    PROJECTS ||--o{ CHATS : "tracks"
    USERS ||--o{ CHATS : "asks"
    USERS ||--o{ GROUPS : "creates"
    GROUPS ||--o{ GROUP_MEMBERS : "contains"
    USERS ||--o{ GROUP_MEMBERS : "belongs"
```

---

## 4. Vector Store Isolation Model

Vector-level data isolation is the core security guarantee of VedaSphere. The application creates separate ChromaDB collections per project.

### 4.1. Namespace Isolation Structure
- When a project is created, the system reserves a unique collection identifier:
  $$\text{Collection Name} = \text{"collection\_project\_"} + \text{project\_id}$$
- When queries are executed, the vector store retrieval library (`langchain-chroma`) is instantiated specifically with that collection name:
  ```python
  def get_vector_store(project_id: int) -> Chroma:
      collection_name = f"collection_project_{project_id}"
      embeddings = get_embeddings()
      return Chroma(
          collection_name=collection_name,
          embedding_function=embeddings,
          persist_directory=settings.CHROMA_PERSIST_DIR,
      )
  ```
- Because ChromaDB partitions vectors by collection inside its database index, it is architecturally impossible for similarity search queries to poll vectors from other collections, ensuring cross-project data isolation.

---

## 5. Ingestion and RAG Pipelines

### 5.1. Multimodal PDF and Image Processing Ingestion Flow
```mermaid
sequenceDiagram
    autonumber
    actor Admin
    participant API as Documents API
    participant DP as Document Processor
    participant Vision as Vision API (LLM)
    participant VS as Vector Store (Chroma)
    participant DB as Relational DB (Postgres)

    Admin->>API: Upload File (e.g., Design.pdf)
    API->>API: Validate file size and type
    API->>DP: Extract page layout
    loop For each PDF Page
        DP->>DP: Extract text layer
        DP->>DP: Find embedded images > 5KB
        alt Embedded Image Found
            DP->>Vision: Send raw image bytes (Base64)
            Vision-->>DP: Return text description of diagram
            DP->>DP: Append description to page text
        end
    end
    DP->>DP: Chunk combined text (RecursiveCharacterTextSplitter)
    DP->>VS: Embed and insert chunks (collection_project_ID)
    API->>DB: Write Document metadata entry
    API-->>Admin: Ingestion complete response (201 Created)
```

### 5.2. Isolated RAG Query Flow
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as Chat API
    participant VS as Vector Store (Chroma)
    participant LLM as LLM Provider (Gemini/OpenAI)
    participant DB as Relational DB (Postgres)

    User->>API: Send Question (e.g. "How does service X authenticate?")
    API->>API: Verify user project authorization
    API->>VS: Similarity Search (collection_project_ID, k=8)
    VS-->>API: Return top 8 chunks + relevance scores
    API->>API: Filter chunks (score >= 0.05) and assemble Context
    API->>LLM: Send System Prompt + Context + Question
    LLM-->>API: Return text response (answer)
    API->>DB: Log Chat history (question, answer, sources JSON)
    API-->>User: Return response (answer + sources list)
```

---

## 6. GitHub Integration Pipeline

The GitHub integration fetches codebases and structures them for semantic retrieval.
1. **Repository Cloning:** Clones the repository using Git with `--depth 1` (shallow clone) to a secure sandbox directory under `/tmp` (or Windows equivalent).
2. **Recursive Ingestion:** Iterates through files, ignoring folders like `.git`, `node_modules`, `venv`, and build directories.
3. **Context-Enhanced Chunking:**
   - Ingests code files, splitting text into blocks of `2,000` characters with `400` character overlaps to preserve code blocks.
   - Prepends contextual file indicators (e.g., `File: backend/app/main.py\n\n`) to each chunk. This helps the LLM retain code context even when reading isolated sections.
4. **Vector Store Ingestion:** Embeds and inserts the code chunks into the project's vector store, committing file metadata to the database.
