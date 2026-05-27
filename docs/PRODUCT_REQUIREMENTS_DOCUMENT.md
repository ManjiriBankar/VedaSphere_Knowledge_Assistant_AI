# Product Requirements Document (PRD) - VedaSphere

## Document Metadata
- **Product Name:** VedaSphere (Project-Isolated Enterprise RAG Chat System)
- **Status:** Approved
- **Version:** 1.0.0
- **Target Audience:** Engineering, Product Management, QA, Operations, Compliance

---

## 1. Executive Summary
In large enterprise settings, teams need to query vast knowledge bases consisting of internal documents (PDFs, DOCX, TXT) and codebase repositories (via GitHub). However, sharing data across client projects poses a severe security risk. 
**VedaSphere** is an enterprise-grade Retrieval-Augmented Generation (RAG) platform that solves this security dilemma. It ensures strict project-level data isolation. By provisioning dedicated vector database collections and PostgreSQL access permissions, it is architecturally impossible for a user working on Project A to query or leak data from Project B.

---

## 2. Goals & Product Objectives
- **Strict Data Isolation:** Guarantee that project documents, vector embeddings, and chat histories are siloed per project.
- **Multimodal Document Processing:** Extract and index textual data alongside visual elements (like system architecture diagrams, charts, and wireframes) in PDFs using Vision LLMs.
- **Seamless Code Integration:** Let users import GitHub repositories directly into their project workspace and query their codebases.
- **Granular Access Control:** Enable administrators to manage user access individually or via user groups (e.g., Department or Job Title).
- **Vendor Agnostic LLM Support:** Allow seamless switching between LLM providers (Google Gemini and OpenAI) through simple configuration updates.

---

## 3. User Personas

### 3.1. System Administrator (Admin)
- **Profile:** IT Administrator, Project Manager, or Security Officer.
- **Key Needs:**
  - Create and manage projects.
  - Control user access to projects.
  - Set up department-based user groups for bulk permissions.
  - Upload proprietary documentation.
  - Configure LLM API credentials.
- **Pain Points:** Needs to ensure that regular users cannot access projects or documents they are not authorized to view.

### 3.2. Regular User (User)
- **Profile:** Software Developer, Business Analyst, or Consultant.
- **Key Needs:**
  - View projects they have been granted access to.
  - Query documents and codebases inside those projects.
  - Integrate their personal GitHub account to ingest code repositories.
  - See clear citations and source references with relevance scores.
- **Pain Points:** Sifting through thousands of lines of documentation or code to find specific implementation details or business policies.

---

## 4. Functional Requirements

### 4.1. Authentication and User Management
- **Local Authentication:** Users can register and sign in with email and password (hashed securely using bcrypt).
- **OAuth Integration (Google Sign-In):** Users can authenticate via Google OAuth 2.0. If they are a new user, a profile is dynamically created.
- **Profile Customization:** Users can set their name, department, job title, and avatar image.

### 4.2. Project Management & Access Isolation
- **Project Creation (Admin Only):** Admins can create a project with a name and description.
- **Project Deletion (Admin Only):** Deleting a project triggers a cascading deletion of all associated documents in PostgreSQL, chats, and the corresponding collection in ChromaDB.
- **Explicit Access Grants (Admin Only):** Admins can grant or revoke project access for individual users or whole user groups.
- **Filtered Dashboard Access:** Regular users can only see projects on their dashboard that they have been explicitly granted access to.

### 4.3. Document Upload & Multimodal Parsing
- **Supported File Types:** PDF, DOCX, DOC, TXT, PNG, JPG, JPEG, GIF, BMP, WEBP.
- **Visual Diagram Extraction (Vision RAG):** 
  - Standard PDF readers ignore embedded diagrams. VedaSphere extracts embedded images (> 5KB) page-by-page.
  - It sends these images to a Vision LLM (OpenAI GPT-4o / Gemini 2.5 Flash) to generate detailed technical descriptions.
  - The descriptions are appended to the page's text context before indexing.
- **Standalone Image Processing:** Uploading raw images (e.g., architectural diagrams) runs them through the same Vision pipeline, generating searchable index chunks.

### 4.4. GitHub Repository Ingestion
- **OAuth Connection:** Users link their GitHub accounts securely to obtain a personal access token.
- **Repository Browsing:** Users view a list of their public and private repositories.
- **Cloning & Chunking Code:**
  - The system clones the selected repository in a secure sandbox.
  - It parses code files based on file extensions (`.py`, `.js`, `.ts`, `.java`, `.cpp`, `.go`, etc.).
  - Code is split using larger chunk sizes (2,000 characters) with overlap.
  - It prepends context headers (e.g., `File: backend/app/main.py`) to each chunk, ensuring the LLM remembers the file origin during generation.

### 4.5. Retrieval-Augmented Generation (RAG) Chat
- **Project-Isolated Retrieval:** Similarity searches are restricted to `collection_project_<id>` in ChromaDB.
- **Semantic Similarity Thresholding:** Results below a score of `0.05` for code files are filtered out to prevent noise.
- **Context-Bound Answers:** The assistant is prompted to answer questions based **ONLY** on the retrieved context. If it cannot find the answer, it responds with a default "not found" message.
- **Transparent Citations:** The UI displays references under each answer, showing the source file name, page number/chunk index, matching content snippet, and relevance score.

---

## 5. Non-Functional Requirements

### 5.1. Security and Privacy
- **Vector Database Isolation:** Physical separation at the collection level in ChromaDB.
- **Password Safety:** Hashed with bcrypt before storage; JWT sessions expire after 24 hours.
- **Data Retention Policy:** The LLMs are accessed via standard API endpoints with no public training on uploaded corporate documents.

### 5.2. Performance & Scalability
- **RAG Latency:** API response time (including ChromaDB retrieval + LLM synthesis) should remain under 4.0 seconds.
- **Async Processing:** Ingestion, chunking, and database uploads are performed asynchronously to prevent endpoint blockages.

### 5.3. Maintainability
- **Modular RAG Wrappers:** LangChain wraps are written cleanly, allowing LLM providers (Google/OpenAI) to be configured via environment variables.

---

## 6. Future Roadmap
- **S3 Object Storage Integration:** Replace disk-based uploads with AWS S3.
- **User Permission Roles:** Introduce Reader, Contributor, and Editor roles.
- **Analytics Dashboard:** Show token usage, chat frequency, and document processing statistics.
