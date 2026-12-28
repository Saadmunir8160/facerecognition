# FaceGuard Studio — Project Presentation

---

## Slide 1: Title Slide
**Project Title:** FaceGuard Studio — AI Face Detection & Recognition Web System  
**Tech Stack:** Python, FastAPI, OpenCV, SQLite, HTML/CSS/JavaScript  

**Speaker Notes:**
"Assalam-o-Alaikum. Aaj hum apna project **FaceGuard Studio** present kar rahe hain, jo ek full-stack web-based Face Detection aur Recognition system hai."

---

## Slide 2: Problem Statement & Objectives
**Problem:**
- Manual attendance aur visitor verification slow aur error-prone hoti hai.
- Traditional desktop scripts web par accessible nahi hotay aur logs store nahi karte.

**Objectives:**
- Ek fast, secure aur responsive **Web Application** banana.
- Live webcam aur uploaded images dono par real-time face detection aur matching karna.
- Har detection ka record (timestamp, name, confidence) database mein save karna.

---

## Slide 3: System Architecture
```
[ Browser UI (HTML/CSS/JS + WebRTC) ]
                 │
                 ▼
[ FastAPI Backend (REST API + Auth) ]
                 │
                 ▼
[ FaceService (OpenCV Haar Cascade + Histogram Matching) ]
                 │
                 ▼
[ SQLite Database + File Storage (known_faces / captures_web) ]
```

**Speaker Notes:**
"Hamara system Clean Architecture par based hai. Frontend browser se webcam ya image backend FastAPI ko bhejta hai, jahan OpenCV face detect aur match karke SQLite database mein log save karta hai."

---

## Slide 4: Model, Dataset & Working
- **Face Detection Model:** OpenCV **Haar Cascade (`haarcascade_frontalface_default.xml`)** — pre-trained Viola-Jones object detection model.
- **Face Matching Method:** **64-bin Normalized Grayscale Histogram Correlation (`cv2.calcHist` + `cv2.compareHist`)**.
- **Confidence Threshold:** `62.0%` (62% se kam score par `"Unknown"` mark hota hai).
- **Dataset:** Custom registered faces (`data/known_faces/`) + captured detections (`detected_faces/`).

---

## Slide 5: Key Features
1. **Secure Biometric-Themed Login:** Split-screen dark-blue UI with session cookie authentication (`admin` / `admin123`).
2. **Live Dashboard Stats:** Registered faces, total detections, known matches, aur unknown alerts.
3. **Image & Live Webcam Analysis:** Bounding boxes, person name, aur confidence % ke sath instant preview.
4. **Person Directory (CRUD):** Naye faces register karna aur directory manage karna.
5. **Activity Logs:** Har detection ka timestamped record.

---

## Slide 6: Future Scope
- **Deep Learning Upgrade:** `FaceNet` / `MobileNetV2` (CNN with `ReLU` & `Softmax`) for higher accuracy in low light.
- **Liveness Detection:** Blink/head-movement check (anti-spoofing).
- **Multi-Role Access & Export:** Staff/Viewer roles aur CSV/PDF log export.

**Speaker Notes:**
"Future mein hum ismein Deep Learning CNN embeddings aur Liveness Detection add karke isay enterprise-level par le ja sakte hain. Thank you!"
