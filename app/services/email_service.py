import logging
from datetime import datetime
from typing import List, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from email.mime.text import MIMEText

import aiosmtplib
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.models.email_settings import EmailProviderSetting, EmailLog

logger = logging.getLogger("email_logger")


class ServiceError(Exception):
    """Custom error to handle email sending failures."""
    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# Configure Jinja2 (used instead of Django templates)
env = Environment(
    loader=FileSystemLoader("templates/emails"),
    autoescape=select_autoescape(["html", "xml"]),
)


class EmailService:
    @staticmethod
    async def send_email_with_template(
        session: AsyncSession,
        template_name: str,
        context: Dict,
        subject: str,
        to_emails: List[str],
    ) -> None:
        """
        Send email asynchronously using active provider.
        """

        # Get active email provider
        result = await session.execute(
            select(EmailProviderSetting).where(EmailProviderSetting.is_active == True)
        )
        provider: Optional[EmailProviderSetting] = result.scalars().first()

        if not provider:
            raise ServiceError("No active email provider configured", status_code=503)

        # Render email HTML using Jinja2
        template = env.get_template(f"{template_name}")
        body = template.render(context)

        # Log email attempt
        email_log = EmailLog(
            template_name=template_name,
            subject=subject,
            body={"content": body},
            to=",".join(to_emails),
            email_provider_id=provider.id,
            status="failed",  # default; update if success
            sent_at=datetime.utcnow(),
        )
        session.add(email_log)
        await session.commit()

        try:
            if provider.provider_type == "smtp":
                message = MIMEText(body, "html")
                message["From"] = provider.from_email
                message["To"] = ", ".join(to_emails)
                message["Subject"] = subject

                await aiosmtplib.send(
                    message,
                    hostname=provider.host,
                    port=provider.port,
                    username=provider.username,
                    password=provider.password,
                    start_tls=provider.use_tls,
                    use_tls=provider.use_ssl,
                )
                logger.info(f"✅ Email sent to {to_emails}")

            elif provider.provider_type == "sendgrid":
                import httpx

                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        "https://api.sendgrid.com/v3/mail/send",
                        headers={
                            "Authorization": f"Bearer {provider.api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "personalizations": [{"to": [{"email": e} for e in to_emails]}],
                            "from": {"email": provider.from_email},
                            "subject": subject,
                            "content": [{"type": "text/html", "value": body}],
                        },
                    )

                if response.status_code not in [200, 202]:
                    raise ServiceError(
                        f"SendGrid returned {response.status_code}",
                        status_code=response.status_code,
                    )
                logger.info(f"✅ Email sent via SendGrid to {to_emails}")

            else:
                raise ServiceError("Unsupported email provider type", status_code=400)

            # Mark as sent
            email_log.status = "sent"
            email_log.sent_at = datetime.utcnow()
            await session.commit()

        except ServiceError as e:
            email_log.status = "failed"
            email_log.error_message = e.message
            await session.commit()
            logger.error(f"❌ Email failed to send to {to_emails}: {e.message}")
            raise

        except Exception as e:
            email_log.status = "failed"
            email_log.error_message = str(e)
            await session.commit()
            logger.exception(f"❌ Unexpected error sending email: {e}")
            raise ServiceError(str(e), status_code=500)

    @staticmethod
    async def resend_email(session: AsyncSession, email_log_id: int):
        result = await session.execute(
            select(EmailLog).where(EmailLog.id == email_log_id)
        )
        email_log = result.scalars().first()
        if not email_log:
            raise ServiceError("Email log not found", status_code=404)

        provider_result = await session.execute(
            select(EmailProviderSetting).where(
                EmailProviderSetting.id == email_log.email_provider_id
            )
        )
        provider = provider_result.scalars().first()
        if not provider:
            raise ServiceError("Email provider not found", status_code=404)

        # Resend using stored data
        await EmailService.send_email_with_template(
            session=session,
            template_name=email_log.template_name,
            context=email_log.body,  # assuming dict
            subject=email_log.subject,
            to_emails=email_log.to.split(","),
        )
