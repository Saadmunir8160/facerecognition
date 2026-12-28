import os
import cv2
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageOps, ImageDraw
from datetime import datetime

# ========= Configuration =========
CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
SAVE_DIR = "captures"
os.makedirs(SAVE_DIR, exist_ok=True)
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

cap = None
camera_running = False
current_frame = None
theme = "Dark Red"

CANVAS_WIDTH = 540
CANVAS_HEIGHT = 580

themes = {
    "Dark Red": {"bg":"#150808","panel":"#2a0a0a","canvas":"#2a0a0a","preview":"#2a0a0a","fg":"#ff3333","btn_bg":"#550000","btn_hover":"#ff3333"},
    "Red Black": {"bg":"#1a0b0b","panel":"#2b0d0d","canvas":"#2b0d0d","preview":"#2b0d0d","fg":"#ff4d4d","btn_bg":"#660000","btn_hover":"#ff4d4d"},
    "Dark Blue": {"bg":"#0b0b15","panel":"#1a1a2b","canvas":"#1a1a2b","preview":"#1a1a2b","fg":"#4d66ff","btn_bg":"#000055","btn_hover":"#4d66ff"},
    "Purple": {"bg":"#150815","panel":"#2a0a2a","canvas":"#2a0a2a","preview":"#2a0a2a","fg":"#cc33ff","btn_bg":"#550055","btn_hover":"#cc33ff"},
}

def timestamp_filename(prefix="capture"):
    return f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"

def apply_theme(selected=None):
    global theme
    if selected: theme = selected
    t = themes[theme]
    root.config(bg=t["bg"])
    main_frame.config(bg=t["bg"])
    left_panel.config(bg=t["panel"])
    right_panel.config(bg=t["panel"])
    display_canvas.config(bg=t["canvas"])
    preview_canvas.config(bg=t["preview"])
    status_label.config(bg=t["panel"], fg=t["fg"])
    instr.config(bg=t["panel"], fg=t["fg"])
    title_label.config(bg=t["bg"], fg=t["fg"])
    controls.config(bg=t["panel"])
    for btn in [upload_btn, camera_btn, capture_btn, theme_btn]:
        btn.config(bg=t["btn_bg"], fg="white", font=button_font)
        btn.bind("<Enter>", lambda e,b=btn: b.config(bg=t["btn_hover"]))
        btn.bind("<Leave>", lambda e,b=btn: b.config(bg=t["btn_bg"]))

