import secrets
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router as api_router
from app.core.config import (
    APP_TITLE,
    APP_VERSION,
    BASE_DIR,
    CAPTURES_DIR,
    FACES_DIR,
    KNOWN_FACES_DIR,
)
from app.core.database import get_connection, hash_password, init_db

app = FastAPI(title=APP_TITLE, version=APP_VERSION)

init_db()

ACTIVE_SESSIONS: set[str] = set()
SESSION_COOKIE = "fg_session"

app.include_router(api_router)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")
app.mount("/captures_web", StaticFiles(directory=str(CAPTURES_DIR)), name="captures_web")
app.mount("/detected_faces", StaticFiles(directory=str(FACES_DIR)), name="detected_faces")
app.mount("/known_faces", StaticFiles(directory=str(KNOWN_FACES_DIR)), name="known_faces")

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if not token or token not in ACTIVE_SESSIONS:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token and token in ACTIVE_SESSIONS:
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse(request=request, name="login.html", context={"error": None})


@app.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    with get_connection() as conn:
        user = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    if not user or user["password_hash"] != hash_password(password):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Invalid username or password."},
            status_code=401,
        )

    token = secrets.token_urlsafe(24)
    ACTIVE_SESSIONS.add(token)
    response = RedirectResponse(url="/", status_code=302)
    response.set_cookie(key=SESSION_COOKIE, value=token, httponly=True, samesite="lax")
    return response


@app.get("/logout")
def logout(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        ACTIVE_SESSIONS.discard(token)
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie(SESSION_COOKIE)
    return response


@app.post("/login-face")
async def login_with_face(file: UploadFile = File(...)):
    from app.api.routes import face_service

    raw = await file.read()
    try:
        result = face_service.analyze_image(raw_bytes=raw, source="face_login", save_capture=False)
    except ValueError as exc:
        return JSONResponse({"authenticated": False, "detail": str(exc)}, status_code=400)

    matched = [f for f in result["faces"] if f["name"] != "Unknown"]
    if not matched:
        return JSONResponse(
            {"authenticated": False, "detail": "No registered face matched. Please use password."},
            status_code=401,
        )

    token = secrets.token_urlsafe(24)
    ACTIVE_SESSIONS.add(token)
    response = JSONResponse({"authenticated": True, "user": matched[0]["name"]})
    response.set_cookie(key=SESSION_COOKIE, value=token, httponly=True, samesite="lax")
    return response
