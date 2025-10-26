from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_async_session
from app.services.email_service import EmailService

router = APIRouter()

@router.post("/send-email")
async def send_email(session: AsyncSession = Depends(get_async_session)):
    await EmailService.send_email_with_template(
        session=session,
        template_name="welcome.html",
        context={"user": "Joby"},
        subject="Welcome to our platform",
        to_emails=["joby@example.com"],
    )
    return {"message": "Email sent successfully"}
