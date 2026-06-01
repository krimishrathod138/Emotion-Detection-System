# EmotionAI — Deployment Guide

## 1. Prerequisites

- Python **3.10 / 3.11** (TensorFlow 2.16 requirement)
- pip, virtualenv
- (Optional) Docker & Docker Compose
- (Optional) MySQL 8 if not using SQLite

---

## 2. Local development

```bash
python -m venv venv
source venv/bin/activate           # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
python training/build_model.py     # create an initialised model
python app.py
```
App: http://localhost:5000 · Admin: `admin@emotion.ai` / `Admin@123`

---

## 3. Production with Gunicorn

```bash
export FLASK_CONFIG=production
export SECRET_KEY="$(python -c 'import secrets;print(secrets.token_hex(32))')"
export JWT_SECRET_KEY="$(python -c 'import secrets;print(secrets.token_hex(32))')"
gunicorn -c gunicorn_config.py "app:create_app()"
```
Serves on `0.0.0.0:8000`. Put **Nginx** in front for TLS termination and static
file serving.

### Example Nginx reverse proxy
```nginx
server {
    listen 80;
    server_name your-domain.com;
    client_max_body_size 16M;

    location /static/ {
        alias /path/to/Emotion-Detection-System/static/;
        expires 30d;
    }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
> ⚠️ Webcam capture (`getUserMedia`) requires **HTTPS** (or `localhost`).
> Use a real TLS certificate (e.g. Let's Encrypt) in production.

---

## 4. Docker

```bash
# Build & run
docker compose up --build
# App: http://localhost:8000
```

Volumes persist the database, uploads and model across restarts. To use a
**trained** model, place `emotion_model.h5` in `./models` before starting (it's
mounted into the container).

### Plain Docker
```bash
docker build -t emotionai .
docker run -p 8000:8000 \
  -e SECRET_KEY=change-me -e JWT_SECRET_KEY=change-me \
  -v $(pwd)/database:/app/database \
  -v $(pwd)/models:/app/models \
  emotionai
```

---

## 5. MySQL backend

1. Create the database:
   ```sql
   CREATE DATABASE emotion_db CHARACTER SET utf8mb4;
   ```
2. Set in `.env`:
   ```
   DATABASE_URL=mysql+pymysql://user:password@localhost:3306/emotion_db
   ```
3. Start the app — tables are created automatically. (Or load
   `database/schema.sql` manually.)

---

## 6. Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `FLASK_CONFIG` | development | development / production / testing |
| `SECRET_KEY` | dev value | Flask session/CSRF signing |
| `JWT_SECRET_KEY` | = SECRET_KEY | API token signing |
| `JWT_EXPIRES_HOURS` | 12 | Token lifetime |
| `DATABASE_URL` | SQLite | DB connection string |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | admin@emotion.ai / Admin@123 | Seeded admin |
| `PORT` | 5000 (dev) / 8000 (prod) | Listen port |

---

## 7. Production checklist

- [ ] Set strong `SECRET_KEY` and `JWT_SECRET_KEY`
- [ ] Change the default admin password
- [ ] Serve over HTTPS (required for webcam + secure cookies)
- [ ] Use a trained `emotion_model.h5`
- [ ] Restrict `MAX_CONTENT_LENGTH` / validate uploads (already enforced)
- [ ] Configure DB backups
- [ ] Run behind Nginx/your platform's proxy
