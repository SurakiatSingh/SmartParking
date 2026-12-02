import argparse
import json
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

from flask import Flask, jsonify, render_template_string
import serial
from serial.tools import list_ports

SLOT_COUNT = 6
WEB_PORT = 5000

app = Flask(__name__)
state_lock = threading.Lock()
state = {
    "slots": [None] * SLOT_COUNT,
    "connected": False,
    "last_update": None,
    "port": "",
    "message": "Waiting for Arduino serial data",
}

PAGE = r"""
<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Parking 6</title>
<style>
:root{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#172033;background:#f3f6fb}
*{box-sizing:border-box}body{margin:0;padding:18px}
.wrap{max-width:780px;margin:auto}
header{background:#172554;color:white;border-radius:18px;padding:20px;margin-bottom:14px}
header h1{margin:0 0 5px;font-size:clamp(22px,5vw,32px)}
header p{margin:0;color:#dbeafe}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:14px}
.stat,.slot{background:white;border-radius:14px;padding:15px;box-shadow:0 2px 10px #1725540d}
.stat small{color:#64748b}.num{font-size:30px;font-weight:750}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.slot{border:2px solid #e2e8f0;display:flex;align-items:center;gap:12px;min-height:100px}
.slot .car{font-size:30px}.slot h2{font-size:18px;margin:0 0 4px}
.slot p{margin:0;font-weight:700}
.free{border-color:#86efac}.free p{color:#15803d}
.busy{border-color:#fca5a5}.busy p{color:#b91c1c}
.unknown{border-color:#cbd5e1}.unknown p{color:#64748b}
.footer{font-size:13px;color:#64748b;margin-top:14px}
.pill{display:inline-block;border-radius:99px;padding:4px 9px;font-size:12px;background:#e2e8f0;color:#334155}
@media(min-width:620px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:360px){body{padding:10px}.stats{gap:6px}.stat{padding:10px}.slot{padding:10px}}
</style>
</head>
<body><main class="wrap">
<header><h1>🅿 Smart Parking</h1><p>ระบบตรวจสอบที่จอดรถ 6 ช่อง</p><p style="margin-top:10px"><span class="pill" id="connection">กำลังตรวจสอบการเชื่อมต่อ…</span></p></header>
<section class="stats">
  <div class="stat"><small>ทั้งหมด</small><div class="num">6</div></div>
  <div class="stat"><small>ช่องว่าง</small><div class="num" id="free">—</div></div>
  <div class="stat"><small>ช่องไม่ว่าง</small><div class="num" id="busy">—</div></div>
</section>
<section class="grid" id="slots"></section>
<div class="footer">อัปเดตอัตโนมัติทุก 1 วินาที · หน้านี้แสดงผลจากข้อมูลที่ Python รับจาก Arduino</div>
</main>
<script>
const root = document.getElementById('slots');
for(let i=1;i<=6;i++){
 const el=document.createElement('article'); el.className='slot unknown'; el.id='slot'+i;
 el.innerHTML=`<div class="car">🚗</div><div><h2>ช่อง P${i}</h2><p>รอข้อมูล…</p></div>`;
 root.appendChild(el);
}
async function refresh(){
 try{
  const r=await fetch('/api/status',{cache:'no-store'}); const d=await r.json();
  document.getElementById('connection').textContent=d.connected?'Arduino เชื่อมต่อแล้ว':'ยังไม่ได้รับข้อมูล Serial';
  document.getElementById('connection').style.background=d.connected?'#dcfce7':'#fee2e2';
  document.getElementById('connection').style.color=d.connected?'#166534':'#991b1b';
  let free=0,busy=0,known=0;
  d.slots.forEach((v,i)=>{
   const el=document.getElementById('slot'+(i+1));
   const p=el.querySelector('p');
   el.className='slot '+(v===0?'free':v===1?'busy':'unknown');
   p.textContent=v===0?'ว่าง':v===1?'ไม่ว่าง':'รอข้อมูล…';
   if(v===0)free++; if(v===1)busy++; if(v!==null)known++;
  });
  document.getElementById('free').textContent=known===6?free:'—';
  document.getElementById('busy').textContent=known===6?busy:'—';
 }catch(e){document.getElementById('connection').textContent='ติดต่อเซิร์ฟเวอร์ไม่ได้';}
}
refresh();setInterval(refresh,1000);
</script></body></html>
"""

@app.get("/")
def index():
    return render_template_string(PAGE)

@app.get("/api/status")
def api_status():
    with state_lock:
        return jsonify(state.copy())

def set_message(message, connected=None):
    with state_lock:
        state["message"] = message
        if connected is not None:
            state["connected"] = connected

