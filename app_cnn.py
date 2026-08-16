import tkinter as tk
from PIL import Image, ImageTk
import os, json, math, sys
import random
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import cv2

# ---------------- CONFIG ----------------
IMAGE_DIR = "images"
MODEL_DIR = "models"
DATA_FILE = "users.json"
DISPLAY_SIZE = 600

PATCH_SIZE = 80
EPOCHS = 15 
NEGATIVE_SAMPLES = 30
THRESHOLD = 0.6 
CENTROID_RADIUS = 70 

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(IMAGE_DIR, exist_ok=True)

# ---------------- CNN MODEL ----------------
class PatchCNN(nn.Module):
    def __init__(self):
        super(PatchCNN, self).__init__()
        self.conv1 = nn.Conv2d(3, 16, 3, padding=1)
        self.conv2 = nn.Conv2d(16, 32, 3, padding=1)
        self.pool = nn.MaxPool2d(2, 2)
        # Input 80x80 -> Conv/Pool1 40x40 -> Conv/Pool2 20x20
        # Flattened size: 32 channels * 20 * 20 = 12800
        self.fc1 = nn.Linear(32 * 20 * 20, 128)
        self.fc2 = nn.Linear(128, 2)

    def forward(self, x):
        x = self.pool(torch.relu(self.conv1(x)))
        x = self.pool(torch.relu(self.conv2(x)))
        
        # FIX: Using reshape() instead of view() to avoid Contiguity errors
        x = x.reshape(x.size(0), -1) 
        
        x = torch.relu(self.fc1(x))
        x = self.fc2(x)
        return x

# ---------------- UTILS ----------------
def get_scaling_factors(image_path):
    img = cv2.imread(image_path)
    if img is None: return 1, 1
    h, w, _ = img.shape
    return w / DISPLAY_SIZE, h / DISPLAY_SIZE

