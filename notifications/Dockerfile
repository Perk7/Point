FROM python:3.12

WORKDIR /notifications

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app .

EXPOSE 8005

CMD ["python", "api.py"]