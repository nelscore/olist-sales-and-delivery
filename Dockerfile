FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl libgomp1 && rm -rf /var/lib/apt/lists/*
COPY platform.txt .
RUN pip install --no-cache-dir -r platform.txt
CMD ["sh","refresh.sh"]
