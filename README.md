# DeepShield AI 🛡️

**Professional AI-Powered Deepfake Detection Platform**

A full-stack Flask web application for detecting deepfake and AI-generated images using computer vision analysis.

---

## ✨ Features

- 🔐 **User Authentication** — Signup, login, logout with hashed passwords
- 🖼️ **AI Detection** — Blur analysis, edge detection, brightness analysis
- 📊 **Dashboard** — Detection history, stats, confidence scores
- 🎨 **Modern UI** — Dark theme, responsive, smooth animations
- 📁 **Drag & Drop** — Upload images by dragging or clicking
- 📥 **Download Reports** — Export detection results as JSON
- 🔒 **Secure** — Password hashing with Werkzeug, session management

---

## 🚀 Quick Start

### 1. Clone / Extract the project

```bash
cd deepfake_pro
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

```bash
cp .env.example .env
# Edit .env and set a strong SECRET_KEY
```

### 5. Run the application

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## 📁 Project Structure

```
deepfake_pro/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── README.md                 # This file
│
├── auth/
│   ├── __init__.py
│   └── auth_routes.py        # Login, signup, logout routes
│
├── database/
│   ├── __init__.py
│   ├── db.py                 # SQLite setup & helpers
│   └── deepshield.db         # SQLite database (auto-created)
│
├── templates/
│   ├── base.html             # Base layout with navbar & footer
│   ├── landing.html          # Public landing page
│   ├── login.html            # Login page
│   ├── signup.html           # Signup page
│   ├── dashboard.html        # User dashboard
│   ├── detect.html           # Image detection page
│   └── profile.html          # User profile page
│
├── static/
│   ├── css/
│   │   └── main.css          # All styles
│   ├── js/
│   │   ├── main.js           # Global JS (navbar, flash)
│   │   └── detect.js         # Detection page logic
│   └── uploads/              # Uploaded images stored here
│
└── uploads/                  # Original project uploads
```

---

## 🧠 How Detection Works

The AI detection pipeline (unchanged from original) uses three OpenCV metrics:

| Metric | Method | Threshold |
|--------|--------|-----------|
| **Blur Score** | Laplacian variance | < 100 → suspicious |
| **Brightness** | Mean pixel value | < 70 → suspicious |
| **Edge Count** | Canny edge detection | Reference metric |

**Verdict logic:**
- If `blur_score < 100` OR `brightness < 70` → **Deepfake Detected** (89% confidence)
- Otherwise → **Real Image** (94% confidence)

---

## 🗄️ Database Schema

### `users` table
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| username | TEXT | Unique username |
| email | TEXT | Unique email |
| password | TEXT | Bcrypt hashed |
| created_at | TEXT | ISO timestamp |

### `detections` table
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| user_id | INTEGER | Foreign key → users |
| filename | TEXT | Saved filename |
| result | TEXT | Prediction result |
| confidence | INTEGER | Confidence % |
| blur_score | REAL | Laplacian variance |
| brightness | REAL | Mean brightness |
| edges | INTEGER | Edge pixel count |
| created_at | TEXT | ISO timestamp |

---

## 🔒 Security Notes

- Passwords are hashed using `werkzeug.security.generate_password_hash` (PBKDF2-SHA256)
- Sessions use Flask's signed cookie sessions
- File uploads are sanitized with `werkzeug.utils.secure_filename`
- File type validation on both client and server side
- Max upload size: 16MB

**For production, make sure to:**
- Set a strong `SECRET_KEY` in `.env`
- Set `FLASK_DEBUG=False`
- Use a production WSGI server (Gunicorn, uWSGI)
- Enable HTTPS

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| Flask | Web framework |
| opencv-python-headless | Image processing & detection |
| numpy | Numerical computations |
| werkzeug | Password hashing, file utils |
| python-dotenv | Environment variable loading |

---

## 🛠️ Troubleshooting

**`ModuleNotFoundError: No module named 'cv2'`**
```bash
pip install opencv-python-headless
```

**Database not created automatically?**
```bash
python -c "from database.db import init_db; init_db()"
```

**Port already in use?**
```bash
# Edit app.py last line:
app.run(debug=True, port=5001)
```

---

## 📄 License

This project is for educational and personal use.
