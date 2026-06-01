# AI-Powered Emotion Detection System — Project Documentation

> Final-year / portfolio project documentation. Covers the full software
> engineering lifecycle: motivation, design, implementation, testing and future
> scope.

---

## 1. Abstract

The AI-Powered Emotion Detection System (EmotionAI) is a web-based application
that recognises human facial emotions in real time using deep learning and
computer vision. A Convolutional Neural Network (CNN) trained on the FER2013
dataset classifies faces into seven emotions — **Happy, Sad, Angry, Fear,
Surprise, Disgust and Neutral** — from a live webcam feed or uploaded images,
including multiple faces at once. The system reports the detected emotion, a
confidence score and a timestamp, persists a searchable detection history, and
visualises trends through an interactive analytics dashboard. It includes secure
authentication, an administrative panel with role-based access control, exportable
PDF/Excel reports and a JWT-secured REST API, and is packaged for Docker
deployment.

---

## 2. Introduction

Emotions are central to human communication. Automating their recognition has
applications in mental-health monitoring, e-learning engagement analysis,
customer-experience research, driver-safety systems and human–computer
interaction. Advances in deep learning — particularly CNNs — have made reliable
facial-expression recognition practical on commodity hardware. EmotionAI brings
this capability into an accessible, full-stack web product with the surrounding
features (auth, history, analytics, admin, API) expected of a real application.

---

## 3. Problem Statement

Manually interpreting emotional states is subjective, non-scalable and
impractical for continuous or large-scale monitoring. Existing tools are often
desktop-bound, lack persistence/analytics, expose no API and are not deployable.
There is a need for an **accurate, real-time, web-based, multi-face** emotion
detection system that also stores results, presents analytics and is secure and
deployable.

---

## 4. Objectives

1. Detect facial emotions in real time from webcam and uploaded images.
2. Classify into 7 standard emotion categories with confidence scores.
3. Support simultaneous multi-face detection.
4. Persist a per-user, searchable, filterable detection history.
5. Provide an analytics dashboard (distribution, weekly/monthly trends).
6. Implement secure authentication and role-based admin features.
7. Expose a documented REST API (JWT).
8. Achieve a target validation accuracy of **85%+** on FER2013.
9. Be production-ready (Gunicorn, Docker, SQLite/MySQL).

---

## 5. Literature Review (summary)

- **FER2013 (Goodfellow et al., 2013)** — benchmark 48×48 grayscale facial
  expression dataset; human accuracy ≈ 65±5%, strong CNNs reach 70–75%+.
- **CNNs for FER** — VGG-style and residual architectures with batch
  normalisation, dropout and augmentation dominate the benchmark.
- **Haar Cascades (Viola–Jones, 2001)** — fast, lightweight face detection,
  well-suited to real-time browser-fed pipelines.
- **Transfer learning & attention** — modern improvements (e.g. ResNet/
  EfficientNet backbones, attention) push accuracy higher at greater cost.

EmotionAI adopts a compact VGG-style CNN with batch-norm, dropout, class
weighting and augmentation — a strong accuracy/efficiency balance for FER2013.

---

## 6. Existing System

- Standalone desktop scripts (OpenCV + a model) with no UI, persistence or auth.
- Cloud emotion APIs — accurate but paid, privacy-sensitive and not customisable.
- Research notebooks — not deployable end-products.

**Limitations:** no history/analytics, no multi-user support, no admin/RBAC, no
API, limited or no deployment story.

---

## 7. Proposed System

A full-stack Flask application that:
- Runs CNN inference server-side via a cached singleton engine.
- Accepts webcam frames (base64) and uploads (multipart); supports multi-face.
- Stores every detection per user and renders analytics with Chart.js.
- Adds authentication, RBAC admin panel, audit logs, and PDF/Excel exports.
- Provides a JWT REST API and ships with Docker/Gunicorn config.

---

## 8. System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Client (Browser)                        │
│  Bootstrap 5 UI · Chart.js · Webcam (getUserMedia) · Fetch     │
└───────────────▲───────────────────────────────┬───────────────┘
                │ HTTPS (HTML / JSON)            │ base64 frame / file
                │                                ▼
┌───────────────┴───────────────────────────────────────────────┐
│                     Flask Application (app.py)                  │
│  ┌──────────┬───────────┬───────────┬─────────┬──────────────┐ │
│  │  auth    │ detection │ dashboard │  admin  │   api (JWT)   │ │ Blueprints
│  └────┬─────┴─────┬─────┴─────┬─────┴────┬────┴───────┬──────┘ │
│       │           │           │          │            │        │
│  Flask-Login  ai_engine   SQLAlchemy   RBAC       utils(JWT/   │
│  Flask-WTF   (CNN+OpenCV)   models   decorators    reports)    │
└───────┬───────────┬───────────┬──────────────────────┬─────────┘
        │           │           │                      │
        ▼           ▼           ▼                      ▼
   Sessions   emotion_model  Database (SQLite/MySQL)  PDF/XLSX
   /CSRF      .h5 + Haar     users·detections·logs    (reportlab/
                                                       openpyxl)
