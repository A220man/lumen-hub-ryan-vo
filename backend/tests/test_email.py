"""Email sending tests with Office 365/TLS 1.2+ support."""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from app.core.config import get_settings, Settings
from app.core.email import _create_ssl_context, _get_smtp_config


class TestSSLContext:
    """Tests for TLS context creation."""

    def test_tls12_context_minimum_version(self):
        """TLSv1.2 should set minimum version to TLSv1.2."""
        import ssl
        context = _create_ssl_context("TLSv1.2")
        assert context.minimum_version == ssl.TLSVersion.TLSv1_2

    def test_tls13_context_minimum_version(self):
        """TLSv1.3 should set minimum version to TLSv1.3."""
        import ssl
        context = _create_ssl_context("TLSv1.3")
        assert context.minimum_version == ssl.TLSVersion.TLSv1_3

    def test_fallback_tls12(self):
        """Fallback should set minimum version to TLSv1.2."""
        import ssl
        context = _create_ssl_context("TLSv1.0")
        assert context.minimum_version == ssl.TLSVersion.TLSv1_2


class TestSMTPConfig:
    """Tests for SMTP configuration generation."""

    def test_office365_default_host(self):
        """Office 365 should default host to smtp.office365.com."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=True, smtp_host=None)
        config = _get_smtp_config(settings)
        assert config["host"] == "smtp.office365.com"
        assert config["use_tls"] is True

    def test_office365_custom_host(self):
        """Office 365 with custom host should use the custom host."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=True, smtp_host="custom.smtp.example.com")
        config = _get_smtp_config(settings)
        assert config["host"] == "custom.smtp.example.com"
        assert config["use_tls"] is True

    def test_office365_tls_version(self):
        """Office 365 should force TLS and use at least TLSv1.2."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=True, smtp_tls_version="TLSv1.2")
        config = _get_smtp_config(settings)
        assert config["use_tls"] is True
        assert config["tls_version"] == "TLSv1.2"

    def test_standard_smtp_no_tls_force(self):
        """Standard SMTP (non-Office 365) should respect settings.smtp_use_tls."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=False, smtp_use_tls=False)
        config = _get_smtp_config(settings)
        assert config["use_tls"] is False

    def test_standard_smtp_default_tls(self):
        """Standard SMTP default should have use_tls=True."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=False)
        config = _get_smtp_config(settings)
        assert config["use_tls"] is True


class TestEffectiveTimeout:
    """Tests for effective timeout calculation."""

    def test_standard_timeout(self):
        """Standard settings should return smtp_timeout."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=False, smtp_timeout=30)
        assert settings.effective_smtp_timeout == 30

    def test_office365_increased_timeout(self):
        """Office 365 should return max(smtp_timeout, 60)."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=True, smtp_timeout=30)
        assert settings.effective_smtp_timeout == 60

    def test_office365_longer_than_default(self):
        """Office 365 with long timeout should keep the long timeout."""
        from app.core.config import Settings
        settings = Settings(smtp_office365=True, smtp_timeout=120)
        assert settings.effective_smtp_timeout == 120


class TestSendEmail:
    """Tests for send_email function with mocked SMTP."""

    @pytest.mark.asyncio
    @patch("smtplib.SMTP")
    @patch("app.core.email.get_settings")
    async def test_send_email_office365_tls12(
        self,
        mock_get_settings: MagicMock,
        mock_smtp: MagicMock,
    ) -> None:
        """send_email should use Office 365 config with TLS 1.2."""
        # Arrange
        mock_settings = MagicMock()
        mock_settings.smtp_office365 = True
        mock_settings.smtp_host = None
        mock_settings.smtp_port = 587
        mock_settings.smtp_username = "user@example.com"
        mock_settings.smtp_password = "password123"
        mock_settings.smtp_use_tls = True
        mock_settings.smtp_tls_version = "TLSv1.2"
        mock_settings.smtp_sender_email = "sender@example.com"
        mock_settings.smtp_sender_name = "Lumen Hub"
        mock_settings.smtp_timeout = 30
        mock_settings.effective_smtp_timeout = 30
        # Office 365 increases timeout to max(30, 60) = 60
        mock_settings.effective_smtp_timeout = 60
        mock_get_settings.return_value = mock_settings

        # Mock SMTP server
        mock_server = MagicMock()
        mock_smtp.return_value.__aenter__ = AsyncMock(return_value=mock_server)
        mock_smtp.return_value.__aexit__ = AsyncMock(return_value=None)

        # Act
        from app.core.email import send_email
        result = await send_email(
            to_email="recipient@example.com",
            subject="Test subject",
            html_content="<p>Test</p>",
        )

        # Assert
        assert result["status"] == "sent"
        mock_smtp.assert_called_once_with("smtp.office365.com", 587, timeout=60)
        # Verify starttls was called
        mock_server.starttls.assert_called_once()
        # Verify login and send_message were called
        mock_server.login.assert_called_once_with("user@example.com", "password123")
        mock_server.send_message.assert_called_once()

    @pytest.mark.asyncio
    @patch("smtplib.SMTP")
    @patch("app.core.email.get_settings")
    async def test_send_email_standard_tls13(
        self,
        mock_get_settings: MagicMock,
        mock_smtp: MagicMock,
    ) -> None:
        """send_email should use standard config with TLS 1.3."""
        # Arrange
        mock_settings = MagicMock()
        mock_settings.smtp_office365 = False
        mock_settings.smtp_host = "smtp.example.com"
        mock_settings.smtp_port = 587
        mock_settings.smtp_username = "user@example.com"
        mock_settings.smtp_password = "password123"
        mock_settings.smtp_use_tls = True
        mock_settings.smtp_tls_version = "TLSv1.3"
        mock_settings.smtp_sender_email = "sender@example.com"
        mock_settings.smtp_sender_name = "Lumen Hub"
        mock_settings.smtp_timeout = 30
        mock_settings.effective_smtp_timeout = 30
        # Standard SMTP: effective_smtp_timeout returns smtp_timeout unchanged
        mock_settings.effective_smtp_timeout = 30
        mock_get_settings.return_value = mock_settings

        # Mock SMTP server
        mock_server = MagicMock()
        mock_smtp.return_value.__aenter__ = AsyncMock(return_value=mock_server)
        mock_smtp.return_value.__aexit__ = AsyncMock(return_value=None)

        # Act
        from app.core.email import send_email
        result = await send_email(
            to_email="recipient@example.com",
            subject="Test subject",
            html_content="<p>Test</p>",
        )

        # Assert
        assert result["status"] == "sent"
        mock_smtp.assert_called_once_with("smtp.example.com", 587, timeout=30)
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with("user@example.com", "password123")
        mock_server.send_message.assert_called_once()

    @pytest.mark.asyncio
    @patch("smtplib.SMTP")
    @patch("app.core.email.get_settings")
    async def test_send_email_no_tls(
        self,
        mock_get_settings: MagicMock,
        mock_smtp: MagicMock,
    ) -> None:
        """send_email should skip starttls when use_tls is False."""
        # Arrange
        mock_settings = MagicMock()
        mock_settings.smtp_office365 = False
        mock_settings.smtp_host = "smtp.example.com"
        mock_settings.smtp_port = 587
        mock_settings.smtp_username = "user@example.com"
        mock_settings.smtp_password = "password123"
        mock_settings.smtp_use_tls = False
        mock_settings.smtp_tls_version = "TLSv1.2"
        mock_settings.smtp_sender_email = "sender@example.com"
        mock_settings.smtp_sender_name = "Lumen Hub"
        mock_settings.smtp_timeout = 30
        mock_settings.effective_smtp_timeout = 30
        mock_get_settings.return_value = mock_settings

        # Mock SMTP server
        mock_server = MagicMock()
        mock_smtp.return_value.__aenter__ = AsyncMock(return_value=mock_server)
        mock_smtp.return_value.__aexit__ = AsyncMock(return_value=None)

        # Act
        from app.core.email import send_email
        result = await send_email(
            to_email="recipient@example.com",
            subject="Test subject",
            html_content="<p>Test</p>",
        )

        # Assert
        assert result["status"] == "sent"
        mock_smtp.assert_called_once_with("smtp.example.com", 587, timeout=30)
        # starttls should NOT be called when use_tls is False
        mock_server.starttls.assert_not_called()
        mock_server.login.assert_called_once_with("user@example.com", "password123")
        mock_server.send_message.assert_called_once()
