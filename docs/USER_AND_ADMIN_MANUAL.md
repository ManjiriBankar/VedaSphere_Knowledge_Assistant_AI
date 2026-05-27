# User & Admin Manual - VedaSphere

This guide provides step-by-step instructions for standard users (for chat and integrations) and administrators (for project provisioning, group setups, and access management).

---

## 1. User Workflows (Regular User)

### 1.1. Registration and Profile Configuration
1. Open the application in your browser (e.g., `http://localhost:3000`).
2. Click **Register** on the landing page.
3. Fill in your name, email, password, **Job Title**, and **Department**. This metadata helps administrators sort and organize user groups.
4. Alternatively, click **Sign In with Google** for social authentication.
5. Once registered, click your avatar or name in the bottom corner of the sidebar to view your profile settings.

### 1.2. Accessing Your Projects
1. Upon logging in, you will be redirected to your **Dashboard**.
2. You will see card items for all projects you have been granted access to.
3. If no projects are visible, you have not been assigned to a project yet. Please contact your system administrator to assign you to a project.

### 1.3. Importing codebases via GitHub
If your project requires querying codebases:
1. Click on the project card to enter the workspace.
2. Select the **GitHub** integration tab in the workspace panel.
3. Click **Connect GitHub Account**. A secure popup will redirect you to GitHub to authorize the VedaSphere application.
4. After authorization, VedaSphere lists your public and private repositories.
5. Search for the desired repository, select the branch (e.g., `main`), and click **Import**.
6. The system will download, process, chunk, and embed the repository files. A progress indicator will display the number of files and chunks indexed.

### 1.4. Chatting with Project Context
1. Select a project from the dashboard and click **Open Chat** (or click the Chat tab).
2. Enter your question in the message input field (e.g., *"What is the main database engine used in this project?"*).
3. The AI assistant will retrieve relevant documentation and respond.
4. **Inspecting Sources:** Underneath the response, click the **Sources** tab to view the file name, page number, text snippet, and relevance score of the document chunks that informed the answer.

---

## 2. Administrator Workflows (Admin)

Admins are responsible for provisioning projects, uploading base documentation, organizing groups, and assigning permissions.

### 2.1. Project Provisioning
1. Log in with your admin credentials.
2. On the dashboard, click **Create Project**.
3. Fill in a project name and a brief description (e.g., *"Onboarding materials for Team Alpha"*).
4. **Deleting a Project:** If a project is complete and needs to be retired, click the red **Delete** button.
   > [!WARNING]
   > Deleting a project permanently deletes all uploaded files, chats, and vector indexes. This action cannot be undone.

### 2.2. Uploading Documentation
1. Click on your project card and navigate to the **Documents** tab.
2. Drag and drop documentation files (PDFs, DOCX, TXT, or design images) into the upload area, or click to select files.
3. The backend will parse the files:
   - For PDFs containing embedded architectural diagrams or flowcharts, the system automatically runs a Vision LLM process to extract visual text context.
   - For standalone diagrams/images, the system generates descriptions of elements and dependencies.
4. Once completed, the file will appear in the document list along with its file size, file type, and the total number of index chunks created.

### 2.3. Group Setup and Management
Admins can group users (e.g., by department or team) to grant project access in bulk:
1. Click **Groups** in the sidebar navigation.
2. Click **Create Group** and provide a name and description (e.g., *"Q3 Audit Team"*).
3. In the group detail view, search for users by name or email and click **Add Member** to add them.
4. Click **Remove** next to a member's name to remove them from the group.

### 2.4. Assigning and Revoking Project Access
1. Open the project dashboard and click on the **Access Management** tab.
2. **Granting Access to a Single User:**
   - Search for a user in the dropdown selection.
   - Click **Grant Access**. The user will now see this project on their dashboard.
3. **Granting Access to a Group:**
   - Select a user group from the dropdown.
   - Click **Grant Group Access**. This automatically grants access to all current members of the group.
4. **Revoking Access:**
   - View the active project access list.
   - Click the **Revoke** icon next to a user's name to immediately remove their project permissions. The project will disappear from their dashboard and they will no longer be authorized to chat or query its files.
