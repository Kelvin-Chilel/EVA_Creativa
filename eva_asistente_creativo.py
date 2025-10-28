import customtkinter as ctk
from tkinter import scrolledtext, Toplevel, ttk
from PIL import Image, ImageTk
import speech_recognition as sr
import pyttsx3
import pywhatkit
import datetime
import threading
import time
import random
import os
import torch
from diffusers import StableDiffusionPipeline

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

WINDOW_WIDTH = 900
WINDOW_HEIGHT = 920

PRIMARY = "#3DF5C0"
SECONDARY = "#102A2C"
TEXT = "#E0F7F5"

MODEL_REPO = "runwayml/stable-diffusion-v1-5"  

# ---------------- VENTANA ----------------
window = ctk.CTk()
window.title("EVA - Asistente Virtual Inteligente")
window.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
window.minsize(800, 700)

# ---------------- HISTORIAL Y CHAT ----------------
conversation_history = []

header = ctk.CTkFrame(window, fg_color=SECONDARY, corner_radius=0)
header.pack(padx=0, pady=0, fill="x")

try:
    logo = Image.open("Logotipo Tecnología Azul (1).jpg")
    logo = logo.resize((80, 80), Image.LANCZOS)
    logo_img = ImageTk.PhotoImage(logo)
    logo_label = ctk.CTkLabel(header, image=logo_img, text="")
    logo_label.pack(side="left", padx=18, pady=8)
except Exception:
    logo_label = ctk.CTkLabel(header, text="EVA", text_color=PRIMARY, font=("Segoe UI", 26, "bold"))
    logo_label.pack(side="left", padx=18, pady=8)

title_label = ctk.CTkLabel(header, text="Asistente Virtual EVA", font=("Segoe UI Semibold", 20), text_color=TEXT)
title_label.pack(side="left", padx=8)

chat_frame = ctk.CTkFrame(window, fg_color="#1A3A3D", corner_radius=0)
chat_frame.pack(padx=12, pady=(12,0), fill="both", expand=True)

chat_area = scrolledtext.ScrolledText(
    chat_frame, wrap="word", state="disabled",
    bg="#0E2426", fg="white", font=("Consolas", 13),
    borderwidth=0, relief="flat", padx=10, pady=10, height=18
)
chat_area.pack(padx=12, pady=12, fill="both", expand=True)

status_label = ctk.CTkLabel(window, text="🔊 EVA está lista.", text_color=PRIMARY, font=("Segoe UI", 11))
status_label.pack(pady=(4,8))

# ---------------- BOTONES ----------------
button_frame = ctk.CTkFrame(window, fg_color="transparent")
button_frame.pack(pady=6)

def animate_button(btn):
    for i in range(3):
        btn.configure(fg_color="#2DE0B2")
        window.update()
        time.sleep(0.05)
        btn.configure(fg_color=PRIMARY)
        window.update()
        time.sleep(0.05)

def on_start():
    threading.Thread(target=animate_button, args=(start_btn,), daemon=True).start()
    threading.Thread(target=start_assistant, daemon=True).start()

def show_history():
    global history_window
    if 'history_window' in globals() and history_window and history_window.winfo_exists():
        history_window.focus()
        return

    def _create():
        global history_window
        history_window = Toplevel(window)
        history_window.title("Historial de Conversaciones - EVA")
        history_window.geometry("700x600")
        history_window.configure(bg="#0E2426")

        history_text = scrolledtext.ScrolledText(
            history_window, wrap="word", bg="#0E2426",
            fg="white", font=("Consolas", 12), borderwidth=0
        )
        history_text.pack(fill="both", expand=True, padx=12, pady=12)

        for msg in conversation_history:
            history_text.insert("end", msg + "\n")
        history_text.config(state="disabled")

    threading.Thread(target=_create, daemon=True).start()

start_btn = ctk.CTkButton(button_frame, text="▶ Iniciar EVA", fg_color=PRIMARY,
                          hover_color="#2DE0B2", text_color="black",
                          corner_radius=15, width=160, height=38,
                          command=on_start)
start_btn.pack(side="left", padx=10)

history_btn = ctk.CTkButton(button_frame, text="📜 Ver Historial", fg_color="#2D9BF0",
                            hover_color="#1B6FB3", text_color="white",
                            corner_radius=15, width=160, height=38,
                            command=show_history)
history_btn.pack(side="left", padx=10)

exit_btn = ctk.CTkButton(button_frame, text="✖ Salir", fg_color="#C74343",
                         hover_color="#E35D5D", text_color="white",
                         corner_radius=15, width=120, height=38,
                         command=window.destroy)
exit_btn.pack(side="left", padx=10)

# ---------------- VOZ ----------------
name = "eva"
listener = sr.Recognizer()
engine = pyttsx3.init()
voice_active = True

voices = engine.getProperty('voices')
if voices:
    engine.setProperty('voice', voices[0].id)
