#!/usr/bin/env python3
"""
bomb.py
ASCII video player that auto-installs missing dependencies.
"""

import sys
import subprocess
import os

# List of required packages
REQUIRED = ["imageio[ffmpeg]", "pillow", "numpy"]

def install_missing(packages):
    """
    Install missing pip packages using the current Python executable.
    """
    for pkg in packages:
        try:
            __import__(pkg.split("[")[0])  # import base package name
        except ImportError:
            print(f"⚡ Installing missing package: {pkg}")
            subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

# Make sure dependencies are available
install_missing(REQUIRED)

# Now safe to import
import numpy as np
import imageio.v3 as iio
from PIL import Image
import time, shutil

# === ASCII explosion player ===

ASCII_RAMP = "@%#*+=-:. "
CSI = "\x1b["
RESET = CSI + "0m"

def ansi_color_from_rgb(r, g, b):
    return f"\x1b[38;2;{r};{g};{b}m"

def term_size():
    try:
        cols, rows = shutil.get_terminal_size()
    except Exception:
        cols, rows = (80, 24)
    return cols, rows

def clear_screen():
    sys.stdout.write(CSI + "2J" + CSI + "H")

def remove_yellow(img):
    r = img[..., 0].astype(float) / 255.0
    g = img[..., 1].astype(float) / 255.0
    b = img[..., 2].astype(float) / 255.0
    yellow_mask = (r > 0.6) & (g > 0.55) & (b < 0.5)
    out = img.copy()
    out[yellow_mask] = (0, 0, 0)
    return out

def frame_to_ascii(img, out_w, scale_y=0.55, enable_color=False):
    h, w, _ = img.shape
    out_h = max(2, int((h / w) * out_w * scale_y))
    pil = Image.fromarray(img).resize((out_w, out_h), Image.BICUBIC)
    arr = np.array(pil)

    lum = (0.2989 * arr[...,0] + 0.5870 * arr[...,1] + 0.1140 * arr[...,2]).astype(np.uint8)
    ramp = ASCII_RAMP
    n = len(ramp)
    lines = []
    for row_idx in range(arr.shape[0]):
        row_chars = []
        for col_idx in range(arr.shape[1]):
            L = lum[row_idx, col_idx]
            idx = int((L / 255.0) * (n - 1))
            ch = ramp[idx]
            if enable_color:
                r, g, b = arr[row_idx, col_idx]
                row_chars.append(f"{ansi_color_from_rgb(r, g, b)}{ch}{RESET}")
            else:
                row_chars.append(ch)
        lines.append("".join(row_chars))
    return lines

def play_video_ascii(path, target_width=None, enable_color=False, scale_y=0.55, disable_chroma=False):
    reader = iio.imiter(path)
    fps = 24.0  # fallback fps
    try:
        meta = iio.immeta(path)
        fps = meta.get('fps', fps)
    except Exception:
        pass

    delay = 1.0 / fps
    cols, _ = term_size()
    out_w = target_width or (cols - 4)

    clear_screen()
    last_frame_time = time.perf_counter()
    try:
        for frame in reader:
            if frame.dtype != np.uint8:
                frame = (np.clip(frame, 0, 1) * 255).astype(np.uint8)
            if frame.shape[2] == 4:
                frame = frame[..., :3]

            if not disable_chroma:
                frame = remove_yellow(frame)

            lines = frame_to_ascii(frame, out_w, scale_y=scale_y, enable_color=enable_color)

            sys.stdout.write(CSI + "H")
            sys.stdout.write("\n".join(lines))
            sys.stdout.flush()

            now = time.perf_counter()
            elapsed = now - last_frame_time
            to_wait = delay - elapsed
            if to_wait > 0:
                time.sleep(to_wait)
            last_frame_time = time.perf_counter()

    except KeyboardInterrupt:
        clear_screen()
        print("Stopped.")
    finally:
        clear_screen()

if __name__ == "__main__":
    os.system('cls' if os.name == 'nt' else 'clear')
    print("Welcome to Python Video Recreator v3.48! \n")
    print("Recreator by Souhardya Sengupta. YT: @jnsi6000")
    path = input("Enter path to video file: ").strip()
    if not os.path.exists(path):
        print("File not found:", path)
        sys.exit(1)

    color = input("Enable color output? (y/n): ").strip().lower().startswith("y")
    width = input("Target ASCII width (blank for auto): ").strip()
    width = int(width) if width.isdigit() else None

    play_video_ascii(path, target_width=width, enable_color=color)
    player_state_exit=input("Finished. Press ENTER key to exit.")
