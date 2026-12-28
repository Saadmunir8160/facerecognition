from pathlib import Path
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.core.database import get_connection
from app.services.face_service import FaceService

router = APIRouter(prefix="/api", tags=["face-system"])
face_service = FaceService()


@router.get("/stats")
def get_stats():
    with get_connection() as conn:
        total_persons = conn.execute("SELECT COUNT(*) FROM persons").fetchone()[0]
        total_logs = conn.execute("SELECT COUNT(*) FROM detection_logs").fetchone()[0]
        unknown_count = conn.execute(
            "SELECT COUNT(*) FROM detection_logs WHERE person_name = 'Unknown'"
        ).fetchone()[0]
    return {
        "total_persons": total_persons,
        "total_detections": total_logs,
        "unknown_alerts": unknown_count,
        "known_matches": total_logs - unknown_count,
    }


@router.get("/persons")
def list_persons():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, role, image_path, created_at FROM persons ORDER BY id DESC"
        ).fetchall()
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "role": r["role"],
            "image_url": f"/known_faces/{Path(r['image_path']).name}",
            "created_at": r["created_at"],
        }
        for r in rows
    ]


@router.post("/persons")
async def register_person(
    name: str = Form(...),
    role: str = Form("Member"),
    file: UploadFile = File(...),
):
    raw = await file.read()
    try:
        return face_service.register_person(name=name, role=role, raw_bytes=raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/persons/{person_id}")
def delete_person(person_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT image_path FROM persons WHERE id = ?", (person_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Person not found.")
        conn.execute("DELETE FROM persons WHERE id = ?", (person_id,))
        conn.commit()
    path = Path(row["image_path"])
    if path.exists():
        path.unlink(missing_ok=True)
    return {"deleted": True, "id": person_id}


@router.post("/analyze")
async def analyze_frame(
    file: UploadFile = File(...),
    source: str = Form("upload"),
):
    raw = await file.read()
    try:
        return face_service.analyze_image(raw_bytes=raw, source=source, save_capture=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/logs")
def get_logs(limit: int = 30):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, person_name, confidence, source, capture_path, detected_at
            FROM detection_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
