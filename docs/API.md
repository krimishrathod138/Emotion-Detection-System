# EmotionAI — REST API Reference

Base URL: `http://localhost:5000/api`

All endpoints accept/return **JSON**. Protected endpoints require a JWT in the
`Authorization: Bearer <token>` header (obtained via `/api/login`). The API is
exempt from form-CSRF.

---

## Authentication

### POST `/api/register`
Create a new account.

**Body**
```json
{ "fullname": "Jane Doe", "email": "jane@example.com", "password": "secret123" }
```
**201**
```json
{ "message": "Account created", "user": { "id": 2, "email": "jane@example.com", "role": "user", ... } }
```
**Errors:** `400` validation, `409` email exists.

---

### POST `/api/login`
Obtain a JWT.

**Body**
```json
{ "email": "jane@example.com", "password": "secret123" }
```
**200**
```json
{ "token": "<JWT>", "token_type": "Bearer", "user": { ... } }
```
**Errors:** `401` invalid credentials.

---

### POST `/api/logout`  🔒
Stateless acknowledgement (client discards the token).
**200** `{ "message": "Logged out" }`

---

## Detection

### POST `/api/detect`  🔒
Detect emotions from a base64 image (e.g. a webcam frame).

**Body**
```json
{ "image": "data:image/jpeg;base64,/9j/4AAQ...", "save": true }
```
**200**
```json
{
  "count": 1,
  "faces": [
    {
      "emotion": "Happy",
      "confidence": 92.4,
      "emoji": "😊",
      "insight": "Great energy! ...",
      "box": [120, 80, 200, 200],
      "scores": { "Angry": 0.5, "Happy": 92.4, "Neutral": 3.1, ... }
    }
  ],
  "record_id": 17
}
```
**Errors:** `400` no image, `503` model not built/trained.

---

### POST `/api/upload`  🔒
Detect emotions from a multipart image file.

**Form-data:** `image=<file>`

**200**
```json
{ "count": 2, "faces": [ ... ], "image_url": "/static/uploads/ab12.jpg", "record_id": 18 }
```

---

## Data

### GET `/api/history?limit=50`  🔒
Returns the caller's detection records (newest first, max 200).
```json
{ "count": 2, "detections": [ { "id": 18, "emotion": "Sad", "confidence": 78.2, "date": "2026-06-01", "time": "12:30:01", ... } ] }
```

### GET `/api/analytics`  🔒
Emotion distribution for the caller.
```json
{ "total": 12, "distribution": { "Happy": 5, "Sad": 2, "Angry": 1, "Fear": 0, "Surprise": 1, "Disgust": 0, "Neutral": 3 } }
```

### GET `/api/profile`  🔒
```json
{ "user": { "id": 2, "fullname": "Jane Doe", "email": "jane@example.com", "role": "user", "total_detections": 12 } }
```

---

## Status codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 201 | Created |
| 400 | Bad request / validation |
| 401 | Unauthorized / invalid token |
| 403 | Forbidden (RBAC) |
| 404 | Not found |
| 409 | Conflict (duplicate email) |
| 500 | Server error |
| 503 | Model unavailable (run `build_model.py` / `train.py`) |

🔒 = requires `Authorization: Bearer <token>`

---

## cURL examples

```bash
# Register
curl -X POST http://localhost:5000/api/register \
  -H "Content-Type: application/json" \
  -d '{"fullname":"Jane","email":"jane@x.com","password":"secret123"}'

# Login
TOKEN=$(curl -s -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"jane@x.com","password":"secret123"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")

# Upload an image for detection
curl -X POST http://localhost:5000/api/upload \
  -H "Authorization: Bearer $TOKEN" -F "image=@face.jpg"

# History
curl http://localhost:5000/api/history -H "Authorization: Bearer $TOKEN"
```
