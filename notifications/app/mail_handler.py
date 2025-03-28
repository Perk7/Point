import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from html_template import create_email_template

def send_confirmation_code(email: str, code: str):
    '''
    Отправка письма с *code* в шаблоне на *email* адрес
    '''
    sender_email = os.getenv('SMTP_ADDRESS')
    sender_password = os.getenv('SMTP_PASSWORD')
    
    html = create_email_template(code)

    msg = MIMEMultipart("alternative")
    msg["From"] = sender_email
    msg["To"] = email
    msg["Subject"] = "Point"
    
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP("smtp.mail.ru") as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(msg["From"], [msg["To"]], msg.as_string())
    except smtplib.SMTPException as e:
        raise Exception(f"SMTP error: {str(e)}")