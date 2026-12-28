# HR Automation System

An ongoing HR Automation project designed to simplify HR operations through secure APIs, AI-powered recruitment assistance, and natural-language interaction.

## Overview

The **HR Automation System** aims to streamline human resource management by combining a Django REST Framework backend with AI-powered features. The project focuses on secure authentication, role-based access control, organizational data isolation, and intelligent recruitment workflows.

The system is currently under active development, with core backend functionality being developed alongside planned AI features.

## Key Features

### 🔐 Authentication & Authorization
- JWT-based authentication using Django REST Framework Simple JWT.
- User authentication and profile management.
- Role-based access control using Django's built-in Groups and Permissions.
- Protected API endpoints for authenticated users.
- Secure password-reset workflow.

### 🏢 Multi-Tenant Architecture
- Organizational hierarchy based on tenants, companies, and branches.
- Branch-level and organizational data isolation.
- User profiles associated with organizational units.
- Planned object-level permissions to prevent unauthorized access to individual HR records.

### 🤖 Natural-Language HR Assistant *(Planned / In Progress)*
- Interact with HR functionality using natural-language prompts.
- Explore HR information through conversational queries.
- Translate supported requests into appropriate backend operations.
- Enforce authentication, permissions, and organizational data boundaries when processing requests.

**Example prompts:**
- "Show me the employees in this branch."
- "Find employees whose attendance is incomplete."
- "Summarize the attendance records for this month."

### 📄 AI-Powered CV Scanning *(Planned / In Progress)*
- Scan uploaded CVs and resumes.
- Extract relevant candidate information.
- Identify skills, qualifications, education, and experience.
- Assist with matching candidate profiles against job requirements.
- Support recruiters in organizing and reviewing applications.

AI-generated results are intended to assist recruiters rather than replace human hiring decisions.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Backend framework |
| Django REST Framework | REST API development |
| PostgreSQL | Relational database |
| Simple JWT | Token-based authentication |
| Django Groups & Permissions | Role-based authorization |
| AI / LLM integration | Planned natural-language interaction |
| CV parsing and AI analysis | Planned recruitment assistance |

## Project Status

**Status: Work in Progress 🚧**

Current development focuses on building a secure backend foundation before integrating the complete AI functionality.

- [x] JWT authentication foundation
- [x] Django Groups and Permissions setup
- [x] Initial password-reset workflow
- [ ] Complete tenant, company, and branch data isolation
- [ ] Object-level authorization for HR records
- [ ] Natural-language HR assistant
- [ ] AI-powered CV scanning and candidate analysis
- [ ] Integration testing and end-to-end validation

*Checklist items reflect development progress and should be updated as functionality is completed and tested.*

## Getting Started

### Prerequisites

- Python 3.11 or a compatible version
- PostgreSQL
- Git
- pip

### Installation

**1. Clone the repository**

```bash
git clone <your-repository-url>
cd <repository-folder>
```

**2. Create and activate a virtual environment**

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Create a `.env` file for your local configuration. Typical settings include:

```env
SECRET_KEY=your-django-secret-key
DEBUG=True
DB_NAME=your_database_name
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432
```

Use the variable names expected by your Django settings. Never commit real secrets or production credentials.

**5. Apply database migrations**

```bash
python manage.py migrate
```

**6. Create an administrator account**

```bash
python manage.py createsuperuser
```

**7. Start the development server**

```bash
python manage.py runserver
```

The application will be available at:

`http://127.0.0.1:8000/`

## Authentication Endpoints

The following endpoints are part of the current authentication foundation:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/token/` | Obtain JWT access and refresh tokens |
| POST | `/api/token/refresh/` | Refresh an access token |
| GET | `/api/v1/accounts/me/` | Retrieve the authenticated user's information |

Additional endpoints may be available as development progresses.

## Security Principles

The project aims to follow these principles:

- Authenticate users before granting access to protected resources.
- Apply permissions on the backend rather than relying on frontend restrictions.
- Scope queries to the user's authorized tenant, company, or branch.
- Validate access to individual records before allowing sensitive operations.
- Keep secrets and credentials outside version control.
- Treat AI-generated outputs as untrusted input and validate proposed actions through authorized backend services.

## Future Enhancements

- AI-assisted candidate ranking and CV-to-job matching.
- Natural-language querying of authorized HR data.
- Automated recruitment workflows.
- Employee attendance and record management.
- HR reporting and analytics.
- Comprehensive authorization and integration tests.

## Disclaimer

This project is under active development. AI-assisted features and other planned functionality may not yet be available in a working form.

## License

A license has not yet been specified.
