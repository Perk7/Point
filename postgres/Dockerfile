FROM python:3.12

WORKDIR /postgres_api

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app .

EXPOSE 8000

CMD ["python", "main.py"]