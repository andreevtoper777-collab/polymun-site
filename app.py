import sqlite3
import os
import json
from datetime import datetime
from contextlib import contextmanager

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_default_db = "/data/polymun.db" if os.path.isdir("/data") else os.path.join(BASE_DIR, "polymun.db")
DB_PATH = os.environ.get("POLYMUN_DB_PATH", _default_db)
ADMIN_PASSWORD = os.environ.get("POLYMUN_ADMIN_PASSWORD", "polymun2026admin")

app = FastAPI(title="POLYMUN")

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS committees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            language TEXT DEFAULT 'RU',
            max_delegates INTEGER DEFAULT 50,
            icon TEXT DEFAULT 'globe',
            registration_open BOOLEAN DEFAULT 0,
            sort_order INTEGER DEFAULT 0
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            university TEXT NOT NULL,
            faculty TEXT,
            year_of_study TEXT,
            committee_id INTEGER NOT NULL,
            preferred_country TEXT,
            experience TEXT,
            motivation TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY (committee_id) REFERENCES committees(id)
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM committees")
    if cursor.fetchone()[0] == 0:
        default_committees = [
            ("Совет Безопасности ООН", "Обсуждение вопросов международного мира и безопасности", "RU", 15, "shield", 1, 1),
            ("Генеральная Ассамблея ООН", "Главный совещательный орган ООН", "RU", 50, "globe", 1, 2),
            ("ЭКОСОС", "Экономический и Социальный Совет ООН", "RU", 30, "chart", 1, 3),
            ("Совет по правам человека", "Защита и продвижение прав человека во всем мире", "RU", 25, "users", 1, 4),
        ]
        cursor.executemany(
            "INSERT INTO committees (name, description, language, max_delegates, icon, registration_open, sort_order) VALUES (?, ?, ?, ?, ?, ?, ?)",
            default_committees
        )

    conn.commit()
    conn.close()


init_db()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin.html")


@app.get("/api/committees")
async def get_committees():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM committees ORDER BY sort_order")
    committees = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return committees


@app.post("/api/register")
async def register(
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(""),
    university: str = Form(...),
    faculty: str = Form(""),
    year_of_study: str = Form(""),
    committee_id: int = Form(...),
    preferred_country: str = Form(""),
    experience: str = Form(""),
    motivation: str = Form(""),
):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT registration_open FROM committees WHERE id = ?", (committee_id,))
    committee = cursor.fetchone()
    if not committee:
        conn.close()
        raise HTTPException(status_code=404, detail="Комитет не найден")
    if not committee["registration_open"]:
        conn.close()
        raise HTTPException(status_code=400, detail="Регистрация в этот комитет закрыта")

    cursor.execute("SELECT COUNT(*) as cnt FROM registrations WHERE email = ? AND committee_id = ?", (email, committee_id))
    if cursor.fetchone()["cnt"] > 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Вы уже зарегистрированы в этот комитет")

    cursor.execute(
        """INSERT INTO registrations 
           (full_name, email, phone, university, faculty, year_of_study, committee_id, preferred_country, experience, motivation)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (full_name, email, phone, university, faculty, year_of_study, committee_id, preferred_country, experience, motivation)
    )
    conn.commit()
    conn.close()
    return {"success": True, "message": "Заявка успешно отправлена!"}


@app.post("/api/admin/login")
async def admin_login(password: str = Form(...)):
    if password == ADMIN_PASSWORD:
        return {"success": True, "token": "admin"}
    raise HTTPException(status_code=401, detail="Неверный пароль")


@app.get("/api/admin/registrations")
async def get_registrations(committee_id: int = None):
    conn = get_db()
    cursor = conn.cursor()
    if committee_id:
        cursor.execute("""
            SELECT r.*, c.name as committee_name 
            FROM registrations r 
            JOIN committees c ON r.committee_id = c.id 
            WHERE r.committee_id = ?
            ORDER BY r.created_at DESC
        """, (committee_id,))
    else:
        cursor.execute("""
            SELECT r.*, c.name as committee_name 
            FROM registrations r 
            JOIN committees c ON r.committee_id = c.id 
            ORDER BY r.created_at DESC
        """)
    registrations = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return registrations


@app.get("/api/admin/stats")
async def get_stats():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as total FROM registrations")
    total = cursor.fetchone()["total"]
    cursor.execute("""
        SELECT c.name, COUNT(r.id) as count 
        FROM committees c 
        LEFT JOIN registrations r ON c.id = r.committee_id 
        GROUP BY c.id 
        ORDER BY c.sort_order
    """)
    by_committee = [dict(row) for row in cursor.fetchall()]
    cursor.execute("SELECT COUNT(*) as cnt FROM registrations WHERE status = 'pending'")
    pending = cursor.fetchone()["cnt"]
    conn.close()
    return {"total": total, "pending": pending, "by_committee": by_committee}


@app.post("/api/admin/registration/{reg_id}/status")
async def update_registration_status(reg_id: int, status: str = Form(...)):
    if status not in ("pending", "approved", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid status")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE registrations SET status = ? WHERE id = ?", (status, reg_id))
    conn.commit()
    conn.close()
    return {"success": True}


@app.post("/api/admin/committee/{committee_id}/toggle")
async def toggle_committee_registration(committee_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT registration_open FROM committees WHERE id = ?", (committee_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Committee not found")
    new_status = 0 if row["registration_open"] else 1
    cursor.execute("UPDATE committees SET registration_open = ? WHERE id = ?", (new_status, committee_id))
    conn.commit()
    conn.close()
    return {"success": True, "registration_open": bool(new_status)}


@app.get("/api/admin/export/csv")
async def export_csv():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.id, r.full_name, r.email, r.phone, r.university, r.faculty, 
               r.year_of_study, c.name as committee, r.preferred_country, 
               r.experience, r.motivation, r.created_at, r.status
        FROM registrations r
        JOIN committees c ON r.committee_id = c.id
        ORDER BY r.created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    import csv
    import io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "ФИО", "Email", "Телефон", "ВУЗ", "Факультет",
                      "Курс", "Комитет", "Желаемая страна", "Опыт", "Мотивация",
                      "Дата регистрации", "Статус"])
    for row in rows:
        writer.writerow(list(row))

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=registrations.csv"}
    )
