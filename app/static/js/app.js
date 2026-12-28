const imageInput = document.getElementById("imageInput");
const cameraToggleBtn = document.getElementById("cameraToggleBtn");
const captureBtn = document.getElementById("captureBtn");
const webcamVideo = document.getElementById("webcamVideo");
const resultPreview = document.getElementById("resultPreview");
const previewPlaceholder = document.getElementById("previewPlaceholder");
const statusBar = document.getElementById("statusBar");
const refreshLogsBtn = document.getElementById("refreshLogsBtn");

let mediaStream = null;

async function loadStats() {
  const res = await fetch("/api/stats");
  const data = await res.json();
  document.getElementById("statPersons").textContent = data.total_persons;
  document.getElementById("statDetections").textContent = data.total_detections;
  document.getElementById("statKnown").textContent = data.known_matches;
  document.getElementById("statUnknown").textContent = data.unknown_alerts;
}

async function loadPersons() {
  const res = await fetch("/api/persons");
  const items = await res.json();
  personsList.innerHTML = "";
  if (items.length === 0) {
    personsList.innerHTML = `<p style="color: var(--muted); font-size: 0.85rem;">No faces registered yet.</p>`;
    return;
  }
  items.forEach((p) => {
    const el = document.createElement("div");
    el.className = "person-item";
    el.innerHTML = `
      <div class="person-info">
        <img src="${p.image_url}" alt="${p.name}" />
        <div>
          <strong>${p.name}</strong>
          <small>${p.role}</small>
        </div>
      </div>
      <button class="btn-delete" onclick="deletePerson(${p.id})">Remove</button>
    `;
    personsList.appendChild(el);
  });
}

async function deletePerson(id) {
  await fetch(`/api/persons/${id}`, { method: "DELETE" });
  await Promise.all([loadPersons(), loadStats()]);
}

async function loadLogs() {
  const res = await fetch("/api/logs?limit=20");
  const logs = await res.json();
  logsBody.innerHTML = "";
  logs.forEach((log) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${log.detected_at}</td>
      <td>${log.person_name}</td>
      <td>${log.confidence}%</td>
      <td>${log.source}</td>
    `;
    logsBody.appendChild(tr);
  });
}

async function analyzeBlob(blob, source) {
  statusBar.textContent = "Analyzing...";
  const formData = new FormData();
  formData.append("file", blob, "frame.jpg");
  formData.append("source", source);

  const res = await fetch("/api/analyze", { method: "POST", body: formData });
  const data = await res.json();
  if (!res.ok) {
    statusBar.textContent = data.detail || "Analysis failed.";
    return;
  }

  resultPreview.src = data.annotated_image;
  resultPreview.hidden = false;
  webcamVideo.hidden = true;
  previewPlaceholder.hidden = true;
  statusBar.textContent = `Detected ${data.count} face(s).`;

  await Promise.all([loadStats(), loadLogs()]);
}

imageInput.addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  if (mediaStream) stopCamera();
  await analyzeBlob(file, "upload");
});

cameraToggleBtn.addEventListener("click", async () => {
  if (mediaStream) {
    stopCamera();
    return;
  }
  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({ video: true });
    webcamVideo.srcObject = mediaStream;
    webcamVideo.hidden = false;
    resultPreview.hidden = true;
    previewPlaceholder.hidden = true;
    captureBtn.disabled = false;
    cameraToggleBtn.textContent = "Stop Camera";
    statusBar.textContent = "Camera active.";
  } catch (err) {
    statusBar.textContent = "Camera access denied or unavailable.";
  }
});

function stopCamera() {
  if (mediaStream) {
    mediaStream.getTracks().forEach((t) => t.stop());
    mediaStream = null;
  }
  webcamVideo.hidden = true;
  captureBtn.disabled = true;
  cameraToggleBtn.textContent = "Open Camera";
  statusBar.textContent = "Camera stopped.";
}

captureBtn.addEventListener("click", () => {
  if (!mediaStream) return;
  const canvas = document.createElement("canvas");
  canvas.width = webcamVideo.videoWidth;
  canvas.height = webcamVideo.videoHeight;
  canvas.getContext("2d").drawImage(webcamVideo, 0, 0);
  canvas.toBlob((blob) => analyzeBlob(blob, "webcam"), "image/jpeg");
});

registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const formData = new FormData();
  formData.append("name", document.getElementById("personName").value);
  formData.append("role", document.getElementById("personRole").value);
  formData.append("file", document.getElementById("personPhoto").files[0]);

  const res = await fetch("/api/persons", { method: "POST", body: formData });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "Registration failed.");
    return;
  }
  registerForm.reset();
  await Promise.all([loadPersons(), loadStats()]);
});

refreshLogsBtn.addEventListener("click", loadLogs);

window.deletePerson = deletePerson;
loadStats();
loadPersons();
loadLogs();
