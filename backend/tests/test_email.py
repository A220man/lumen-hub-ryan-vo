"""Email sending tests with Office 365/TLS 1.2+ support."""

import pytest
from unittest.mock import patch, MagicMock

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
