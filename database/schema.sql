-- ============================================================
-- EmotionAI — Database Schema (reference / manual setup)
-- ============================================================
-- The application creates these tables automatically via SQLAlchemy
-- (db.create_all()). This file documents the schema and lets you
-- provision the database manually on SQLite or MySQL.
--
-- SQLite:  sqlite3 database/emotion.db < database/schema.sql
-- MySQL :  mysql -u root -p emotion_db < database/schema.sql
--          (remove AUTOINCREMENT notes; MySQL uses AUTO_INCREMENT)
-- ============================================================

-- ---------- Users ----------
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    fullname      VARCHAR(120) NOT NULL,
    email         VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'user',   -- 'user' | 'admin'
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users (email);

-- ---------- Emotion Detections ----------
CREATE TABLE IF NOT EXISTS emotion_detections (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    emotion     VARCHAR(30) NOT NULL,
    confidence  REAL NOT NULL DEFAULT 0.0,
    source      VARCHAR(20) NOT NULL DEFAULT 'image',     -- 'image' | 'webcam'
    image_path  VARCHAR(255),
    faces_count INTEGER DEFAULT 1,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_detections_user    ON emotion_detections (user_id);
CREATE INDEX IF NOT EXISTS idx_detections_emotion ON emotion_detections (emotion);
CREATE INDEX IF NOT EXISTS idx_detections_date    ON emotion_detections (created_at);

-- ---------- Audit Logs ----------
CREATE TABLE IF NOT EXISTS audit_logs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    action     VARCHAR(255) NOT NULL,
    user_id    INTEGER,
    ip_address VARCHAR(45),
    timestamp  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_logs_user ON audit_logs (user_id);

-- ============================================================
-- NOTE on the "Admin" concept
-- ------------------------------------------------------------
-- Admins are modelled as users with role = 'admin' (role-based access
-- control) rather than a separate table — this keeps a single identity
-- store and simplifies authentication. The default admin is seeded by the
-- application on first run (see config.py ADMIN_EMAIL / ADMIN_PASSWORD).
-- ============================================================

-- ---------- Seed default admin (password hash is set by the app) ----------
-- INSERT INTO users (fullname, email, password_hash, role)
-- VALUES ('System Administrator', 'admin@emotion.ai', '<generated-hash>', 'admin');
