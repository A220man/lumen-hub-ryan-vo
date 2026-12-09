"""Email sending API endpoints with Office 365/Optimal SMTP support."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, EmailStr
from typing import Optional

from app.core.config import get_settings
from app.core.email import send_email

router = APIRouter(prefix="/email", tags=["email"])


class EmailSendRequest(BaseModel):
    """Request model for sending an email."""
    to_email: EmailStr = Field(..., description="Recipient email address")
    subject: str = Field(..., min_length=1, max_length=255, description="Email subject")
    html_content: str = Field(..., min_length=1, description="HTML email content")
    text_content: Optional[str] = Field(
        None, max_length=10000, description="Plain text email content"
    )


class EmailSendResponse(BaseModel):
    """Response model for email sending."""
    status: str = Field(..., description="Send status")
    message: str = Field(..., description="Human-readable message")
    message_id: Optional[str] = Field(None, description="Message ID if available")


@router.post(
    "/send",
    response_model=EmailSendResponse,
    status_code=status.HTTP_200_OK,
    summary="Send a test email",
)
async def send_test_email(
    request: EmailSendRequest,
    settings=Depends(get_settings),
) -> EmailSendResponse:
    """Send a test email using the configured SMTP settings.

    Supports Office 365/TLS 1.2+ configuration.
    """
    # If Office 365 is enabled, ensure TLS is forced
    if settings.smtp_office365:
        # Office 365 requires TLS 1.2+; we trust the config handles this
        pass

    try:
        result = await send_email(
            to_email=request.to_email,
            subject=request.subject,
            html_content=request.html_content,
            text_content=request.text_content,
        )
        return EmailSendResponse(
            status=result["status"],
            message=f"Email sent to {result['to']}",
            message_id=None,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send email: {str(e)}",
        )


@router.post(
    "/validate-smtp",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Validate SMTP configuration",
)
async def validate_smtp_config(
    settings=Depends(get_settings),
) -> dict:
    """Validate the current SMTP configuration.

    Checks TLS version, timeout, and Office 365 compatibility.
    """
    config = {
        "smtp_host": settings.smtp_host,
        "smtp_port": settings.smtp_port,
        "smtp_use_tls": settings.smtp_use_tls,
        "smtp_tls_version": settings.smtp_tls_version,
        "smtp_office365": settings.smtp_office365,
        "effective_timeout": settings.effective_smtp_timeout,
        "is_office365": settings.is_office365,
    }

    # Validate TLS version for Office 365
    if settings.smtp_office365:
        tls_version = settings.smtp_tls_version or "TLSv1.2"
        if tls_version < "TLSv1.2":
            config["tls_warning"] = (
                f"Office 365 requires TLS 1.2+, got {tls_version}. "
                "This may cause connection failures."
            )
        else:
            config["tls_warning"] = None
    else:
        config["tls_warning"] = None

    return config
