"""Email sending utility with Office 365/Optimal SMTP support."""

import ssl
import logging
from typing import Optional

from fastapi import HTTPException

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _create_ssl_context(tls_version: str) -> ssl.SSLContext:
    """Create SSL context with the specified TLS version."""
    context = ssl.create_default_context()
    if tls_version == "TLSv1.2":
        # TLSv1.2 is the minimum for Office 365
        context.minimum_version = ssl.TLSVersion.TLSv1_2
    elif tls_version == "TLSv1.3":
        context.minimum_version = ssl.TLSVersion.TLSv1_3
    else:
        # Fallback: allow TLS 1.2+
        context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def _get_smtp_config(settings) -> dict:
    """Extract SMTP configuration from settings, handling Office 365 specifics."""
    config = {
        "host": settings.smtp_host,
        "port": settings.smtp_port,
        "username": settings.smtp_username,
        "password": settings.smtp_password,
        "use_tls": settings.smtp_use_tls,
        "tls_version": settings.smtp_tls_version,
        "timeout": settings.effective_smtp_timeout,
        "sender_email": settings.smtp_sender_email,
        "sender_name": settings.smtp_sender_name,
    }

    if settings.smtp_office365:
        # Office 365 specific overrides
        config["host"] = settings.smtp_host or "smtp.office365.com"
        config["port"] = settings.smtp_port or 587
        config["tls_version"] = settings.smtp_tls_version or "TLSv1.2"
        # Office 365 requires TLS 1.2+
        config["use_tls"] = True  # Force TLS for Office 365

    return config


async def send_email(
    *,
    to_email: str,
    subject: str,
    html_content: str,
    text_content: Optional[str] = None,
    smtp_config: Optional[dict] = None,
) -> dict:
    """Send an email using configured SMTP settings.

    Supports Office 365/TLS 1.2+ configuration.
    """
    settings = get_settings()

    if smtp_config is None:
        smtp_config = _get_smtp_config(settings)

    host = smtp_config.get("host")
    port = smtp_config.get("port", 587)
    username = smtp_config.get("username")
    password = smtp_config.get("password")
    use_tls = smtp_config.get("use_tls", True)
    tls_version = smtp_config.get("tls_version", "TLSv1.2")
    timeout = smtp_config.get("timeout", 30)
    sender_email = smtp_config.get("sender_email")
    sender_name = smtp_config.get("sender_name", "Lumen Hub")

    if not host:
        raise HTTPException(
            status_code=500,
            detail="SMTP host not configured. Set smtp_host environment variable.",
        )

    if not username:
        raise HTTPException(
            status_code=500,
            detail="SMTP username not configured. Set smtp_username environment variable.",
        )

    # Create SSL context with minimum TLS version
    ssl_context = _create_ssl_context(tls_version)

    import smtplib
    from email.message import EmailMessage
    from email.utils import make_msgid

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{sender_name} <{sender_email}>" if sender_email else "Lumen Hub <no-reply@lumen-hub.local>"
    msg["To"] = to_email
    msg["Message-ID"] = make_msgid()
    msg.set_content(text_content or "")
    msg.add_alternative(html_content, subtype="html")

    try:
        async with smtplib.SMTP(host, port, timeout=timeout) as server:
            if use_tls:
                server.starttls(context=ssl_context)
            server.login(username, password)
            server.send_message(msg)
        logger.info(f"Email sent successfully to {to_email}")
        return {"status": "sent", "to": to_email, "subject": subject}
    except smtplib.SMTPException as e:
        logger.error(f"SMTP error sending email to {to_email}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send email: {str(e)}",
        )
    except Exception as e:
        logger.error(f"Unexpected error sending email to {to_email}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error sending email: {str(e)}",
        )
