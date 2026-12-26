"""
Keyboard control for the 6-DOF robotic arm (version 2: shows the Arduino's replies).
Works with robotic_arm.ino on the Arduino Uno.

Setup (once):   pip install pyserial
Run:            press F5 in IDLE,  or:  python arm_control.py COM15

Click the window, then hold the keys (or hold the on-screen buttons):
    Left / Right  base         Up / Down  shoulder     W / S  elbow
    A / D         wrist pitch  Q / E      wrist roll   Z / X  gripper
    H  home       + / -  faster / slower               Esc    quit

Close the Arduino IDE's Serial Monitor first: only one program can use the port.
"""
import sys
import time
import tkinter as tk

import serial
import serial.tools.list_ports

PORT = ""             # leave empty to find the Arduino automatically, or e.g. "COM15"
BAUD = 115200
TICK_MS = 40          # how often held keys move the arm
step_deg = 1          # degrees per tick while a key is held (+ / - changes it)

NAMES = ["Base", "Shoulder", "Elbow", "Wrist pitch", "Wrist roll", "Gripper"]
# Must match the limits and home position in robotic_arm.ino
ANGLE_MIN = [0, 15, 0, 0, 0, 10]
ANGLE_MAX = [180, 165, 180, 180, 180, 90]
HOME = [90, 90, 90, 90, 90, 50]

# key -> (servo channel, direction)
KEYMAP = {
    "Left": (0, +1), "Right": (0, -1),
    "Up": (1, +1), "Down": (1, -1),
    "w": (2, +1), "s": (2, -1),
    "a": (3, +1), "d": (3, -1),
    "q": (4, +1), "e": (4, -1),
    "z": (5, +1), "x": (5, -1),
}


def find_port():
    if len(sys.argv) > 1:
        return sys.argv[1]
    if PORT:
        return PORT
    ports = [p for p in serial.tools.list_ports.comports()
             if "bluetooth" not in (p.description or "").lower()]
    for p in ports:
        desc = f"{p.description} {p.manufacturer or ''}".lower()
        if any(k in desc for k in ("arduino", "ch340", "usb serial", "usb-serial", "wch")):
            return p.device
    if len(ports) == 1:
        return ports[0].device
    sys.exit("Arduino not found (Bluetooth ports are ignored). Check the USB cable, "
             "or set PORT near the top of this file.")


port = find_port()
print(f"Connecting to {port} ...")
try:
    ser = serial.Serial(port, BAUD, timeout=0, write_timeout=0.5)
except serial.SerialException as err:
    sys.exit(f"Could not open {port}: {err}\n"
             "Close the Arduino IDE and any other arm window, then try again.")

angles = HOME[:]
held = set()
ready = False
closing = False
opened_at = time.time()
rx = b""

root = tk.Tk()
root.title("Robotic arm - keyboard control")
root.resizable(False, False)

status = tk.Label(root, font=("Arial", 11, "bold"), fg="white", bg="#b36b00",
                  width=48, pady=6, wraplength=430)
status.pack(fill="x")
grid = tk.Frame(root, padx=12, pady=8)
grid.pack()
angle_lbls = []
speed_lbl = tk.Label(root, font=("Arial", 10))
speed_lbl.pack()
tk.Label(root, text="Messages from the Arduino:", font=("Arial", 9)).pack(anchor="w", padx=12)
log = tk.Text(root, height=8, width=58, font=("Consolas", 9), state="disabled", takefocus=0)
log.pack(padx=12, pady=(0, 10))


def set_status(text, colour):
    status.config(text=text, bg=colour)


def add_log(line):
    log.config(state="normal")
    log.insert("end", line + "\n")
    if int(log.index("end-1c").split(".")[0]) > 200:
        log.delete("1.0", "50.0")
    log.see("end")
    log.config(state="disabled")


def refresh():
    for i, lbl in enumerate(angle_lbls):
        lbl.config(text=f"{angles[i]}°")
    speed_lbl.config(text=f"Speed: {step_deg}   (+ / - to change)      H = home      Esc = quit")


