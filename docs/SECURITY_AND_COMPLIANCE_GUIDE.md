# Security & Compliance Guide - VedaSphere

## 1. Project-Level Data Isolation Guarantees

Strict data isolation is the core security feature of VedaSphere. It ensures that multiple client teams or departments can share the same instance without risk of cross-project data leakage.

### 1.1. Vector Store Isolation
- **Per-Project Collection Mapping:** Each project is assigned a private vector space mapped to the database collection `collection_project_<project_id>`.
- **Query Restriction:** Similarity search algorithms explicitly bind queries to the project's collection name. There are no shared indexes or global search capabilities that span across multiple collections.
- **Physical Clean-up on Deletion:** Deleting a project triggers an immediate deletion of the ChromaDB collection using the `PersistentClient.delete_collection` method. This removes the index files and raw text chunks from disk.

### 1.2. Application and API Authorization
- **Access Control Lists (ACLs):** The database entity `ProjectAccess` acts as an explicit ACL mapping `user_id` to `project_id`.
- **Router-Level Verification:** Every project endpoint verifies the user's role and ACL record before querying databases or vector indexes:
  - If a user is a **Regular User**, the API joins the `projects` table with the `project_access` table. If no record is found, the system returns a `404 Not Found` response, hiding the project's existence.
  - **Admin Users** are restricted to managing and reading only the projects they created.

---

## 2. Authentication & Authorization Model

### 2.1. Local Credentials Security
- **Bcrypt Password Hashing:** User passwords are encrypted using `bcrypt` (with a work factor of 12) before being saved. The raw password is never stored or logged.
- **JWT (JSON Web Tokens):**
  - Upon successful authentication, the backend issues a cryptographically signed JWT.
  - **Algorithm:** Signed using the `HS256` signature scheme.
  - **Expiry:** Configured to expire 24 hours after issuance.
  - **Token Storage:** The frontend stores the token in standard browser local storage and attaches it to the HTTP headers of all API calls.

### 2.2. Social Sign-In (Google OAuth 2.0)
- **Token Exchange:** The frontend uses Google's standard Popup flow to request a Google Identity token, which is sent to the backend for verification.
- **Backend Verification:** The backend validates the Google token's signature using Google's public certificates.
- **Account Binding:** If the Google email matches an existing local user, the Google account is bound to that profile. If the user does not exist, a new profile is created with a random, null-allowed password hash.

### 2.3. Role-Based Access Control (RBAC)
VedaSphere defines two strict user roles:
- **Admin (`admin`):**
  - Provision and delete projects.
  - Upload documentation files and trigger vector indexing.
  - Manage user accounts, groups, and assign project access permissions.
- **User (`user`):**
  - Search and chat with projects they have been granted access to.
  - Connect their own GitHub accounts and import code repositories into projects they can access.

---

## 3. Data Processing Policy & External LLMs

VedaSphere integrates with external LLM APIs (OpenAI and Google Gemini) to generate embeddings and synthesize answers.

### 3.1. In-Transit Data Protection
- **HTTPS Encryption:** All external API communications are conducted over TLS 1.3/HTTPS connections.
- **Strict Key Storage:** OpenAI and Google API keys are loaded directly into memory from backend `.env` variables and are never exposed to the frontend or logged.

### 3.2. Data Transmission Scope
- During ingestion, raw text segments are transmitted to embedding APIs (`text-embedding-3-small` or `gemini-embedding-001`) to generate vector coordinates.
- During a chat session, only the top **8 relevant chunks** retrieved from the vector store and the user's current question are sent to the Chat Completion API. The source documents and database files are never shared with external APIs.

### 3.3. Compliance with AI Vendor Policies
- **OpenAI API Policy:** Under OpenAI's API data privacy policy, data sent to their API is not used to train models or improve service offerings.
- **Google Gemini API Policy:** Google does not use customer data sent to Gemini API paid tiers to train its generative models.

---

## 4. Sandbox Code Processing (GitHub Ingestion)

The GitHub repository parser poses unique security challenges since it pulls external code.
- **Sandboxed Cloning:** Repository code is cloned into a temporary directory created using Python's `tempfile.mkdtemp()`.
- **Immediate Clean-up:** Once chunking and embedding are complete, the temporary directories are immediately destroyed using `shutil.rmtree`.
- **Access Control:** GitHub OAuth tokens are encrypted and saved under the user's SQL profile (`github_token`). This token is only used to list repositories the user owns and clone them to the backend server. It is never shared with other users.

---

## 5. Security Controls Checklist for Production

When deploying VedaSphere in enterprise settings, the following rules must be enforced:
1. **Rotate Encryption Keys:** Change the `SECRET_KEY` in `.env` to a random, cryptographically secure 256-bit string.
2. **Restrict CORS Origins:** Update `main.py` CORS origins list from `*` or localhost to the production domain.
3. **Database Security:** Place PostgreSQL and ChromaDB behind a private virtual network (VPC). Disallow direct public connections.
4. **HTTPS Enforcement:** Configure an Nginx reverse proxy or cloud load balancer to enforce SSL/TLS encryption for all API and web traffic.
