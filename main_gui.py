import smtplib
import csv
import time
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configuración del servidor SMTP
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

# Variables globales
archivo_csv = ""
archivo_html = ""
cancelar_envio = False  # Control de cancelación
hilo_envio = None  # Guardar el hilo de envío


def enviar_email(destinatario, nombre, contenido_html, subject):
    """Envía un email personalizado a un destinatario."""
    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)

        msg = MIMEMultipart()
        msg["From"] = f"Equipo Comercial | LowCargo <{EMAIL_SENDER}>"
        msg["To"] = destinatario
        msg["Subject"] = subject  # Usar el título ingresado por el usuario

        contenido = contenido_html.format(nombre=nombre)
        msg.attach(MIMEText(contenido, "html"))

        server.sendmail(EMAIL_SENDER, destinatario, msg.as_string())
        server.quit()
        print(f"✅ Correo enviado a {nombre} ({destinatario})")
    except smtplib.SMTPAuthenticationError:
        messagebox.showerror("Error", "❌ Error de autenticación. Verifica las credenciales.")
    except smtplib.SMTPException as e:
        messagebox.showerror("Error", f"❌ Error SMTP: {e}")
    except Exception as e:
        messagebox.showerror("Error", f"❌ Error inesperado: {e}")


def cargar_contactos():
    """Carga los contactos desde el archivo CSV seleccionado."""
    global archivo_csv
    if not archivo_csv:
        return []
    contactos = []
    try:
        with open(archivo_csv, newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            if "email" not in reader.fieldnames or "nombre" not in reader.fieldnames:
                messagebox.showerror("Error", "El CSV debe contener las columnas 'email' y 'nombre'.")
                return []
            for row in reader:
                contactos.append(row)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo leer el archivo CSV: {e}")
        return []
    return contactos


def enviar_emails_masivo():
    """Función que ejecuta el envío de emails en un hilo secundario."""
    global cancelar_envio
    cancelar_envio = False  # Resetear la variable de cancelación

    contactos = cargar_contactos()
    if not contactos:
        messagebox.showwarning("Advertencia", "No se ha seleccionado un archivo CSV válido.")
        return

    if not archivo_html:
        messagebox.showwarning("Advertencia", "No se ha seleccionado una plantilla HTML.")
        return

    subject = entry_subject.get()  # Obtener el título del correo desde el campo de texto
    if not subject:
        subject = "Reduce costos en tus envíos internacionales con LowCargo 🚛📦"  # Título por defecto

    with open(archivo_html, "r", encoding="utf-8") as file:
        plantilla = file.read()

    progress_bar["maximum"] = len(contactos)
    progress_bar["value"] = 0

    for i, contacto in enumerate(contactos):
        if cancelar_envio:
            messagebox.showinfo("Cancelado", "El envío de correos ha sido cancelado.")
            progress_bar["value"] = 0
            return

        enviar_email(contacto["email"], contacto["nombre"], plantilla, subject)  # Pasar el título
        progress_bar["value"] = i + 1
        root.update_idletasks()

        # Esperar 5 segundos entre cada envío sin bloquear la interfaz
        for _ in range(10):  # 10 iteraciones de 0.5s = 5 segundos
            if cancelar_envio:
                messagebox.showinfo("Cancelado", "El envío de correos ha sido cancelado.")
                progress_bar["value"] = 0
                return
            time.sleep(0.5)  # Pequeñas pausas para mantener la UI activa

    messagebox.showinfo("Éxito", "Todos los correos fueron enviados exitosamente!")
    progress_bar["value"] = 0


def iniciar_envio():
    """Inicia el envío de emails en un nuevo hilo."""
    global hilo_envio
    hilo_envio = threading.Thread(target=enviar_emails_masivo, daemon=True)
    hilo_envio.start()


def cancelar_envio_emails():
    """Detiene el envío de emails."""
    global cancelar_envio
    cancelar_envio = True


def seleccionar_archivo_csv():
    """Abre un diálogo para seleccionar un archivo CSV."""
    global archivo_csv
    archivo_csv = filedialog.askopenfilename(title="Seleccionar archivo CSV", filetypes=[("Archivos CSV", "*.csv")])
    label_csv["text"] = archivo_csv if archivo_csv else "No seleccionado"


def seleccionar_archivo_html():
    """Abre un diálogo para seleccionar una plantilla HTML."""
    global archivo_html
    archivo_html = filedialog.askopenfilename(title="Seleccionar plantilla HTML", filetypes=[("Archivos HTML", "*.html")])
    label_html["text"] = archivo_html if archivo_html else "No seleccionado"


# Crear interfaz gráfica
root = tk.Tk()
root.title("Envío de Correos LowCargo")
root.geometry("450x400")
root.resizable(False, False)
root.configure(bg="#ADD8E6")

frame = ttk.Frame(root, padding=20)
frame.pack(fill="both", expand=True)

# Etiqueta y campo para el título del correo
ttk.Label(frame, text="Título del correo:").pack(anchor="w", pady=5)
entry_subject = ttk.Entry(frame, width=40)  # Campo de texto para el título
entry_subject.pack(fill="x", pady=5)

# Botón para cargar la plantilla HTML
ttk.Label(frame, text="Plantilla de correo:").pack(anchor="w")
btn_html = ttk.Button(frame, text="Cargar Plantilla", command=seleccionar_archivo_html)
btn_html.pack(fill="x", pady=5)
label_html = ttk.Label(frame, text="No seleccionado", foreground="gray")
label_html.pack(anchor="w")

# Botón para cargar el archivo CSV
ttk.Label(frame, text="Seleccionar archivo CSV:").pack(anchor="w", pady=10)
btn_csv = ttk.Button(frame, text="Cargar Contactos", command=seleccionar_archivo_csv)
btn_csv.pack(fill="x", pady=5)
label_csv = ttk.Label(frame, text="No seleccionado", foreground="gray")
label_csv.pack(anchor="w")

# Botones para iniciar y cancelar el envío
btn_enviar = ttk.Button(frame, text="Enviar Correos", command=iniciar_envio)
btn_enviar.pack(fill="x", pady=10)

btn_cancelar = ttk.Button(frame, text="Cancelar Envío", command=cancelar_envio_emails)
btn_cancelar.pack(fill="x", pady=10)

# Barra de progreso
style = ttk.Style()
style.configure("TProgressbar", thickness=20, maximum=100, minimum=0, background="red")

progress_bar = ttk.Progressbar(frame, length=200, mode="determinate", style="TProgressbar")
progress_bar.pack(fill="x", pady=10)

root.mainloop()