# Product development plan

Each round completes one feature or repair. Future items are planned, not implemented claims.

## Current round

sms-otp-templates

## Roadmap

### project-skeleton — FastAPI/React project skeleton with basic structure

Status: done

Acceptance:
- Backend FastAPI app runs with health endpoint
- Frontend React+Vite+TS app builds and runs
- Docker compose with backend, frontend, PostgreSQL, Keycloak
- Basic CI workflow runs backend/frontend tests

Implementation: `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/api/health.py`, `backend/requirements.txt`, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `docker-compose.yaml`, `.github/workflows/ci.yml`

Tests: `backend/tests/test_health.py`, `frontend/src/__tests__/App.test.tsx`

### auth-foundation — OIDC/Keycloak authentication foundation

Status: done

Acceptance:
- Keycloak realm import works
- Backend validates JWT tokens
- Frontend login/logout flow works
- Protected API endpoints require valid token

Implementation: `backend/app/core/auth.py`, `backend/app/api/auth.py`, `backend/app/core/security.py`, `frontend/src/hooks/useAuth.tsx`, `frontend/src/services/auth.ts`, `frontend/src/pages/Login.tsx`

Tests: `backend/tests/test_auth.py`, `frontend/src/__tests__/Auth.test.tsx`, `frontend/src/__tests__/useAuth.test.tsx`

### sms-otp-templates — SMS OTP template management with newline support (Issue #6435)

Status: done

Acceptance:
- Create/update SMS templates with newlines
- WebOTP-compatible format validation
- Template preview shows rendered output

Implementation: `backend/app/api/sms_templates.py`, `backend/app/main.py`, `frontend/src/types/index.ts`, `frontend/src/services/smsTemplates.ts`, `frontend/src/components/smsTemplates/SMSTemplateList.tsx`, `frontend/src/components/smsTemplates/SMSTemplateForm.tsx`, `frontend/src/pages/SMSTemplates.tsx`, `frontend/src/App.tsx`, `frontend/src/index.css`

Tests: `backend/tests/test_sms_templates.py`, `frontend/src/__tests__/SMSTemplateForm.test.tsx`

### project-health-monitoring — Postgres project health monitoring (Issue #40617)

Status: done

Acceptance:
- Detect missing pg_pgrst_no_exposed_schemas
- Auto-create required schemas on project init
- Health dashboard shows PostgREST status

Implementation: `backend/app/api/health.py - schema_health_check endpoint with pg_pgrst_no_exposed_schemas detection`

Tests: `backend/tests/test_health.py::test_schema_health_check`

### smtp-office365-support — Custom SMTP with Office 365/Outlook support (Issue #34425)

Status: in_progress

Acceptance:
- TLS 1.2+ configuration for Office 365
- Connection timeout handling
- Test email sending works

Implementation: `backend/app/core/config.py - smtp_office365, smtp_tls_version properties`, `backend/app/core/email.py - send_email utility`, `backend/app/api/email.py - email sending endpoints`

Tests: `backend/tests/test_email.py`