def extract_patch(image_path, ui_x, ui_y):
    img = cv2.imread(image_path)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    h, w, _ = img.shape
    
    sx, sy = get_scaling_factors(image_path)
    real_x, real_y = int(ui_x * sx), int(ui_y * sy)

    x1 = max(0, real_x - PATCH_SIZE//2)
    y1 = max(0, real_y - PATCH_SIZE//2)
    x2 = min(w, real_x + PATCH_SIZE//2)
    y2 = min(h, real_y + PATCH_SIZE//2)

    patch = img[y1:y2, x1:x2]
    patch = cv2.resize(patch, (80, 80))
    return patch

# ---------------- NOISE INJECTION ----------------
def apply_noise(image_path):
    img = cv2.imread(image_path)
    # Heavy blur for the "Dynamic Noise Injection" concept
    blurred = cv2.GaussianBlur(img, (55, 55), 0) 
    return blurred

# ---------------- IMAGE CLICK ----------------
def image_click(event):
    if len(current_points) < 3:
        current_points.append((event.x, event.y))
        canvas.create_oval(event.x-5, event.y-5, event.x+5, event.y+5, fill="red", outline="white")

# ---------------- TRAIN ----------------
def train_model(image_path):
    model = PatchCNN()
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)

    data, labels = [], []
    
    # Positive samples
    for (x, y) in current_points:
        patch = extract_patch(image_path, x, y)
        data.append(patch)
        labels.append(1)

    # Negative samples
    for _ in range(NEGATIVE_SAMPLES):
        rx, ry = random.randint(0, DISPLAY_SIZE), random.randint(0, DISPLAY_SIZE)
        patch = extract_patch(image_path, rx, ry)
        data.append(patch)
        labels.append(0)

    # Pre-processing tensors
    data = np.array(data) / 255.0
    data = torch.tensor(data).permute(0, 3, 1, 2).float()
    # Labels must be LongTensor for CrossEntropyLoss
    labels = torch.tensor(labels).long()

    model.train()
    for epoch in range(EPOCHS):
        optimizer.zero_grad()
        outputs = model(data)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

    torch.save(model.state_dict(), f"{MODEL_DIR}/{username}_model.pth")

# ---------------- LOGIN & VERIFY ----------------
def login():
    if len(current_points) != 3:
        status.set("Select exactly 3 points")
        return

    if not os.path.exists(DATA_FILE):
        status.set("No users registered")
        return

    with open(DATA_FILE, "r") as f:
        users = json.load(f)

    if username not in users:
        status.set("User not found")
        return

    saved = users[username]
    saved_cx, saved_cy = saved["centroid"]
    image_path = os.path.join(IMAGE_DIR, selected_image)

    # 1. Centroid Check
    login_cx = sum(p[0] for p in current_points) / 3
    login_cy = sum(p[1] for p in current_points) / 3
    dist = math.sqrt((saved_cx-login_cx)**2 + (saved_cy-login_cy)**2)

    if dist > CENTROID_RADIUS:
        status.set("Failed: Incorrect Area")
        return

    # 2. CNN Patch Check
    model = PatchCNN()
    model_path = f"{MODEL_DIR}/{username}_model.pth"
    model.load_state_dict(torch.load(model_path))
    model.eval()

    correct = 0
    for (x, y) in current_points:
        patch = extract_patch(image_path, x, y)
        patch = torch.tensor(patch/255.0).permute(2, 0, 1).unsqueeze(0).float()
        
        with torch.no_grad():
            output = model(patch)
            prob = torch.softmax(output, dim=1)[0][1].item()
            if prob > THRESHOLD:
                correct += 1

    if correct >= 2:
        status.set("SUCCESS: Welcome!")
    else:
        status.set("Failed: Visual Mismatch")

def register():
    if len(current_points) != 3:
        status.set("Select 3 points first")
        return
    
    cx = sum(p[0] for p in current_points) / 3
    cy = sum(p[1] for p in current_points) / 3

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f: users = json.load(f)
    else: users = {}

    users[username] = {"image": selected_image, "centroid": (cx, cy)}
    with open(DATA_FILE, "w") as f: json.dump(users, f)

    status.set("Training... please wait.")
    root.update()
    train_model(os.path.join(IMAGE_DIR, selected_image))
    status.set("Registration Complete!")

# ---------------- UI LOADING ----------------
def load_image():
    global img_tk, current_points, canvas
    current_points = []
    for widget in root.winfo_children(): widget.destroy()

    image_path = os.path.join(IMAGE_DIR, selected_image)
    if mode == "login":
        img = apply_noise(image_path)
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)
    else:
        img_pil = Image.open(image_path)

    img_pil = img_pil.resize((DISPLAY_SIZE, DISPLAY_SIZE))
    img_tk = ImageTk.PhotoImage(img_pil)

    canvas = tk.Canvas(root, width=DISPLAY_SIZE, height=DISPLAY_SIZE)
    canvas.pack()
    canvas.create_image(0, 0, anchor="nw", image=img_tk)
    canvas.bind("<Button-1>", image_click)

    btn_text = "Save Password" if mode == "register" else "Verify Login"
    cmd = register if mode == "register" else login
    tk.Button(root, text=btn_text, font=('Arial', 12, 'bold'), bg='green', fg='white', command=cmd).pack(pady=10)
    tk.Label(root, textvariable=status, font=('Arial', 10)).pack()

def select_image(img_name):
    global selected_image
    selected_image = img_name
    load_image()

def show_image_pool():
    for w in root.winfo_children(): w.destroy()
    tk.Label(root, text="Select your background image", font=('Arial', 12)).pack(pady=10)
    frame = tk.Frame(root)
    frame.pack()
    
    if not os.path.exists(IMAGE_DIR):
        status.set(f"Error: {IMAGE_DIR} folder not found")
        return
        
    image_files = [f for f in os.listdir(IMAGE_DIR) if f.lower().endswith((".jpg", ".png", ".jpeg"))]
    
    if not image_files:
        tk.Label(frame, text="No images found in /images folder!").pack()
        return

    for i, img_name in enumerate(image_files):
        img = Image.open(os.path.join(IMAGE_DIR, img_name)).resize((100, 100))
        tk_img = ImageTk.PhotoImage(img)
        btn = tk.Button(frame, image=tk_img, command=lambda n=img_name: select_image(n))
        btn.image = tk_img
        btn.grid(row=i//4, column=i%4, padx=5, pady=5)

def start(entry):
    global username, mode
    username = entry.get().strip()
    if not username: 
        status.set("Enter a username")
        return
    model_path = f"{MODEL_DIR}/{username}_model.pth"
    mode = "login" if os.path.exists(model_path) else "register"
    show_image_pool()

root = tk.Tk()
root.title("CNN Graphical Password Auth")
status = tk.StringVar()
tk.Label(root, text="User Login / Registration", font=('Arial', 14)).pack(pady=10)
entry = tk.Entry(root, font=('Arial', 12))
entry.pack(pady=5)
entry.insert(0, "")
tk.Button(root, text="Get Started", command=lambda:start(entry)).pack(pady=5)
tk.Label(root, textvariable=status).pack()
root.mainloop()