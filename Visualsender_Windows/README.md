# Visualsender for Windows

A Python desktop sender for transferring files as animated QR codes to the existing VQR1 Mac receiver. No `.exe` build is required.

## Run from VS Code

Open this folder in VS Code, open **Terminal → New Terminal** (PowerShell), then run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-sender.txt
.\.venv\Scripts\python.exe sender.py
```

If the `py` command is unavailable, install Python 3 from python.org and enable the option to add Python to PATH, then reopen VS Code.

Add files with **Add files…** or drag them into the file list. Choose an FPS, then select **Start / restart**. Use **Pause / resume** to pause the animation, **Full screen** to enlarge the QR, and Escape to exit full screen. Keep the Mac receiver scanning while the QR animation runs. Transfers loop automatically; the receiver verifies file size and SHA-256.

Each file must be 10 MiB or smaller, matching the receiver's configured limit. See `PROTOCOL.md` for the exact frame format.