class ZoomPanCanvas(tk.Canvas):
    def __init__(self, master, width, height, **kw):
        super().__init__(master, width=width, height=height, **kw)
        self.img = None
        self.tk_img = None
        self.scale = 1.0
        self.orig_w = 1
        self.orig_h = 1
        self.bind("<MouseWheel>", self._on_mousewheel)
        self.bind("<ButtonPress-1>", self._on_button_press)
        self.bind("<B1-Motion>", self._on_move_press)
        self.start_x = 0
        self.start_y = 0

    def show_pil(self, pil_image):
        self.img = pil_image
        self.orig_w, self.orig_h = pil_image.size
        self.scale = 1.0
        self.update_image()

    def update_image(self):
        if not self.img: return
        w = int(self.orig_w * self.scale)
        h = int(self.orig_h * self.scale)
        resized = self.img.resize((w,h), Image.LANCZOS) 
        self.tk_img = ImageTk.PhotoImage(resized)
        self.delete("all")
        self.create_image(self.winfo_width()//2,self.winfo_height()//2,image=self.tk_img,anchor="center")
        self.config(scrollregion=self.bbox("all"))

    def _on_mousewheel(self,event):
        factor = 1.1 if event.delta>0 else 0.9
        self.scale = max(0.2, min(self.scale*factor,5))
        self.update_image()

    def _on_button_press(self,event):
        self.start_x = event.x
        self.start_y = event.y

    def _on_move_press(self,event):
        dx = event.x - self.start_x
        dy = event.y - self.start_y
        self.start_x = event.x
        self.start_y = event.y
        pass 

def detect_faces(gray):
    return face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

def on_upload_image():
    global current_frame
    path = filedialog.askopenfilename(filetypes=[("Image Files","*.jpg *.png")])
    if not path: return
    img = cv2.imread(path)
    if img is None: return
    current_frame = img.copy()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = detect_faces(gray)
    
    # Draw rectangles on a copy for display
    display_img = img.copy()
    for (x,y,w,h) in faces:
        cv2.rectangle(display_img,(x,y),(x+w,y+h),(255,77,77),3) # Red color
        
    pil = Image.fromarray(cv2.cvtColor(display_img,cv2.COLOR_BGR2RGB))
    pil = ImageOps.contain(pil,(CANVAS_WIDTH,CANVAS_HEIGHT))
    display_canvas.show_pil(pil)
    
    # Status label update
    status_label.config(
        text=f"{len(faces)} Face(s) Detected (Image)" if len(faces)>0 else "No Face Detected (Image)",
        fg="#00ff00" if len(faces)>0 else "#ff3333"
    )

def start_camera():
    global cap, camera_running
    if camera_running: return
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Error", "Could not open camera.")
        return
    camera_running = True
    camera_btn.config(text="⏹ Stop Camera", command=stop_camera) 
    camera_loop()

def stop_camera():
    global cap, camera_running
    camera_running = False
    if cap: cap.release()
    preview_canvas.delete("all")
    preview_canvas.create_rectangle(0,0,CANVAS_WIDTH,CANVAS_HEIGHT,fill=themes[theme]["preview"],outline="")
    status_label.config(text="Camera stopped", fg="#ff3333")
    camera_btn.config(text="📸 Open Camera", command=start_camera) 

def camera_loop():
    if not camera_running: return
    global current_frame
    ret, frame = cap.read()
    if not ret: 
        root.after(10,camera_loop)
        return
        
    current_frame = frame.copy()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = detect_faces(gray)

    pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    pil = ImageOps.contain(pil,(CANVAS_WIDTH,CANVAS_HEIGHT))
    draw = ImageDraw.Draw(pil)

    # Calculate center position for text alignment (used for NO FACE DETECTED)
    center_x = CANVAS_WIDTH // 2
    center_y = CANVAS_HEIGHT // 2
    
    # === LOGIC FOR TEXT POSITIONING ===
    # Using a simple estimate for text width for centering
    text_w_no_face = 160 # Approx width of "NO FACE DETECTED"
    text_w_face_detected = 150 # Approx width of "Face Detected - X"

    if len(faces) == 0:
        status_text = "NO FACE DETECTED"
        status_label.config(text=status_text + " (Live)", fg="#ff3333")
        
        # Text is centered horizontally and vertically (Red color)
        draw.text((center_x - (text_w_no_face // 2), center_y), status_text, fill="#ff0000") 
        
    else:
        status_text = f"Face Detected — {len(faces)}"
        status_label.config(text=status_text + " (Live)", fg="#00ff00")
        
        # Text is centered horizontally at the TOP (Green color)
        draw.text((center_x - (text_w_face_detected // 2), 10), status_text, fill="#00ff00")
        
        # Drawing the GREEN BOX (The box must be drawn at the detected face location)
        frame_w, frame_h = frame.shape[1], frame.shape[0]
        scale_factor = min(CANVAS_WIDTH/frame_w, CANVAS_HEIGHT/frame_h)
        
        # Calculate offset for centering the video feed on the canvas
        offset_x = (CANVAS_WIDTH - frame_w * scale_factor) / 2
        offset_y = (CANVAS_HEIGHT - frame_h * scale_factor) / 2
        
        for (x, y, w, h) in faces:
            # Scale and offset coordinates to draw the box correctly over the face
            x1 = int(x * scale_factor + offset_x)
            y1 = int(y * scale_factor + offset_y)
            x2 = int((x+w) * scale_factor + offset_x)
            y2 = int((y+h) * scale_factor + offset_y)
            
            draw.rectangle([x1, y1, x2, y2], outline="#00ff00", width=3) # Green box at correct position

    tkimg = ImageTk.PhotoImage(pil)
    preview_canvas.image = tkimg
    preview_canvas.delete("all")
    preview_canvas.create_image(0,0,anchor="nw",image=tkimg)
    root.after(10,camera_loop)

def on_capture():
    if current_frame is None: 
        messagebox.showwarning("Warning", "No image or live camera frame available to capture.")
        return
        
    # Draw the faces on the captured frame before saving
    frame_to_save = current_frame.copy()
    gray = cv2.cvtColor(frame_to_save, cv2.COLOR_BGR2GRAY)
    faces = detect_faces(gray)
    
    for (x,y,w,h) in faces:
        cv2.rectangle(frame_to_save,(x,y),(x+w,y+h),(77,77,255),3) # Blue color for capture marks
        
    name = timestamp_filename("capture_with_detection")
    full_path = os.path.join(SAVE_DIR,name)
    cv2.imwrite(full_path, frame_to_save)
    messagebox.showinfo("Saved", f"Image saved as: {name}\nLocation: {os.path.abspath(SAVE_DIR)}")

def open_theme_menu():
    menu = tk.Toplevel(root)
    menu.title("Select Theme")
    menu.geometry("220x220+400+200")
    menu.transient(root)
    menu.grab_set() 
    
    for t_name in themes.keys():
        b = tk.Button(menu,text=t_name,width=18,height=2,command=lambda n=t_name: select_theme(n,menu))
        b.pack(pady=5)
    root.wait_window(menu)

def select_theme(name, menu):
    apply_theme(name)
    menu.destroy()

def on_key_press(event):
    # Press 'q' or 'Q' to quit
    if event.char in ('q', 'Q'):
        on_close()

def on_close():
    stop_camera()
    root.destroy()

# ========= GUI SETUP =========
root = tk.Tk()
root.title("Face Recognition")
root.attributes('-fullscreen', True) # FULLSCREEN
root.bind('<KeyPress>', on_key_press) # BIND 'q'
root.bind('<Escape>', lambda e: on_close()) # BIND 'Esc'

main_frame = tk.Frame(root, bg="#150808")
main_frame.pack(expand=True, fill="both")

title_label = tk.Label(main_frame,text="🔴 FACE RECOGNITION", font=("Segoe UI",32,"bold"), bg="#150808", fg="#ff3333")
title_label.pack(pady=10)

container = tk.Frame(main_frame, bg="#150808")
container.pack(pady=20, expand=True)

left_panel = tk.Frame(container, width=CANVAS_WIDTH+20, height=CANVAS_HEIGHT+100)
left_panel.pack(side="left", padx=20, pady=10)
right_panel = tk.Frame(container, width=CANVAS_WIDTH+20, height=CANVAS_HEIGHT+100)
right_panel.pack(side="left", padx=20, pady=10)

left_panel.pack_propagate(False)
right_panel.pack_propagate(False)

# Controls frame must be created before apply_theme is called to set its color
controls = tk.Frame(left_panel) 
controls.pack(pady=5)

button_font = ("Segoe UI",10,"bold")
upload_btn = tk.Button(controls,text="📂 Upload Image",width=16,height=1,font=button_font,command=on_upload_image)
camera_btn = tk.Button(controls,text="📸 Open Camera",width=16,height=1,font=button_font,command=start_camera)
capture_btn = tk.Button(controls,text="🖼 Capture",width=12,height=1,font=button_font,command=on_capture)
theme_btn = tk.Button(controls,text="🎨 Theme",width=12,height=1,font=button_font,command=open_theme_menu)

upload_btn.grid(row=0,column=0,padx=2,pady=2)
camera_btn.grid(row=0,column=1,padx=2,pady=2)
capture_btn.grid(row=0,column=2,padx=2,pady=2)
theme_btn.grid(row=0,column=3,padx=2,pady=2)
for i in range(4):
    controls.grid_columnconfigure(i,weight=1)

display_canvas = ZoomPanCanvas(left_panel, width=CANVAS_WIDTH, height=CANVAS_HEIGHT)
display_canvas.pack(pady=5, padx=5)

preview_label = tk.Label(right_panel,text="Live Preview", font=("Segoe UI",15,"bold"))
preview_label.pack(pady=5)
preview_canvas = tk.Canvas(right_panel,width=CANVAS_WIDTH,height=CANVAS_HEIGHT)
preview_canvas.pack(pady=5)

# Initial status label is set here
status_label = tk.Label(right_panel,text="Camera stopped", font=("Segoe UI",11))
status_label.pack(pady=5)
instr = tk.Label(right_panel,text="• Press 'q' or 'Esc' to Quit\n• Upload an image\n• Open/Stop camera\n• Capture to save picture\n• Box will show where face is detected.", justify="left")
instr.pack(pady=10, padx=20, anchor="w")

apply_theme()
root.protocol("WM_DELETE_WINDOW",on_close)
root.mainloop()