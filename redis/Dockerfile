FROM python:3.12

WORKDIR /redis_api

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app .

EXPOSE 8003

CMD ["python", "main.py"]