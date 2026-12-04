FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt huggingface_hub

COPY . .

EXPOSE 7860
CMD ["uvicorn", "app.server.activation_app:app", "--host", "0.0.0.0", "--port", "7860"]