```

**Inference pipeline:** image → grayscale → Haar cascade face detection →
per-face crop → resize 48×48 → normalise → CNN softmax → emotion + confidence →
annotate/persist.

---

## 9. Use Case Diagram (description)

**Actors:** Guest, Registered User, Administrator.

- **Guest:** Register, Login, Reset Password.
- **Registered User:** Login/Logout, Detect (webcam/upload), View Dashboard &
  Analytics, View/Search/Filter History, Export (PDF/Excel), Delete record,
  Manage Profile, Change Password, Use REST API.
- **Administrator:** *(all user capabilities, plus)* View System Analytics,
  Manage Users (delete / toggle role), View Audit Logs, Export System Reports.

`<<include>>`: Detect → Authenticate; Admin actions → Authorize (RBAC).

---

## 10. Flowchart (description) — Emotion Detection

```
Start
  └─ User opens Detect page
       ├─ Webcam path:  Start camera → capture frame → POST /detect/webcam
       └─ Upload path:  Select image  → submit       → POST /detect/upload
  → Server decodes image
  → Convert to grayscale
  → Haar cascade: faces found?
       ├─ No  → return "No face detected"
       └─ Yes → for each face: crop → 48×48 → normalise → CNN predict
                → argmax → emotion + confidence
  → Persist dominant face (history) [+ audit log]
  → Return JSON → client renders boxes, labels, scores, insight
End
```

---

## 11. Database Design

### Entity–Relationship (description)

- **USER** (1) ──< (N) **EMOTION_DETECTION** — a user has many detections.
- **USER** (1) ──< (N) **AUDIT_LOG** — a user generates many log entries.
- Admins are USERs with `role = 'admin'` (single identity store + RBAC).

```
USERS                EMOTION_DETECTIONS            AUDIT_LOGS
-----                ------------------            ----------
id (PK)        1───* id (PK)               *───1  id (PK)
fullname             user_id (FK→users.id)        action
email (UQ)           emotion                       user_id (FK→users.id)
password_hash        confidence                    ip_address
role                 source                        timestamp
created_at           image_path
                     faces_count
                     created_at
```

See [`database/schema.sql`](../database/schema.sql) for the DDL. Tables are also
auto-created by SQLAlchemy on first run.

| Table | Key columns | Notes |
|-------|-------------|-------|
| `users` | id, email(UQ), password_hash, role | Hashed passwords; role-based access |
| `emotion_detections` | id, user_id(FK), emotion, confidence, source, image_path, faces_count, created_at | Indexed by user/emotion/date |
| `audit_logs` | id, action, user_id(FK), ip_address, timestamp | Security/activity trail |

---

## 12. AI Model Design

- **Input:** 48×48×1 grayscale face crop.
- **Architecture:** 4 convolutional blocks (Conv-BN-Conv-BN-MaxPool-Dropout)
  with growing depth 64→128→256→512, then Flatten → Dense(256)-BN-Dropout →
  Dense(7, softmax). See [`training/model_arch.py`](../training/model_arch.py).
- **Regularisation:** Batch Normalisation + progressive Dropout (0.25→0.5).
- **Optimiser/Loss:** Adam + categorical cross-entropy.
- **Data pipeline:** clean malformed rows → normalise → one-hot →
  official train/val/test split → augmentation (rotation, shift, zoom, flip) →
  **balanced class weights** (FER2013 is imbalanced, esp. *Disgust*).
- **Callbacks:** EarlyStopping, ReduceLROnPlateau, ModelCheckpoint(best).
- **Evaluation:** test accuracy, per-class precision/recall/F1, confusion matrix.
- **Target:** 85%+ (achievable with ~60–100 epochs on GPU; competitive FER2013
  results commonly fall in the 70s–80s — accuracy depends on epochs/hardware).

---

## 13. API Documentation

Full REST reference (endpoints, payloads, status codes, cURL examples) is in
[`docs/API.md`](API.md). Endpoints: `POST /register`, `POST /login`,
`POST /logout`, `POST /detect`, `POST /upload`, `GET /history`,
`GET /analytics`, `GET /profile` — all under `/api`, JWT-secured where noted.

---

## 14. Testing

| Type | What is verified |
|------|------------------|
| **Unit** | Password hashing, JWT issue/verify, file-type validation, preprocessing shapes |
| **Integration** | Auth flow (register→login→protected route), detection→DB persistence, export endpoints |
| **API** | Each REST endpoint: success + error (400/401/409/503) paths |
| **UI/Manual** | Webcam permission, multi-face boxes, theme toggle, responsive layout, charts |
| **Model** | `evaluate.py`: accuracy, classification report, confusion matrix |
| **Security** | CSRF on forms, RBAC on admin routes, open-redirect guard on login `next` |

### Sample test cases

| # | Scenario | Input | Expected |
|---|----------|-------|----------|
| T1 | Register valid | name/email/pass(≥8) | 201 / redirect to login |
| T2 | Duplicate email | existing email | error flash / 409 (API) |
| T3 | Login wrong pass | bad password | "Invalid email or password" |
| T4 | Upload non-face | landscape photo | "No face detected" |
| T5 | Upload face | portrait | emotion + confidence shown, row in history |
| T6 | Admin route as user | /admin as role=user | 403 Forbidden |
| T7 | API without token | GET /api/history | 401 |
| T8 | Export PDF | click PDF | downloadable report |

---

## 15. Future Scope

- Higher-accuracy backbones (ResNet/EfficientNet), attention, ensembles.
- Video-file emotion timeline analysis and aggregation.
- Audio + facial **multimodal** emotion fusion.
- Real-time WebSocket streaming instead of polling.
- Per-user model fine-tuning and emotion-trend alerts.
- Mobile app (React Native / Flutter) consuming the REST API.
- Cloud auto-scaling, GPU inference, model versioning (MLflow).
- Privacy: on-device inference, GDPR data-retention controls.

---

## 16. Conclusion

EmotionAI demonstrates an end-to-end, production-minded application that unites
deep learning, computer vision and modern full-stack web engineering. It meets
its objectives — real-time multi-face emotion detection, confidence scoring,
persistent analytics, secure multi-user access with an admin panel, a documented
REST API and containerised deployment — while remaining extensible. The clean,
layered architecture (factory + blueprints + ORM + singleton inference engine)
and the complete training/evaluation pipeline make it a solid foundation for both
academic evaluation and real-world enhancement.
