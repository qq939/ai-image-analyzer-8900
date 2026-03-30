FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 创建目录结构
RUN mkdir -p /app/data/uploads /app/data/outputs /app/config /app/logs /app/static /app/templates

# 复制应用文件
COPY main.py /app/main.py

# 复制配置文件
COPY config/ /app/config/

# 复制静态文件和模板
COPY static/ /app/static/
COPY templates/ /app/templates/

# 暴露端口
EXPOSE 8900

# 声明卷 - 用于挂载日志和历史记录到宿主机
VOLUME ["/app/logs", "/app/history"]

# 启动应用
CMD ["python", "/app/main.py"]
