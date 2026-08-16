import tkinter as tk
from PIL import Image, ImageTk
import os, json, math, sys

# ---------------- CONFIG ----------------
IMAGE_DIR = "images"
DATA_FILE = "users.json"
TOLERANCE = 20
DISPLAY_SIZE = 600

# ---------------- DATA ----------------
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as f:
        users = json.load(f)
else:
    users = {}

username = ""
mode = None                 # "register" or "login"
selected_image = None
current_points = []
img_tk = None
canvas = None

# ---------------- SECURITY ----------------
def shoulder_surf_detect(event=None):
    status.set("⚠ Session Locked (Focus Lost)")
    root.destroy()
    sys.exit()

# ---------------- UTILS ----------------
def distance(p1, p2):
    return math.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)

def image_click(event):
    if len(current_points) < 3:
        current_points.append((event.x, event.y))
        canvas.create_oval(
            event.x-5, event.y-5,
            event.x+5, event.y+5,
            fill="red"
        )

# ---------------- RESET HOME ----------------
def reset_home(message=""):
    for w in root.winfo_children():
        w.destroy()

    entry = tk.Entry(root)
    entry.pack(pady=5)
    entry.insert(0, "username")

    def start_wrapper():
        start(entry)

    tk.Button(root, text="Start", command=start_wrapper).pack(pady=5)

    status.set(message)
    tk.Label(root, textvariable=status).pack()

# ---------------- IMAGE POOL ----------------
def show_image_pool():
    for w in root.winfo_children():
        w.destroy()

    frame = tk.Frame(root)
    frame.pack()
    frame.images = []

    image_files = [
        f for f in os.listdir(IMAGE_DIR)
        if f.lower().endswith((".jpg", ".png"))
    ]

    if not image_files:
        status.set("No images found")
        return

    for i, img_name in enumerate(image_files):
        img = Image.open(os.path.join(IMAGE_DIR, img_name)).resize((120, 120))
        tk_img = ImageTk.PhotoImage(img)

        btn = tk.Button(
            frame,
            image=tk_img,
            command=lambda n=img_name: select_image(n)
        )
        btn.image = tk_img
        btn.grid(row=i // 5, column=i % 5, padx=5, pady=5)

        frame.images.append(tk_img)

    tk.Label(root, textvariable=status).pack()

# ---------------- IMAGE SELECT ----------------
def select_image(img_name):
    global selected_image
    selected_image = img_name

    # Login: image must match first
    if mode == "login":
        if users[username]["image"] != selected_image:
            status.set("❌ Wrong image selected")
            return

    load_image()

# ---------------- LOAD IMAGE (YOUR LOGIC, FIXED) ----------------
def load_image():
    global img_tk, current_points, canvas

    current_points = []

    for widget in root.winfo_children():
        widget.destroy()

    original = Image.open(os.path.join(IMAGE_DIR, selected_image))
    display_width = DISPLAY_SIZE
    display_height = DISPLAY_SIZE
    resized = original.resize((display_width, display_height))
    img_tk = ImageTk.PhotoImage(resized)

    canvas = tk.Canvas(root, width=display_width, height=display_height)
    canvas.pack()
    canvas.create_image(0, 0, anchor="nw", image=img_tk)
    canvas.bind("<Button-1>", image_click)

    # ✅ Correct button based on mode
    if mode == "register":
        tk.Button(root, text="Save Password", command=register).pack(pady=5)
    elif mode == "login":
        tk.Button(root, text="Verify Login", command=login).pack(pady=5)

    tk.Label(root, textvariable=status).pack()

# ---------------- REGISTER ----------------
def register():
    if len(current_points) != 3:
        status.set("Select exactly 3 points")
        return

    users[username] = {
        "image": selected_image,
        "points": current_points
    }

    with open(DATA_FILE, "w") as f:
        json.dump(users, f, indent=2)

    reset_home("✅ Registration Successful")

# ---------------- LOGIN ----------------
def login():
    saved_points = users[username]["points"]

    for i in range(3):
        if distance(saved_points[i], current_points[i]) > TOLERANCE:
            status.set("❌ Authentication Failed")
            return

    status.set("🔐 Login Successful")

# ---------------- START ----------------
def start(entry_widget):
    global username, mode
    username = entry_widget.get().strip()

    if not username:
        status.set("Enter username")
        return

    mode = "register" if username not in users else "login"
    status.set("Select an image")
    show_image_pool()

# ---------------- GUI ----------------
root = tk.Tk()
root.title("Graphical Password Authentication")

# Shoulder-surfing protection
root.bind("<FocusOut>", shoulder_surf_detect)
root.bind("<Unmap>", shoulder_surf_detect)

status = tk.StringVar()
reset_home()

root.mainloop()