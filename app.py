from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
import os
import cv2
import numpy as np
from database.db import init_db, get_db
from auth.auth_routes import auth_bp
from werkzeug.utils import secure_filename
import datetime
import json

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'deepfake-secret-key-change-in-production')

# Upload Folder
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Register auth blueprint
app.register_blueprint(auth_bp)

# Initialize DB on startup
with app.app_context():
    init_db()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ─── Home / Landing Page ───────────────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("landing.html")


# ─── Dashboard ─────────────────────────────────────────────────────────────────
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        flash("Please login to access the dashboard.", "warning")
        return redirect(url_for("auth.login"))

    db = get_db()
    history = db.execute(
        "SELECT * FROM detections WHERE user_id = ? ORDER BY created_at DESC LIMIT 20",
        (session["user_id"],)
    ).fetchall()

    stats = db.execute(
        """SELECT
            COUNT(*) as total,
            SUM(CASE WHEN result = 'Real Image' THEN 1 ELSE 0 END) as real_count,
            SUM(CASE WHEN result != 'Real Image' THEN 1 ELSE 0 END) as fake_count
           FROM detections WHERE user_id = ?""",
        (session["user_id"],)
    ).fetchone()

    return render_template("dashboard.html",
                           history=history,
                           stats=stats,
                           username=session.get("username"))


# ─── Detect Page ───────────────────────────────────────────────────────────────
@app.route("/detect")
def detect():
    if "user_id" not in session:
        flash("Please login to use the detector.", "warning")
        return redirect(url_for("auth.login"))
    return render_template("detect.html", username=session.get("username"))


# ─── Predict Route (ORIGINAL LOGIC PRESERVED EXACTLY) ─────────────────────────
@app.route("/predict", methods=["POST"])
def predict():
    if "user_id" not in session:
        return jsonify({"error": "Not authenticated"}), 401

    if "file" not in request.files:
        return jsonify({"result": "No file uploaded"})

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"result": "No selected file"})

    if not allowed_file(file.filename):
        return jsonify({"result": "Invalid file type. Please upload an image (PNG, JPG, JPEG, GIF, BMP, WEBP)."})

    # Save File
    filename = secure_filename(file.filename)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_")
    filename = timestamp + filename
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    # Read Image
    image = cv2.imread(filepath)

    if image is None:
        return jsonify({"result": "Invalid Image"})

    # ── ORIGINAL DETECTION LOGIC (UNCHANGED) ──────────────────────────────────
    # Convert to Gray
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Blur Detection
    blur_value = cv2.Laplacian(gray, cv2.CV_64F).var()

    # Edge Detection
    edges = cv2.Canny(gray, 100, 200)
    edge_count = np.sum(edges > 0)

    # Mean Brightness
    brightness = np.mean(gray)

    # Fake Detection Logic
    if blur_value < 100 or brightness < 70:
        prediction = "Deepfake Detected"
        confidence = 89
    else:
        prediction = "Real Image"
        confidence = 94
    # ── END OF ORIGINAL LOGIC ─────────────────────────────────────────────────

    # Store in DB
    db = get_db()
    db.execute(
        """INSERT INTO detections (user_id, filename, result, confidence, blur_score, brightness, edges, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (session["user_id"], filename, prediction, confidence,
         round(blur_value, 2), round(float(brightness), 2), int(edge_count),
         datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    db.commit()

    return jsonify({
        "result": prediction,
        "confidence": confidence,
        "blur_score": round(blur_value, 2),
        "brightness": round(float(brightness), 2),
        "edges": int(edge_count),
        "image_url": "/" + filepath.replace("\\", "/")
    })


# ─── Profile ───────────────────────────────────────────────────────────────────
@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    stats = db.execute(
        """SELECT COUNT(*) as total,
            SUM(CASE WHEN result = 'Real Image' THEN 1 ELSE 0 END) as real_count,
            SUM(CASE WHEN result != 'Real Image' THEN 1 ELSE 0 END) as fake_count
           FROM detections WHERE user_id = ?""",
        (session["user_id"],)
    ).fetchone()

    return render_template("profile.html", user=user, stats=stats, username=session.get("username"))


# ─── Download Report ───────────────────────────────────────────────────────────
@app.route("/report/<int:detection_id>")
def download_report(detection_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = get_db()
    detection = db.execute(
        "SELECT * FROM detections WHERE id = ? AND user_id = ?",
        (detection_id, session["user_id"])
    ).fetchone()

    if not detection:
        flash("Report not found.", "danger")
        return redirect(url_for("dashboard"))

    report = {
        "report_id": detection_id,
        "filename": detection["filename"],
        "result": detection["result"],
        "confidence": f"{detection['confidence']}%",
        "blur_score": detection["blur_score"],
        "brightness": detection["brightness"],
        "edges": detection["edges"],
        "analyzed_at": detection["created_at"],
        "analyzed_by": session.get("username"),
        "tool": "DeepShield AI Detection Platform"
    }

    from flask import Response
    report_text = json.dumps(report, indent=2)
    return Response(
        report_text,
        mimetype="application/json",
        headers={"Content-Disposition": f"attachment; filename=report_{detection_id}.json"}
    )


if __name__ == "__main__":
    app.run(debug=True)
