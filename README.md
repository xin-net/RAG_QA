# RAG 智能知识库

一个基于文档（PDF/TXT）的智能问答系统，包含用户认证、对话历史、混合搜索（向量+BM25）以及管理员面板。

## 功能特性

*   **智能问答**: 使用 LlamaIndex 0.10 基于上传的文档内容回答问题。
*   **混合搜索**: 结合 ChromaDB（向量搜索）和 BM25（关键词搜索）以提高准确性。
*   **会话隔离**: 每个聊天会话都有独立的文档上下文；不同聊天之间的文档互不干扰。
*   **用户认证**: 具有 JWT 令牌的安全登录/注册系统。
*   **管理员面板**: 管理用户并查看全系统的聊天日志。
*   **持久化历史**: 聊天记录和上传的文件保存在 SQLite 数据库中。
*   **流式响应**: 实时 token 流式输出，提供流畅的聊天体验。

## 技术栈

*   **后端**: FastAPI, SQLModel (SQLite), LlamaIndex, ChromaDB
*   **前端**: Streamlit, Pandas
*   **安全**: OAuth2 密码模式 (JWT), Bcrypt 哈希

## 环境要求

*   Python 3.10+
*   OpenAI API Key (或其他兼容的 API Key，如 DeepSeek)

## 本地安装

1.  **克隆仓库**:
    ```bash
    git clone <repository-url>
    cd RAG_Q_A
    ```

2.  **创建虚拟环境**:
    ```bash
    conda create -n rag_qa python=3.10
    conda activate rag_qa
    ```

3.  **安装依赖**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **配置**:
    在根目录创建一个 `.env` 文件：
    ```env
    OPENAI_API_KEY=your-api-key
    # OPENAI_API_BASE=https://api.example.com/v1  # 可选：用于自定义端点
    PROJECT_NAME=RAG_Knowledge_Base
    VERSION=1.0.0
    BACKEND_URL=http://localhost:8000
    ```

5.  **运行应用**:
    你可以使用提供的 Windows 脚本运行：
    ```powershell
    .\run_windows.bat
    ```
    或者手动运行：
    *   **后端**: `uvicorn backend.main:app --reload --port 8000`
    *   **前端**: `streamlit run frontend/app.py --server.port 8501`

6.  **访问应用**:
    在浏览器中打开 `http://localhost:8501`

    *   **默认管理员账号**:
        *   用户名: `admin`
        *   密码: `admin123`

## 部署 (生产环境)

对于生产环境（Linux 服务器），建议使用 Docker 或 *Supervisor* + *Nginx* 等进程管理器。

### 选项 A: 手动部署 (Linux 使用 PM2 或 Nohup)

1.  在服务器上安装依赖。
2.  后台运行后端：
    ```bash
    nohup uvicorn backend.main:app --host 0.0.0.0 --port 8000 &
    ```
3.  后台运行前端：
    ```bash
    nohup streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0 &
    ```

### 选项 B: Docker (推荐)

1.  确认 `Dockerfile` 存在（见下文）。
2.  构建镜像：
    ```bash
    docker build -t rag-qa-app .
    ```
3.  运行容器：
    ```bash
    docker run -d -p 8000:8000 -p 8501:8501 --env-file .env rag-qa-app
    ```

## 项目结构

```
RAG_Q_A/
 backend/
    app/
       api/          # API 路由 (Endpoints)
       core/         # 配置 & 安全
       services/     # RAG 逻辑 (LlamaIndex)
       database.py   # 数据库模型
    main.py           # 应用入口
 frontend/
    app.py            # Streamlit UI
 data/                 # 用户上传的文件
 storage/              # 向量数据库 (ChromaDB)
 database.db           # SQLite 数据库
```

## Docker 部署

使用 Docker 运行此应用程序：

1. **构建镜像**:
   ```bash
   docker build -t rag-qa-app .
   ```

2. **运行容器**:
   ```bash
   docker run -p 8000:8000 -p 8501:8501 --env-file .env rag-qa-app
   ```

在浏览器访问 `http://localhost:8501`。

## Windows 本地运行 (无需 Docker)

如果未安装 Docker，可以直接使用提供的批处理脚本运行系统：

1. 确保已激活 conda 环境：
   ```powershell
   conda activate rag_qa
   ```

2. 运行启动脚本：
   ```powershell
   .\run_windows.bat
   ```

这将启动后端 API (端口 8000) 和前端 UI (端口 8501)。
