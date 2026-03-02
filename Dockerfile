# Dockerfile
FROM python:3.10-bookworm

WORKDIR /app

# Install system dependencies (build-essential for some python packages like chromadb/hnswlib)
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# Copy requirements FIRST to leverage Docker cache
COPY requirements.txt .

# Install Python packages
# -i specifies the Aliyun mirror for faster downloads in China
# --no-cache-dir keeps the image small
# Increased timeout to handle slow connections
RUN pip install --no-cache-dir -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/ --default-timeout=1000


# Copy App
COPY . .

# Expose ports (FastAPI: 8000, Streamlit: 8501)
EXPOSE 8000
EXPOSE 8501

# Start script
COPY start.sh .
RUN chmod +x start.sh

CMD ["./start.sh"]
