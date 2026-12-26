# Secure Notes API

A small FastAPI application demonstrating secure registration/login, password hashing, JWT authentication, role-based access control, input validation, rate limiting, and parameterized database access.

## Run
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Set a strong secret before starting:
```bash
# Linux/macOS
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
# PowerShell
$env:SECRET_KEY = [guid]::NewGuid().ToString() + [guid]::NewGuid().ToString()
```

Start:
```bash
uvicorn app:app --reload
```
Open http://127.0.0.1:8000/docs

## API
- `POST /register` — create a normal user
- `POST /login` — receive access token
- `GET /me` — current account
- `GET /admin/users` — admin-only user listing
- `POST /notes` — create a note
- `GET /notes` — list your own notes
- `DELETE /notes/{note_id}` — delete your own note

## Security notes
- Passwords are hashed using Argon2 via pwdlib; plaintext passwords are never stored.
- JWT tokens are signed with HS256 and have an expiry.
- Notes are scoped to the authenticated user.
- SQLAlchemy ORM uses bound parameters.
- Registration/login have a simple in-memory IP rate limiter for local demonstration.
- New users are always assigned the `user` role. Promote an account to `admin` manually in the database only for local testing.

This is a teaching sample, not a production-ready identity platform. Before deployment add HTTPS, persistent/shared rate limiting, refresh-token rotation, email verification, audit logging, secrets management, migrations, backups, security review and automated tests. Do not expose the development server publicly.