def send(cmd):
    try:
        ser.write((cmd + "\n").encode())
    except (serial.SerialException, OSError) as err:
        lost(err)


def lost(err):
    global ready
    ready = False
    held.clear()
    set_status("Lost the Arduino. Check the USB cable, then restart this program.", "#a31515")
    add_log(f"[error] {err}")


def handle_line(line):
    global ready, angles
    add_log(line)
    if "BOOT: Arduino started" in line:
        if ready:
            add_log("[!] The Arduino RESTARTED by itself: power or ground problem")
        ready = False
        held.clear()
        set_status("Arduino starting ...", "#b36b00")
    elif "NOT found" in line:
        ready = False
        set_status("PCA9685 NOT FOUND: check SDA-A4, SCL-A5, VCC-5V, GND-GND, "
                   "then press reset on the Arduino", "#a31515")
    elif line.startswith("READY"):
        ready = True
        angles = HOME[:]
        send("V3")
        refresh()
        set_status("READY: click here, then hold the keys", "#1a7f37")


def go_home():
    global angles
    if ready:
        angles = HOME[:]
        send("H")
        refresh()


def key_name(event):
    k = event.keysym
    return k if len(k) > 1 else k.lower()


def on_press(event):
    global step_deg
    k = key_name(event)
    if k in KEYMAP:
        held.add(k)
    elif k == "h":
        go_home()
    elif k in ("plus", "equal", "KP_Add"):
        step_deg = min(6, step_deg + 1)
        refresh()
    elif k in ("minus", "KP_Subtract"):
        step_deg = max(1, step_deg - 1)
        refresh()
    elif k == "Escape":
        quit_app()


def tick():
    global rx
    if closing:
        return
    try:
        rx += ser.read(ser.in_waiting or 0)
    except (serial.SerialException, OSError) as err:
        lost(err)
        return
    while b"\n" in rx:
        raw, rx = rx.split(b"\n", 1)
        line = raw.decode(errors="replace").strip()
        if line:
            handle_line(line)

    if not ready and opened_at and time.time() - opened_at > 8 and log.index("end-1c") == "1.0":
        set_status("No reply from the Arduino: upload robotic_arm.ino again "
                   "and check the port", "#a31515")

    if ready:
        changed = set()
        for k in list(held):
            ch, direction = KEYMAP[k]
            new = max(ANGLE_MIN[ch], min(ANGLE_MAX[ch], angles[ch] + direction * step_deg))
            if new != angles[ch]:
                angles[ch] = new
                changed.add(ch)
        for ch in changed:
            send(f"S{ch}:{angles[ch]}")
        if changed:
            refresh()
    root.after(TICK_MS, tick)


def quit_app():
    global closing
    closing = True
    try:
        ser.close()
    finally:
        root.destroy()


SYMBOL = {"Left": "←", "Right": "→", "Up": "↑", "Down": "↓"}
for i, name in enumerate(NAMES):
    tk.Label(grid, text=f"{i}  {name}", font=("Arial", 11), width=14, anchor="w").grid(row=i, column=0)
    lbl = tk.Label(grid, font=("Consolas", 13), width=6)
    lbl.grid(row=i, column=1)
    angle_lbls.append(lbl)
    for col, k in enumerate([k for k, v in KEYMAP.items() if v[0] == i]):
        b = tk.Button(grid, text=SYMBOL.get(k, k.upper()), width=5, takefocus=0)
        b.grid(row=i, column=2 + col, padx=3, pady=2)
        b.bind("<ButtonPress-1>", lambda e, k=k: held.add(k))
        b.bind("<ButtonRelease-1>", lambda e, k=k: held.discard(k))

root.bind("<KeyPress>", on_press)
root.bind("<KeyRelease>", lambda e: held.discard(key_name(e)))
root.bind("<FocusOut>", lambda e: held.clear() if e.widget is root else None)
root.bind("<Button-1>", lambda e: root.focus_set())
root.protocol("WM_DELETE_WINDOW", quit_app)

set_status(f"Connected to {port}, waiting for the Arduino ...", "#b36b00")
refresh()
root.after(TICK_MS, tick)
root.focus_force()
root.mainloop()