def serial_worker(port, baud):
    while True:
        try:
            set_message(f"Connecting to {port}…", False)
            with serial.Serial(port, baud, timeout=1) as ser:
                with state_lock:
                    state["port"] = port
                    state["message"] = f"Connected to {port}"
                # Some Arduino boards reset when serial opens.
                time.sleep(2)
                while True:
                    raw = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not raw:
                        continue
                    try:
                        payload = json.loads(raw)
                        slots = payload.get("slots")
                        if not isinstance(slots, list) or len(slots) != SLOT_COUNT:
                            continue
                        normalized = []
                        for v in slots:
                            if v in (0, 1, False, True):
                                normalized.append(int(v))
                            else:
                                raise ValueError("slot value must be 0 or 1")
                        with state_lock:
                            state["slots"] = normalized
                            state["connected"] = True
                            state["last_update"] = time.strftime("%H:%M:%S")
                            state["message"] = "Receiving data"
                    except (json.JSONDecodeError, ValueError, TypeError):
                        # Ignore non-JSON lines, such as boot messages.
                        continue
        except (serial.SerialException, OSError) as exc:
            set_message(f"Serial error: {exc}", False)
            with state_lock:
                state["slots"] = [None] * SLOT_COUNT
            time.sleep(3)

class DesktopGUI:
    def __init__(self, root, default_port):
        self.root = root
        root.title("Smart Parking 6 - Desktop Monitor")
        root.geometry("620x460")
        root.minsize(500, 400)
        root.configure(bg="#f1f5f9")

        title = tk.Label(root, text="SMART PARKING", font=("Segoe UI", 20, "bold"),
                         bg="#172554", fg="white", pady=14)
        title.pack(fill="x")

        controls = ttk.Frame(root, padding=12)
        controls.pack(fill="x")
        ttk.Label(controls, text="Serial Port:").grid(row=0, column=0, padx=4, pady=4)
        self.port_var = tk.StringVar(value=default_port)
        self.port_combo = ttk.Combobox(controls, textvariable=self.port_var, width=16)
        self.port_combo.grid(row=0, column=1, padx=4, pady=4)
        self.refresh_ports()
        ttk.Button(controls, text="Refresh Ports", command=self.refresh_ports).grid(row=0, column=2, padx=4)
        ttk.Button(controls, text="Connect / Restart", command=self.connect).grid(row=0, column=3, padx=4)
        self.status_label = ttk.Label(root, text="Starting web server…", padding=(12, 2))
        self.status_label.pack(anchor="w")

        self.cards = []
        grid = ttk.Frame(root, padding=12)
        grid.pack(fill="both", expand=True)
        for i in range(6):
            card = tk.Frame(grid, bg="white", highlightbackground="#cbd5e1", highlightthickness=1)
            card.grid(row=i//3, column=i%3, padx=6, pady=6, sticky="nsew")
            grid.columnconfigure(i%3, weight=1)
            grid.rowconfigure(i//3, weight=1)
            name = tk.Label(card, text=f"P{i+1}", font=("Segoe UI", 15, "bold"), bg="white")
            name.pack(pady=(16, 4))
            value = tk.Label(card, text="WAITING", font=("Segoe UI", 11, "bold"),
                             bg="#e2e8f0", fg="#334155", width=12, pady=7)
            value.pack(pady=(0, 16), padx=8)
            self.cards.append((card, value))

        self.footer = ttk.Label(root, text=f"Mobile web: http://<computer-ip>:{WEB_PORT}", padding=10)
        self.footer.pack(anchor="w")
        self.root.after(500, self.update_ui)

    def refresh_ports(self):
        ports = [p.device for p in list_ports.comports()]
        self.port_combo["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])

    def connect(self):
        port = self.port_var.get().strip()
        if not port:
            messagebox.showwarning("Serial Port", "เลือกพอร์ต COM ก่อน เช่น COM3")
            return
        threading.Thread(target=serial_worker, args=(port, 9600), daemon=True).start()
        self.status_label.config(text=f"กำลังเชื่อมต่อ {port} ที่ 9600 baud…")

    def update_ui(self):
        with state_lock:
            snapshot = {
                "slots": list(state["slots"]),
                "connected": state["connected"],
                "message": state["message"],
                "last_update": state["last_update"],
            }
        self.status_label.config(
            text=f'{snapshot["message"]} | Last update: {snapshot["last_update"] or "-"}'
        )
        for i, v in enumerate(snapshot["slots"]):
            card, label = self.cards[i]
            if v == 0:
                card.config(bg="#dcfce7", highlightbackground="#22c55e")
                label.config(text="FREE / ว่าง", bg="#bbf7d0", fg="#166534")
            elif v == 1:
                card.config(bg="#fee2e2", highlightbackground="#ef4444")
                label.config(text="OCCUPIED", bg="#fecaca", fg="#991b1b")
            else:
                card.config(bg="white", highlightbackground="#cbd5e1")
                label.config(text="WAITING", bg="#e2e8f0", fg="#334155")
        self.root.after(500, self.update_ui)

def run_web(host, port):
    app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)

def main():
    parser = argparse.ArgumentParser(description="Smart Parking 6 GUI + mobile web")
    parser.add_argument("--port", default="COM2", help="Arduino serial port, e.g. COM2")
    parser.add_argument("--web-port", type=int, default=WEB_PORT, help="Web port (default 5000)")
    args = parser.parse_args()

    threading.Thread(target=run_web, args=("0.0.0.0", args.web_port), daemon=True).start()
    root = tk.Tk()
    gui = DesktopGUI(root, args.port)
    root.mainloop()

if __name__ == "__main__":
    main()
