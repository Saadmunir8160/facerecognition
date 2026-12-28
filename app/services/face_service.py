from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import base64
import cv2
import numpy as np

from app.core.config import CAPTURES_DIR, FACES_DIR, KNOWN_FACES_DIR
from app.core.database import get_connection


class FaceService:
    def __init__(self) -> None:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.detector = cv2.CascadeClassifier(cascade_path)

    def _decode_image(self, raw_bytes: bytes) -> Optional[np.ndarray]:
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)

    def _encode_base64(self, image: np.ndarray) -> str:
        _, buf = cv2.imencode(".jpg", image)
        return base64.b64encode(buf.tobytes()).decode("utf-8")

    def _extract_face_signature(self, gray_face: np.ndarray) -> np.ndarray:
        resized = cv2.resize(gray_face, (100, 100))
        equalized = cv2.equalizeHist(resized)
        hist = cv2.calcHist([equalized], [0], None, [64], [0, 256])
        cv2.normalize(hist, hist)
        return hist.flatten()

    def _load_known_signatures(self) -> List[Tuple[str, np.ndarray]]:
        signatures: List[Tuple[str, np.ndarray]] = []
        with get_connection() as conn:
            rows = conn.execute("SELECT name, image_path FROM persons").fetchall()

        for row in rows:
            img = cv2.imread(row["image_path"], cv2.IMREAD_GRAYSCALE)
            if img is None:
                continue
            signatures.append((row["name"], self._extract_face_signature(img)))
        return signatures

    def _match_face(
        self, gray_face: np.ndarray, known: List[Tuple[str, np.ndarray]]
    ) -> Tuple[str, float]:
        if not known:
            return "Unknown", 0.0

        target_sig = self._extract_face_signature(gray_face)
        best_name = "Unknown"
        best_score = 0.0

        for name, sig in known:
            score = float(cv2.compareHist(target_sig, sig, cv2.HISTCMP_CORREL))
            if score > best_score:
                best_score = score
                best_name = name

        confidence = round(max(0.0, best_score) * 100, 1)
        if confidence < 62.0:
            return "Unknown", confidence
        return best_name, confidence

    def register_person(self, name: str, role: str, raw_bytes: bytes) -> Dict:
        img = self._decode_image(raw_bytes)
        if img is None:
            raise ValueError("Invalid image file.")

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = self.detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
        if len(faces) == 0:
            raise ValueError("No face detected in the uploaded image.")

        x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
        face_crop = img[y : y + h, x : x + w]

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(c for c in name if c.isalnum() or c in ("_", "-")).strip() or "person"
        file_path = KNOWN_FACES_DIR / f"{safe_name}_{stamp}.jpg"
        cv2.imwrite(str(file_path), face_crop)

        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO persons (name, role, image_path, created_at) VALUES (?, ?, ?, ?)",
                (name.strip(), role.strip() or "Member", str(file_path), now_iso),
            )
            conn.commit()
            person_id = cur.lastrowid

        return {"id": person_id, "name": name.strip(), "role": role.strip() or "Member", "created_at": now_iso}

    def analyze_image(self, raw_bytes: bytes, source: str = "upload", save_capture: bool = True) -> Dict:
        img = self._decode_image(raw_bytes)
        if img is None:
            raise ValueError("Could not decode image.")

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = self.detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
        known = self._load_known_signatures()

        annotated = img.copy()
        results: List[Dict] = []
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        capture_rel: Optional[str] = None
        if save_capture and len(faces) > 0:
            cap_name = f"{source}_{stamp}.jpg"
            cap_path = CAPTURES_DIR / cap_name
            capture_rel = f"/captures_web/{cap_name}"

        for idx, (x, y, w, h) in enumerate(faces, start=1):
            face_gray = gray[y : y + h, x : x + w]
            name, confidence = self._match_face(face_gray, known)
            color = (46, 204, 113) if name != "Unknown" else (60, 76, 231)

            cv2.rectangle(annotated, (x, y), (x + w, y + h), color, 2)
            label = f"{name} ({confidence}%)" if name != "Unknown" else "Unknown"
            cv2.putText(
                annotated,
                label,
                (x, max(20, y - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
            )

            face_crop = img[y : y + h, x : x + w]
            crop_name = f"face_{idx}_{stamp}.jpg"
            cv2.imwrite(str(FACES_DIR / crop_name), face_crop)

            with get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO detection_logs (person_name, confidence, source, capture_path, detected_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (name, confidence, source, capture_rel, now_str),
                )
                conn.commit()

            results.append(
                {
                    "name": name,
                    "confidence": confidence,
                    "box": {"x": int(x), "y": int(y), "w": int(w), "h": int(h)},
                    "crop_url": f"/detected_faces/{crop_name}",
                }
            )

        if save_capture and len(faces) > 0:
            cv2.imwrite(str(CAPTURES_DIR / Path(capture_rel).name), annotated)

        return {
            "count": len(results),
            "faces": results,
            "annotated_image": f"data:image/jpeg;base64,{self._encode_base64(annotated)}",
        }
