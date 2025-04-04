FROM python:3.12

WORKDIR /auth_msg

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app .

EXPOSE 8007

CMD ["python", "main.py"]