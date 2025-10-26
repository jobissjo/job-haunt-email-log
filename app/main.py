from fastapi import FastAPI
from app.routes.email_routes import router as email_router

app = FastAPI(title="Email Service API")


app.include_router(email_router, prefix="/api/emails", tags=["Emails"])


@app.get("/")
async def root():
    return {"message": "Email Service is running 🚀"}
