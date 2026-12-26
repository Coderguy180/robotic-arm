# 6-Servo Robotic Arm

A 3D-printed tabletop robotic arm controlled from a laptop keyboard. An Arduino Uno takes commands over USB and drives six hobby servos through a PCA9685 servo driver.

<!-- Add a photo or GIF of the arm here: ![Robotic arm](docs/arm.jpg) -->

## Features

- **Keyboard and on-screen control** from a small Python app, with live joint angles
- **Smooth motion:** the Arduino steps each servo towards its target instead of jumping
- **Angle limits** for every joint, in both the firmware and the app
- **Startup check** that reports whether the PCA9685 is connected, instead of freezing
- **Error reporting:** the app shows the Arduino's messages and warns if it restarts by itself
- **Plain-text serial commands**, so the arm also works from any serial terminal

## How it works

```mermaid
flowchart LR
    A[Laptop<br/>arm_control.py] -->|USB serial| B[Arduino Uno]
    B -->|I2C| C[PCA9685]
    D[12 V SMPS] --> E[XL4015 buck<br/>5.3-5.5 V]
    E -->|servo power| C
    C -->|PWM + power| F[6 servos]
```

The Arduino is powered by USB. The servos have their own supply, and all grounds are connected.

## Hardware

| Part | Qty | Notes |
|---|---|---|
| Arduino Uno R3 | 1 | With a USB-B **data** cable |
| PCA9685 16-channel servo driver | 1 | I2C address `0x40` |
| MG996R servo, 180° | 3 | Base, shoulder, elbow |
| SG92R or MG90S servo, 180° | 3 | Wrist pitch, wrist roll, gripper |
| 12 V 5 A SMPS | 1 | Servo supply |
| XL4015 5 A buck converter | 1 | Set to 5.3-5.5 V |
| 1000 µF 16 V capacitor | 1 | Optional, across the servo supply |
| 3D-printed parts | 1 set | Arm, base and gripper |

## Wiring

![Wiring schematic](docs/schematic.png)

[Schematic as PDF](docs/schematic.pdf)

| From | To |
|---|---|
| Uno `A4` | PCA9685 `SDA` |
| Uno `A5` | PCA9685 `SCL` |
| Uno `5V` | PCA9685 `VCC` |
| Uno `GND` | PCA9685 `GND` |
| SMPS `+V` / `-V` | Buck `IN+` / `IN-` |
| Buck `OUT+` / `OUT-` | PCA9685 screw terminal `V+` / `GND` |

Leave `OE` and the `V+` pin on the PCA9685's side header unconnected.

| Channel | Joint | Servo | Limits | Home |
|---|---|---|---|---|
| 0 | Base | MG996R | 0-180° | 90° |
| 1 | Shoulder | MG996R | 15-165° | 90° |
| 2 | Elbow | MG996R | 0-180° | 90° |
| 3 | Wrist pitch | SG92R / MG90S | 0-180° | 90° |
| 4 | Wrist roll | SG92R / MG90S | 0-180° | 90° |
| 5 | Gripper | SG92R / MG90S | 10-90° | 50° |

> [!WARNING]
> - Set the buck converter to 5.3-5.5 V **before** connecting the PCA9685. 12 V will destroy the servos.
> - Never power the servos from the Arduino's 5V pin.
> - The SMPS input terminals carry mains voltage. Cover them, and switch off at the wall before touching any wiring.
> - Switch off at once if a servo buzzes or gets hot. A stalled servo can burn out.

## Setup

### 1. Arduino

1. Open `robotic_arm/robotic_arm.ino` in the Arduino IDE.
2. In **Library Manager**, install **Adafruit PWM Servo Driver Library**.
3. Select **Arduino Uno** and its port, then upload.
4. Open the Serial Monitor at **115200 baud** and press reset. You should see `PCA9685 found`, then `READY`.
5. Close the Serial Monitor. Only one program can use the port.

### 2. Laptop

Needs Python 3 with Tkinter, which the standard Windows installer includes.

```bash
pip install -r requirements.txt
python arm_control.py
```

The app finds the Arduino by itself. To choose the port, add it to the command: `python arm_control.py COM15`.

### 3. Assembly

1. With the servo horns off, power up and press **H** to send every servo to its home position.
2. Fit the horns so the arm is upright and the gripper is half open.
3. Move each joint a little at a time. Narrow `ANGLE_MIN` and `ANGLE_MAX` in **both** `robotic_arm.ino` and `arm_control.py` to match what your arm can reach.

## Controls

Wait for the green **READY** bar, click the window, then hold a key.

| Keys | Action |
|---|---|
| `←` `→` | Base |
| `↑` `↓` | Shoulder |
| `W` `S` | Elbow |
| `A` `D` | Wrist pitch |
| `Q` `E` | Wrist roll |
| `Z` `X` | Gripper |
| `H` | Home |
| `+` `-` | Faster / slower |
| `Esc` | Quit |

If a joint moves the wrong way, swap its `+1` and `-1` in `KEYMAP`.

## Serial commands

115200 baud, one command per line.

| Command | Action | Example |
|---|---|---|
| `S<ch>:<angle>` | Move one servo | `S1:120` |
| `A <a0> ... <a5>` | Move all six servos | `A 90 90 90 90 90 50` |
| `V<speed>` | Degrees per 20 ms step, 0.5-10 | `V2` |
| `H` | Go home | `H` |
| `?` | Print the current angles | `?` |

## Troubleshooting

| Problem | Likely cause |
|---|---|
| `PCA9685 NOT found` | Loose or swapped `SDA` / `SCL`, or no power on `VCC` |
| `Access is denied` on the port | The Serial Monitor or another copy of the app is open |
| No Arduino port listed | Charge-only USB cable. Ports marked "Bluetooth" are not the Arduino. |
| Commands return `OK` but nothing moves | No voltage at the PCA9685 screw terminal |
| Servo voltage collapses | Short circuit, stalled servo, or the buck's current limit is set too low |
| Arduino restarts when a servo moves | Power or ground problem |

## Project structure

```
├── robotic_arm/
│   └── robotic_arm.ino    # Arduino firmware
├── arm_control.py         # Keyboard control app
├── requirements.txt
└── docs/
    ├── schematic.png
    └── schematic.pdf
```

## Status

- [x] Firmware, control app and wiring schematic
- [x] Base joint tested on the hardware
- [ ] Stable servo supply with several servos connected (voltage currently drops)
- [ ] All six joints running together
- [ ] Angle limits tuned to the finished arm

## Future ideas

- Wireless control with an ESP32
- Record and replay movements
- Inverse kinematics, to move the gripper to a point

## Author

Shrivardhan Gamji
