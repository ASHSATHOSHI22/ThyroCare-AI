# ThyroCare AI

**ThyroCare AI** is a full-stack thyroid ultrasound screening, symptom assessment, and patient-clinician collaboration platform powered by a **two-step YOLOv8n + XGBoost** machine learning pipeline.

---

## Architecture Overview

1. **Step 1 — YOLOv8n Nodule Detection** (`best.pt`):
   Detects thyroid nodules from uploaded ultrasound images (`conf=0.1`, `imgsz=640`, CPU inference) and generates annotated bounding-box visualizations.
2. **Step 2 — 23-Feature ROI Extraction & XGBoost Verification** (`xgboost_thyroid_model.pkl`, `feature_names.pkl`):
   Extracts 23 geometric, relative-scale, intensity, histogram-entropy, Sobel-edge, and contrast features from the primary nodule ROI to classify **Benign (0)** vs **Malignant (1)** and flag model disagreements for clinician review.
3. **Patient & Doctor Portals**:
   - **Patients**: Ultrasound screening upload, side-by-side original vs annotated scans, ReportLab PDF report export, explicit doctor report sharing/revocation, educational symptom checker with urgent red-flag triage, verified doctor booking, and scan deletion.
   - **Doctors**: Administrator verification workflow (`pending` → `verified`), patient-shared report queue, disagreement alerts, clinical observation & revision history logging, and appointment scheduling.
   - **Security**: Argon2id password hashing, opaque server-side `HttpOnly` cookie sessions (`thyrocare_session`), `X-CSRF-Token` verification, login rate limiting, private scan storage, and magic-byte/EXIF image validation.

---

## Project Structure

```text
ThyroCare-AI/
├── backend/
│   ├── app/
│   │   ├── models/         # SQLAlchemy relational schema
│   │   ├── routes/         # Auth, patient, doctor, scans, reports, appointments, symptoms, system
│   │   ├── services/       # Model loader, 23-feature extractor, YOLOv8, XGBoost, PDF, symptoms
│   │   ├── utils/          # Argon2id/cookie/CSRF security & ultrasound image validation
│   │   ├── config.py
│   │   ├── extensions.py
│   │   └── __init__.py     # Flask app factory
│   ├── models/             # best.pt, xgboost_thyroid_model.pkl, feature_names.pkl
│   ├── private_uploads/    # Protected original & annotated ultrasound scans (gitignored)
│   ├── tests/              # Pytest ML, security, and end-to-end clinical workflow suite
│   ├── .env.example
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── assets/symptom_images/
│   │   ├── components/
│   │   ├── context/
│   │   ├── layouts/
│   │   ├── pages/          # Splash, Landing, Auth, Patient, Doctor, ModelInsights
│   │   └── services/       # Axios client with cookie credentials & CSRF injection
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── docs/evaluation_assets/ # TN5000 training & evaluation plots
├── notebooks/              # Corrected TN5000 training & evaluation notebook
├── original_project/       # Original academic prototype reference
├── PROGRESS.md
└── README.md
```

---

## Local Setup & Running

### 1. Backend (Flask + ML Pipeline)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe run.py
```

Backend runs on `http://127.0.0.1:5000`.

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

*(On Windows PowerShell with restricted script execution policy, use `npm.cmd install` and `npm.cmd run dev`.)*

Frontend runs on `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:5000`.

### 3. Prototype Doctor Verification
Newly registered doctor accounts start in `pending` status and are blocked from accessing patient clinical records until verified. Use `/admin/verify-doctors` in the web app with the `ADMIN_VERIFICATION_KEY` value from `backend/.env` to approve doctor accounts in local testing.

---

## Running Tests

- **Backend (`pytest`)**:
  ```powershell
  .\backend\.venv\Scripts\pytest.exe backend\tests -v
  ```
- **Frontend (`vitest`) & Production Build**:
  ```powershell
  cd frontend
  npm test
  npm run build
  ```

---

## Medical Disclaimer
*ThyroCare AI is an educational and academic screening prototype. AI-generated nodule detections, raw model probability scores, and symptom assessments are not a medical diagnosis and do not replace evaluation by a qualified healthcare professional.*
