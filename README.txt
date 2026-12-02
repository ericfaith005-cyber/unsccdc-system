UNSCCDC Classroom 2.0 — Stage 1

Features:
- Unique 6-character classroom codes
- Host ownership
- Waiting room / join requests
- Host approve/reject
- Role-aware LiveKit permissions
- Classroom-wide settings
- Attendance records
- Educational-purpose notice
- Classroom end workflow
- Recording metadata model for the next stage
- Backward-compatible /api/classroom/token/ endpoint

Install:
1. Copy classroom_models.py, classroom_views.py, classroom_admin.py into api\
2. Copy update_classroom2_backend.ps1 into the UNSCCDC_BRAIN root
3. Run:
   powershell -ExecutionPolicy Bypass -File .\update_classroom2_backend.ps1
4. Then:
   python manage.py makemigrations api
   python manage.py migrate
   python manage.py check

The new token endpoint remains compatible with the currently working classroom when no session_code is sent.
