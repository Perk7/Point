def create_email_template(code: str) -> str:
    '''Create a styled email template for sending messages.'''
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Код подтверждения</title>
        <style>
            body {{ font-family: 'Arial', sans-serif; line-height: 1.6; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #26313c; color: white; padding: 20px; text-align: center; }}
            .logo {{ font-size: 24px; font-weight: bold; }}
            .content {{ background: #f8f9fa; font-size: 16px; color: #000; font-weight: 700; padding: 20px; border-radius: 8px; margin: 20px 0; }}
            .code {{ font-size: 24px; font-weight: bold; color: #26313c; padding: 15px; background: #e9ecef; border-radius: 5px; text-align: center; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="logo">Point</div>
            </div>
            
            <div class="content">
                <p>Hi there!</p>
                <p>Your confirmation code:</p>
                <div class="code">{code}</div>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html