engine.setProperty('rate', 174)
engine.setProperty('volume', 1.0)

def append_chat(message):
    chat_area.config(state="normal")
    chat_area.insert("end", message + "\n\n")
    chat_area.config(state="disabled")
    chat_area.yview("end")
    conversation_history.append(message)

def talk(text):
    append_chat(f"EVA: {text}")
    def _speak():
        try:
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass
    threading.Thread(target=_speak, daemon=True).start()

status_label.configure(text="🔄 Cargando módulo visual (Stable Diffusion)...")
append_chat("EVA: Cargando módulo visual. Esto puede tardar unos minutos la primera vez...")

device = "cuda" if torch.cuda.is_available() else "cpu"

image_model = None
model_loading_error = None

def load_image_model():
    global image_model, model_loading_error
    try:
        torch_dtype = torch.float16 if device == "cuda" else torch.float32

        pipe = StableDiffusionPipeline.from_pretrained(
            MODEL_REPO,
            torch_dtype=torch_dtype,
            safety_checker=None, 
            revision="fp16" if device == "cuda" else None
        )
        pipe = pipe.to(device)
        image_model = pipe
        talk("EVA Visual está lista para crear imágenes.")
        status_label.configure(text="✅ EVA Visual lista.")
    except Exception as e:
        model_loading_error = str(e)
        talk("No pude cargar el módulo visual correctamente.")
        status_label.configure(text="❌ Error cargando módulo visual.")
        append_chat("Error carga modelo: " + str(e))

threading.Thread(target=load_image_model, daemon=True).start()

# ---------------- FUNCIONES ----------------
def buscar_google(query):
    try:
        pywhatkit.search(query)
        return f"He abierto los resultados de '{query}' en tu navegador."
    except Exception as e:
        return f"No pude realizar la búsqueda: {e}"

def set_alarm(alarm_time):
    current_time = datetime.datetime.now().strftime('%H:%M')
    while current_time != alarm_time and voice_active:
        current_time = datetime.datetime.now().strftime('%H:%M')
        time.sleep(1)
    if voice_active:
        talk("¡Es hora! La alarma está sonando.")

def play_music(music):
    try:
        pywhatkit.playonyt(music)
    except Exception:
        talk("Lo siento, no pude reproducir la música.")

def show_progress_window(prompt_text):
    pw = Toplevel(window)
    pw.title("Generando imagen...")
    pw.geometry("420x120")
    pw.resizable(False, False)
    pw.configure(bg="#0E2426")

    lbl = ctk.CTkLabel(pw, text=f"Generando: {prompt_text}", anchor="w", width=400)
    lbl.pack(pady=(12,6), padx=12)

    progress = ttk.Progressbar(pw, mode="indeterminate", length=360)
    progress.pack(pady=(0,12), padx=12)
    progress.start(10)
    return pw, progress

def create_image(prompt):
    if image_model is None:
        if model_loading_error:
            talk("El módulo visual no está disponible: " + model_loading_error)
        else:
            talk("El módulo visual aún se está inicializando. Espera unos segundos.")
        return

    talk("Generando tu imagen. Esto puede tardar un momento...")
    append_chat(f"EVA: Generando imagen para: \"{prompt}\"")

    prog_win, prog_bar = show_progress_window(prompt)

    def generate():
        try:
            generator = torch.Generator(device).manual_seed(random.randint(0, 2**32 - 1))
            if device == "cuda":
                with torch.autocast(device_type="cuda"):
                    image = image_model(prompt, num_inference_steps=25, guidance_scale=7.5, generator=generator).images[0]
            else:
                image = image_model(prompt, num_inference_steps=35, guidance_scale=7.5, generator=generator).images[0]

            filename = f"eva_creacion_{int(time.time())}.png"
            image.save(filename)

            def show_image_ui():
                try:
                    prog_bar.stop()
                    prog_win.destroy()
                except Exception:
                    pass

                img_window = Toplevel(window)
                img_window.title(f"EVA - Creación: {prompt}")
                img_window.configure(bg="#0E2426")

                # ajustar tamaño manteniendo aspecto, máximo 760x760
                max_size = 760
                w, h = image.size
                scale = min(max_size / w, max_size / h, 1.0)
                new_w, new_h = int(w * scale), int(h * scale)
                img_resized = image.resize((new_w, new_h), Image.LANCZOS)
                img_tk = ImageTk.PhotoImage(img_resized)

                img_label = ctk.CTkLabel(img_window, image=img_tk, text="")
                img_label.image = img_tk
                img_label.pack(padx=12, pady=12)

                # botón para guardar en otra ruta
                def save_as():
                    try:
                        from tkinter import filedialog
                        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Image", "*.png")])
                        if path:
                            image.save(path)
                            talk("Imagen guardada.")
                    except Exception:
                        talk("No pude guardar la imagen.")

                save_btn = ctk.CTkButton(img_window, text="Guardar como...", fg_color="#2D9BF0", hover_color="#1B6FB3", command=save_as)
                save_btn.pack(pady=(0,12))

                talk("Aquí tienes tu creación.")
                append_chat(f"EVA: Imagen generada y guardada como {filename}")

            window.after(100, show_image_ui)

        except Exception as e:
            try:
                prog_bar.stop()
                prog_win.destroy()
            except Exception:
                pass
            talk("Ocurrió un error generando la imagen: " + str(e))
            append_chat("Error generación imagen: " + str(e))

    threading.Thread(target=generate, daemon=True).start()

