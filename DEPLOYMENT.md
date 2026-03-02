# RAG 系统部署指南 (阿里云/腾讯云/AWS)

**前提条件:**

1. 已购买一台云服务器（Linux 系统，如 Ubuntu 22.04 或 CentOS 7+）。
2. 拥有服务器的 **公网 IP**（例如 `123.45.67.89`）和 **SSH 密码**。
3. 已在云控制台的安全组/防火墙中开放 **8000** 和 **8501** 端口。

## 第一步：准备本地文件

在上传之前，请确保你的 `.env` 文件已准备好，并填入了你的 OpenAI API Key。

1. 创建一个包含部署所需文件的压缩包 `deploy.zip`。
   由于你在 Windows 上，可以在文件资源管理器中选中这些文件/文件夹，右键 -> "发送到" -> "压缩(zipped)文件夹"：

   **选中以下文件：**

   * `backend/` (文件夹)
   * `frontend/` (文件夹)
   * `Dockerfile`
   * `requirements.txt`
   * `.env` (确保不是 `.env.example`，并且已填入你的 Key)
   * `start.sh`
   * `deploy_server.sh`
   * `database.db` (SQLite 数据库文件，如果你想保留现有数据)
   * `storage/` (ChromaDB 文件夹，如果你想保留现有向量数据)
   * `data/` (已上传的 PDF 文件，如果你想保留现有文件)

   **不要选中：** `venv`, `.git`, `__pycache__` 或 `.idea`/`.vscode` 文件夹。这些文件很大且没必要。

## 第二步：上传文件到服务器

你可以使用 PowerShell 内置的 `scp` 命令（安全复制）。在项目文件夹 (`D:\RAG_Q_A`) 中打开 PowerShell。

* 将 `root` 替换为你的服务器用户名（阿里云通常默认为 `root`，或你需要手动设置）。
* 将 `123.45.67.89` 替换为你的服务器公网 IP。

```powershell
# 上传压缩包
scp deploy.zip root@47.109.196.176:/root/
```

*当提示时，输入 "yes" 接受指纹，然后输入你的服务器密码。*

## 第三步：连接服务器并部署

继续在 PowerShell 中操作：

1. **SSH 连接到服务器**:

   ```powershell
   ssh root@47.109.196.176
   ```
2. **解压并安装 (在服务器终端运行这些命令)**:

   ```bash
   # 安装 unzip (如果需要)
   apt-get update && apt-get install -y unzip  # 适用于 Ubuntu/Debian
   # yum install -y unzip                      # 适用于 CentOS

   # 创建文件夹并解压
   mkdir -p /opt/rag_qa
   mv /root/deploy.zip /opt/rag_qa/
   cd /opt/rag_qa
   rm -rf deploy_server.sh  # 清除旧可能存在的脚本
   unzip -o deploy.zip      # -o 表示覆盖

   # 赋予执行权限
   chmod +x deploy_server.sh start.sh

   # 运行部署脚本
   ./deploy_server.sh
   ```

## 第四步：验证

等待脚本完成构建（第一次可能需要 5-10 分钟下载依赖）。
完成后，打开浏览器访问：

**http://123.45.67.89:8501**

---

### 常见问题排查

- **查看日志**: `docker logs -f rag-qa-container`
- **手动重启**: `docker restart rag-qa-container`
- **停止**: `docker stop rag-qa-container`
