"""Interface gráfica em português."""
import json
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk
from pathlib import Path

import studio

root = tk.Tk()
root.title("AI Video Studio PT")
root.configure(bg="#102334")
root.columnconfigure(0, weight=1)
root.minsize(600, 510)
root.option_add("*Font", "{Segoe UI} 10")
bg, fg, mint = "#102334", "#edf5fc", "#62e6c0"
box = tk.Frame(root, bg=bg, padx=26, pady=18)
box.grid(sticky="ew")
for i in range(3):
    box.columnconfigure(i, weight=1, uniform="col")


def label(text, row, col=0, span=3, color=fg, size=10):
    tk.Label(box, text=text, fg=color, bg=bg, font=("Segoe UI", size, "bold")
             ).grid(row=row, column=col, columnspan=span, sticky="w", pady=(8, 4))


label("AI Video Studio   /   PT", 0, size=20)
label("WAN 2.2  •  5B     /     LOCAL     /     MP4   24 FPS", 1, color=mint)
label("Descreva a cena e o movimento da câmera", 2)
scene = tk.Text(box, height=4, width=50, wrap="word", padx=10, pady=8, undo=True)
scene.grid(row=3, column=0, columnspan=3, sticky="ew")
scene.insert("1.0", "Um veleiro cruza o mar ao pôr do sol. A câmera se aproxima lentamente.")
label("Foto opcional  ·  nome do arquivo na pasta input do ComfyUI", 4)
photo = ttk.Entry(box)
photo.grid(row=5, columnspan=3, sticky="ew", ipady=4)
label("Perfil", 6, 0, 1)
label("Formato", 6, 1, 1)
label("Porta local", 6, 2, 1)
profile = ttk.Combobox(box, values=list(studio.PROFILES), state="readonly", width=14)
profile.current(0)
orientation = ttk.Combobox(box, values=["Horizontal", "Vertical"], state="readonly", width=14)
orientation.current(0)
port = ttk.Entry(box, width=8)
port.insert(0, "8000")
for i, widget in enumerate((profile, orientation, port)):
    widget.grid(row=7, column=i, sticky="ew", padx=(0, 6), ipady=3)
detail = tk.StringVar()
tk.Label(box, textvariable=detail, bg=bg, fg=mint).grid(row=8, columnspan=3, sticky="w", pady=10)


def describe(event=None):
    w, h, count = studio.PROFILES[profile.get()]
    if orientation.current():
        w, h = h, w
    detail.set(f"{w} × {h}    /    {count} quadros    /    {count/24:.1f} segundos")


describe()
for combo in (profile, orientation):
    combo.bind("<<ComboboxSelected>>", describe)
message = tk.StringVar(value="Exporte o fluxo sem conexão ou verifique o ComfyUI antes de gerar.")
last_job = None
results = queue.Queue()
buttons = []


def run(action):
    try:
        if action == "Consultar":
            if not last_job:
                message.set("Envie um pedido nesta janela primeiro.")
                return
            number, job = last_job
        else:
            graph = studio.workflow(scene.get("1.0", "end"), profile.get(),
                                    orientation.current(), photo.get())
            if action == "Exportar JSON":
                path = filedialog.asksaveasfilename(defaultextension=".json",
                                                     filetypes=[("Fluxo API", "*.json")])
                if path:
                    Path(path).write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf8")
                    message.set("Fluxo salvo em " + path)
                return
            number = int(port.get())
    except (OSError, ValueError) as exc:
        message.set(str(exc))
        return

    def task():
        try:
            if action == "Consultar":
                results.put((studio.status(number, job), None))
            elif action == "Verificar":
                results.put((studio.check(number, graph), None))
            else:
                key = studio.submit(number, graph)
                results.put(("Na fila. Use Consultar para acompanhar.\n" + key, (number, key)))
        except ConnectionRefusedError:
            results.put(("Conexão recusada. Abra o ComfyUI e confira a porta (8000 ou 8188).", None))
        except Exception as exc:
            results.put(("Falha: " + str(exc), None))

    for button in buttons:
        button.config(state="disabled")
    message.set("Consultando o ComfyUI local…")
    threading.Thread(target=task, daemon=True).start()
    root.after(100, receive)


def receive():
    global last_job
    try:
        text, key = results.get_nowait()
    except queue.Empty:
        root.after(100, receive)
        return
    last_job = key or last_job
    message.set(text)
    for button in buttons:
        button.config(state="normal")


bar = tk.Frame(box, bg=bg)
bar.grid(row=9, columnspan=3, sticky="ew")
for name in ("Verificar", "Exportar JSON", "Gerar vídeo", "Consultar"):
    btn = tk.Button(bar, text=name, command=lambda n=name: run(n), relief="flat",
                    bg=mint if name == "Gerar vídeo" else "#d5e3ef", fg=bg, pady=7)
    btn.pack(side="left", expand=True, fill="x", padx=(0, 5))
    buttons.append(btn)
tk.Label(box, textvariable=message, bg=bg, fg=fg, wraplength=520,
         justify="left").grid(row=10, columnspan=3, sticky="w", pady=12)
if __name__ == "__main__":
    root.mainloop()
