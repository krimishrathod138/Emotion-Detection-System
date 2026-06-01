# 🎭 AI-Powered Emotion Detection System (EmotionAI)

A complete, production-ready web application that detects human facial emotions
in real time using Deep Learning (CNN) and Computer Vision. Built with Flask,
TensorFlow/Keras and OpenCV, featuring a premium SaaS-style dashboard, full
authentication, analytics, an admin panel, REST APIs and Docker deployment.

Detects **7 emotions**: 😊 Happy · 😢 Sad · 😠 Angry · 😨 Fear · 😲 Surprise · 🤢 Disgust · 😐 Neutral

---

## ✨ Features

| Area | Highlights |
|------|-----------|
| **Detection** | Live webcam, image upload, multi-face detection, confidence scores |
| **Auth** | Register, login, logout, forgot/change password, hashed passwords, sessions |
| **Dashboard** | Stat cards, pie/bar/line charts, weekly & monthly trends, insights |
| **History** | Search, filter (emotion/source/date), pagination, PDF & Excel export, delete |
| **Admin** | User management, role toggle, system analytics, audit logs, reports |
| **API** | JWT-secured REST endpoints for register/login/detect/upload/history/analytics |
| **UI/UX** | Dark/Light mode, responsive, animated, sidebar nav, Bootstrap 5 + Chart.js |
| **Security** | CSRF, password hashing, secure sessions, input validation, RBAC, audit logging |
| **Deploy** | Gunicorn, Dockerfile, docker-compose, SQLite (default) / MySQL |

---

## 🧱 Tech Stack

- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js
- **Backend:** Python, Flask, Flask-Login, Flask-WTF, SQLAlchemy
- **AI/ML:** TensorFlow, Keras, OpenCV, NumPy, Pandas, scikit-learn, Matplotlib
- **Database:** SQLite (default) / MySQL
- **Auth:** Flask-Login (web), JWT (API), Werkzeug password hashing
- **Deploy:** Gunicorn, Docker

---

## 📂 Project Structure

```
Emotion-Detection-System/
├── app.py                  # App factory + entry point
├── config.py               # Environment-driven configuration
├── extensions.py           # db, login_manager, csrf singletons
├── db_models.py            # SQLAlchemy models (User, Detection, AuditLog)
├── forms.py                # WTForms (validation + CSRF)
├── ai_engine.py            # CV + CNN inference engine (singleton)
├── utils.py                # Decorators, uploads, JWT, PDF/Excel reports
├── gunicorn_config.py      # Production server config
├── Dockerfile / docker-compose.yml
├── requirements.txt
├── database/
│   └── schema.sql          # SQL schema (reference / MySQL setup)
├── models/                 # emotion_model.h5 (created by build/train)
├── training/
│   ├── model_arch.py       # CNN architecture
│   ├── preprocess.py       # FER2013 load/clean/augment/split
│   ├── build_model.py      # Bootstrap an untrained .h5 (instant run)
│   ├── train.py            # Full training pipeline
│   ├── evaluate.py         # Accuracy + confusion matrix
│   ├── predict.py          # CLI single-image prediction
│   └── dataset/            # Place fer2013.csv here
├── routes/
│   ├── auth.py  detection.py  dashboard.py  admin.py  api.py
├── static/
│   ├── css/style.css       # Premium theme (light/dark)
│   ├── js/ (main, dashboard, detect, history, admin)
│   ├── images/  uploads/
├── templates/              # base + login/register/dashboard/detect/history/profile/admin/...
└── docs/                   # DOCUMENTATION.md, API.md, DEPLOYMENT.md
```

---

## 🚀 Quick Start (VS Code)

> Requires **Python 3.10 or 3.11** (TensorFlow 2.16 supports up to 3.11).

```bash
# 1. Open the project folder in VS Code, then in the terminal:
python -m venv venv

# 2. Activate the virtual environment
#    macOS/Linux:
source venv/bin/activate
#    Windows (PowerShell):
venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) configure environment
cp .env.example .env        # Windows: copy .env.example .env

# 5. Get a trained model (RECOMMENDED — real ~66% accuracy, no training needed)
#    Downloads a proven pre-trained FER2013 mini-Xception model.
curl -L -o models/emotion_model.h5 \
  https://github.com/oarriaga/face_classification/raw/master/trained_models/emotion_models/fer2013_mini_XCEPTION.102-0.66.hdf5
#    -- OR, with no download, create an (untrained) bootstrap model:
# python training/build_model.py

# 6. Run the app
python app.py
```

Open **http://localhost:5000**
(On macOS, port 5000 is often used by the AirPlay Receiver — run with a
different port: `PORT=8000 python app.py` → http://localhost:8000)

**Default admin login** (auto-seeded):
`admin@emotion.ai` / `Admin@123`

> The pre-trained model in step 5 gives real predictions (~66%, typical for
> FER2013). If you instead use `build_model.py`, the model has **random
> weights** — the app runs end-to-end but predictions aren't accurate until you
> train on FER2013 (see below).
>
> Pre-trained model credit: [oarriaga/face_classification](https://github.com/oarriaga/face_classification) (MIT).

---

## 🧠 Training the model (for real accuracy — 85%+ target)

1. Download **FER2013** from Kaggle and place `fer2013.csv` in
   `training/dataset/` (see `training/dataset/README.md`).
2. Train and evaluate:

```bash
python training/train.py --epochs 60 --batch-size 64
python training/evaluate.py
```

`train.py` saves the best model to `models/emotion_model.h5` (overwriting the
bootstrap). Restart the app to use the trained weights.

CLI test on a single image:
```bash
python training/predict.py path/to/face.jpg
```

---

## 🔌 REST API (JWT)

```bash
# Login -> get token
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@emotion.ai","password":"Admin@123"}'

# Use the token
curl http://localhost:5000/api/history -H "Authorization: Bearer <TOKEN>"
```

Full reference: [docs/API.md](docs/API.md)

---

## 🐳 Docker

```bash
docker compose up --build
# App available at http://localhost:8000
```

Details: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

---

## 🗄️ Using MySQL instead of SQLite

Set `DATABASE_URL` in `.env`:
```
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/emotion_db
```
Tables are created automatically on first run.

---

## 📖 Documentation

- [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) — abstract, architecture, design, testing, future scope
- [docs/API.md](docs/API.md) — REST API reference
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — local, Gunicorn & Docker deployment

---

## 🔐 Security

Password hashing (Werkzeug), CSRF protection (Flask-WTF), secure session
cookies, server-side input validation (WTForms), SQL-injection safety
(SQLAlchemy ORM), randomised secure file uploads, role-based access control
and audit logging.

---

## 📜 License

Released for educational and portfolio use. Built as a final-year /
software-engineering portfolio project.