def run_eva(command):
    rec = command.lower().strip()
    append_chat(f"Usuario: {rec}")

    if rec.startswith("reproduce") or "reproduce" in rec:
        music = rec.replace('reproduce', '').strip()
        if music == "":
            talk("¿Qué quieres que reproduzca?")
        else:
            talk(f"Reproduciendo {music}")
            threading.Thread(target=play_music, args=(music,), daemon=True).start()

    elif 'hora' in rec:
        time_now = datetime.datetime.now().strftime('%I:%M %p')
        talk(f"Son las {time_now}")

    elif 'alarma' in rec:
        alarm_time = rec.replace('alarma a las ', '').strip()
        if alarm_time:
            talk(f"Alarma activada para las {alarm_time}")
            threading.Thread(target=set_alarm, args=(alarm_time,), daemon=True).start()
        else:
            talk("Dime la hora para la alarma, por favor.")

    elif rec.startswith('busca') or 'busca' in rec:
        consulta = rec.replace('busca', '').strip()
        if consulta:
            talk(f"Buscando {consulta} en Google...")
            resultado = buscar_google(consulta)
            talk(resultado)
        else:
            talk("¿Qué quieres que busque?")

    elif ('crea una imagen de' in rec) or ('dibuja' in rec) or ('imagina' in rec) or rec.startswith('crea'):
        prompts = rec
        for k in ['crea una imagen de', 'crea una imagen', 'crea', 'dibuja', 'imagina']:
            if k in prompts:
                prompts = prompts.replace(k, '')
        prompt = prompts.strip()
        if prompt == "":
            talk("¿Qué imagen quieres que cree? Describe la escena por favor.")
        else:
            full_prompt = f"{prompt}, ultra detailed, high quality, 4k, masterpiece"
            create_image(full_prompt)

    elif 'saluda' in rec:
        talk("¡Hola! ¿Cómo estás?")

    elif 'chiste' in rec:
        jokes = [
            "¿Por qué los programadores confunden Halloween y Navidad? Porque OCT 31 = DEC 25.",
            "Un bit le dice a otro: nos vemos en el bus."
        ]
        talk(random.choice(jokes))

    else:
        talk("No entiendo el comando. Prueba con 'crea una imagen de ...'")

# ---------------- ESCUCHA POR VOZ ----------------
def wait_for_activation():
    append_chat("EVA: Esperando activación por voz...")
    while voice_active:
        try:
            with sr.Microphone() as source:
                listener.adjust_for_ambient_noise(source, duration=1)
                audio = listener.listen(source, timeout=6, phrase_time_limit=6)
                rec = listener.recognize_google(audio, language='es-ES').lower()

                if name in rec:
                    talk("¿En qué puedo ayudarte?")
                    with sr.Microphone() as source2:
                        listener.adjust_for_ambient_noise(source2, duration=1)
                        audio2 = listener.listen(source2, timeout=8, phrase_time_limit=12)
                        command = listener.recognize_google(audio2, language='es-ES').lower()
                        run_eva(command)

        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            continue
        except Exception as e:
            append_chat("EVA: Error de reconocimiento de voz: " + str(e))
            time.sleep(1)
        time.sleep(0.3)

def start_assistant():
    talk("Hola, soy EVA, tu asistente creativo.")
    threading.Thread(target=wait_for_activation, daemon=True).start()

# ---------------- ENTRADA DE TEXTO ----------------
input_frame = ctk.CTkFrame(window, fg_color="#122C2E", corner_radius=0)
input_frame.pack(padx=12, pady=10, fill="x")

user_input = ctk.CTkEntry(input_frame, placeholder_text="Escribe un comando aquí... (ej: crea una imagen de un gato astronauta)", font=("Segoe UI", 13))
user_input.pack(side="left", fill="x", expand=True, padx=12, pady=12)

def send_text():
    text = user_input.get().strip()
    if text:
        run_eva(text)
        user_input.delete(0, "end")

send_btn = ctk.CTkButton(input_frame, text="Enviar", fg_color=PRIMARY, text_color="black",
                         corner_radius=8, width=120, height=40,
                         command=send_text)
send_btn.pack(side="right", padx=12, pady=8)

user_input.bind("<Return>", lambda event: send_text())

# ---------------- LOOP ----------------
window.mainloop()
