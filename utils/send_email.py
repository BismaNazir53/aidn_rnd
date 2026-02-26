import asyncio
import boto3
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.mime.text import MIMEText
import sys
from datetime import datetime
from pathlib import Path
import os


try:

    from models.response import Response
    from logging_config import logger

except ImportError:
    project_root = Path().resolve()
    sys.path.append(str(project_root))

    from models.response import Response
    from logging_config import logger

os.environ['AWS_ACCESS_KEY_ID'] = 'AKIAUMJD7PI6FH7JCWTB'
os.environ['AWS_SECRET_ACCESS_KEY'] = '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'
os.environ['AWS_DEFAULT_REGION'] = 'eu-north-1'


async def send_email(recipient: str, body_text: str, pdf_bytes, sender: str = "developer@systemheuristics.com"):
    
    try:
        # Initialize SES client
        ses = boto3.client("ses")

        # Create a multipart/mixed parent container
        # readable_date = datetime.now().strftime("%B %d, %Y %I:%M %p")
        subject = f"Your Personalized Blood Analysis Report"
        
        msg = MIMEMultipart()
        msg["Subject"] = subject
        msg["From"] = "developer@systemheuristics.com"
        msg["To"] = recipient

        # Add body text
        body_part = MIMEText(body_text, "plain")
        msg.attach(body_part)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        if pdf_bytes:
            filename = f"blood_report_{timestamp}.pdf"
            pdf_part = MIMEApplication(pdf_bytes)
            pdf_part.add_header(
                "Content-Disposition", f"attachment; filename={filename}"
            )
            msg.attach(pdf_part)

        response = ses.send_raw_email(
            Source=sender,
            Destinations=[recipient],
            RawMessage={"Data": msg.as_string()}
        )
        return Response(success=1, message="Email sent!", data={"response": response})
    
    except Exception as e:
        logger.error(f"Error while sending email to: {recipient}\n{e}")
        return Response(message=f"Error while sending email to: {recipient}\n{e}")


if __name__ == "__main__":
    response = asyncio.run(send_email("developer@systemheuristics.com","hello world", None))
    print(response)