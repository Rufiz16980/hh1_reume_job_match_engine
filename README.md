# ResumeMatcher – Phase 1

## 1) Run infra (Postgres + Redis)
docker-compose up -d

## 2) Configure env
cp .env.example .env
# edit DATABASE_URL / JWT_SECRET if needed

## 3) Alembic init & migrate
alembic init alembic             # only once, if folder not created
# Set sqlalchemy.url in alembic.ini to match DATABASE_URL or pass -x
alembic revision --autogenerate -m "init"
alembic upgrade head

## 4) Run API
uvicorn app.main:app --reload

## 5) Test
pytest -q

### Endpoints
- POST /auth/signup
- POST /auth/login
- POST /resume/upload (multipart, file=...)
- GET  /search/jobs?q=python&area=160
