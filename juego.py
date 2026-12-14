# Tres en Raya v1.0 Christian Suarez, Nicolas Rivera y Christopher Barreno
# 27.09.2026
import tkinter as tk
from tkinter import messagebox
import random
import queue
import socket
from pathlib import Path
from PIL import Image, ImageTk

from game_logic import (
    Partida,
    validar_configuracion,
    MIN_TAMANO_BASE,
    MAX_TAMANO_BASE,
    POWERUP_1,
    POWERUP_2,
    POWERUP_3,
    POWERDOWN_1,
    POWERDOWN_2,
    POWERRANDOM_1,
)
from server import Servidor
from client import Cliente


PUERTO = 5050
COLOR_FONDO = "#CCE6F4"
COLOR_TEXTO = "#175676"
COLOR_AZULCLARO = "#4AA3C3"
COLOR_ROJOCLARO = "#D72839"
COLOR_ROJOOSCURO = "#bb3250"
FUENTE_BOTONES = "Gill Sans Ultra Bold"

ETIQUETAS_EFECTO = {
    POWERUP_1: "PU1: Abrir",
    POWERUP_2: "PU2: Borrar",
    POWERUP_3: "PU3: Bloq.Rival",
    POWERDOWN_1: "PD1: +Turno Rival",
    POWERDOWN_2: "PD2: Bloq.Propio",
    POWERRANDOM_1: "RANDOM ?",
}

BASE_DIR = Path(__file__).resolve().parent
CARPETA_IMAGENES = BASE_DIR / "imagenes"
RUTA_IMAGEN = CARPETA_IMAGENES / "Imagen_Portada_Tresenraya.jpg"

RUTAS_FICHAS = {
    "X": CARPETA_IMAGENES / "X_Tres_en_raya.png",
    "O": CARPETA_IMAGENES / "O_Tres_en_raya.png",
}

CARPETA_POWERUPS = CARPETA_IMAGENES / "PowerUps"

RUTAS_POWERUPS = {
    POWERUP_1: CARPETA_POWERUPS / "P1_Tres_en_raya.png",
    POWERUP_2: CARPETA_POWERUPS / "P2_Tres_en_raya.png",
    POWERUP_3: CARPETA_POWERUPS / "P3_Tres_en_raya.png",
    POWERDOWN_1: CARPETA_POWERUPS / "PD1_Tres_en_raya.png",
    POWERDOWN_2: CARPETA_POWERUPS / "PD2_Tres_en_raya.png",
    POWERRANDOM_1: CARPETA_POWERUPS / "PR_Tres_en_raya.png",
}

_imagenes_base = {}
_cache_fotos = {}

window_title = tk.Tk()
window_title.title("Tres en Raya v1.0")
window_title.geometry("860x780")
window_title.configure(bg=COLOR_FONDO)

partida = None
mi_simbolo = None
nombres = {}
servidor = None
cliente = None
celdas_canvas = None
tamano_celda = 64
label_estado = None
label_marcador = None
label_aviso = None
boton_reintentar = None
cola = queue.Queue()

# Configuracion elegida por el usuario: (tamano_base, meta_raya)
config_pendiente = (3, 3)
# Para modo online: guarda la config ingresada localmente antes de conectar
config_local_online = (3, 3)


def _cargar_imagen_base(clave, ruta):
    if clave in _imagenes_base:
        return _imagenes_base[clave]

    ruta_objetivo = ruta
    if not ruta_objetivo.exists() and clave == "portada":
        alternativa = CARPETA_IMAGENES / "Imagen_Portada_Tresenraya.png"
        if alternativa.exists():
            ruta_objetivo = alternativa

    if not ruta_objetivo.exists():
        _imagenes_base[clave] = None
        return None

    with Image.open(ruta_objetivo) as img:
        _imagenes_base[clave] = img.convert("RGBA")
    return _imagenes_base[clave]


def obtener_foto_escalada(clave, ruta, max_ancho, max_alto):
    ancho_seguro = max(1, int(max_ancho))
    alto_seguro = max(1, int(max_alto))
    llave_cache = (clave, ancho_seguro, alto_seguro)

    if llave_cache in _cache_fotos:
        return _cache_fotos[llave_cache]

    base = _cargar_imagen_base(clave, ruta)
    if base is None:
        return None

    copia = base.copy()
    copia.thumbnail((ancho_seguro, alto_seguro), Image.Resampling.LANCZOS)
    foto = ImageTk.PhotoImage(copia)
    _cache_fotos[llave_cache] = foto
    return foto


def limpiar_ventana():
    global celdas_canvas, label_estado, label_marcador, label_aviso, boton_reintentar
    for widget in window_title.winfo_children():
        widget.destroy()
    celdas_canvas = None
    label_estado = None
    label_marcador = None
    label_aviso = None
    boton_reintentar = None


def vaciar_cola():
    while True:
        try:
            cola.get_nowait()
        except queue.Empty:
            break


def mostrar_aviso(texto):
    if label_aviso is not None and label_aviso.winfo_exists():
        label_aviso.config(text=texto)


# Ventana de inicio
def mostrar_inicio():
    limpiar_ventana()

    titulo = tk.Label(
        window_title,
        text="TRES EN RAYA",
        font=(FUENTE_BOTONES, 24),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    titulo.place(relx=0.5, rely=0.11, anchor="center")

    text1 = tk.Label(
        window_title,
        text="Creado por:",
        font=("Arial", 12),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    text1.place(relx=0.5, rely=0.17, anchor="center")

    text2 = tk.Label(
        window_title,
        text="Christian Suarez, Nicolas Rivera y Christopher Barreno",
        font=("Arial", 12),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    text2.place(relx=0.5, rely=0.215, anchor="center")

    foto_portada = obtener_foto_escalada("portada", RUTA_IMAGEN, 480, 320)
    if foto_portada is not None:
        etiqueta_imagen1 = tk.Label(window_title, image=foto_portada, bg=COLOR_FONDO)
        etiqueta_imagen1.image = foto_portada
        etiqueta_imagen1.place(relx=0.5, rely=0.48, anchor="center")

    boton_empezar = tk.Button(
        window_title,
        text="EMPEZAR",
        font=(FUENTE_BOTONES, 20),
        bg="#BA324F",
        fg="#F3F2F2",
        command=select_local_peertopeer,
    )
    boton_empezar.place(relx=0.5, rely=0.81, anchor="center")


# Seleccion modo local o modo peer to peer
def select_local_peertopeer():
    limpiar_ventana()

    boton_local = tk.Button(
        window_title,
        text="MODO LOCAL",
        font=(FUENTE_BOTONES, 20),
        command=lambda: mostrar_configuracion("local"),
        bg=COLOR_AZULCLARO,
    )
    boton_local.place(relx=0.15, rely=0.5)

    boton_peertopeer = tk.Button(
        window_title,
        text="MODO ONLINE",
        font=(FUENTE_BOTONES, 20),
        command=mostrar_lobby_online,
        bg="#4AA3C3",
    )
    boton_peertopeer.place(relx=0.58, rely=0.5)

    boton_volver = tk.Button(
        window_title,
        text="VOLVER",
        font=(FUENTE_BOTONES, 14),
        command=mostrar_inicio,
    )
    boton_volver.place(relx=0.5, rely=0.8, anchor="center")


def mostrar_configuracion(modo):
    global config_pendiente, config_local_online
    limpiar_ventana()

    base_inicial, meta_inicial = (
        config_pendiente if modo == "local" else config_local_online
    )

    titulo = tk.Label(
        window_title,
        text="CONFIGURAR TABLERO",
        font=(FUENTE_BOTONES, 22),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    titulo.place(relx=0.5, rely=0.12, anchor="center")

    ayuda = tk.Label(
        window_title,
        text=(
            f"Tamaño base ({MIN_TAMANO_BASE} a {MAX_TAMANO_BASE}) -> "
            f"Matriz total es (N+2)x(N+2). Ganar con < (N+2) seguidas."
        ),
        font=("Arial", 12),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    ayuda.place(relx=0.5, rely=0.20, anchor="center")

    lbl_n = tk.Label(
        window_title,
        text="Tamaño base inicial (N):",
        font=("Arial", 14),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    lbl_n.place(relx=0.38, rely=0.33, anchor="e")

    entrada_n = tk.Entry(window_title, font=("Arial", 14), width=8)
    entrada_n.insert(0, str(base_inicial))
    entrada_n.place(relx=0.42, rely=0.33, anchor="w")

    lbl_meta = tk.Label(
        window_title,
        text="Fichas seguidas para ganar:",
        font=("Arial", 14),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    lbl_meta.place(relx=0.38, rely=0.43, anchor="e")

    entrada_meta = tk.Entry(window_title, font=("Arial", 14), width=8)
    entrada_meta.insert(0, str(meta_inicial))
    entrada_meta.place(relx=0.42, rely=0.43, anchor="w")

    def confirmar():
        global config_pendiente, config_local_online
        try:
            n_val = int(entrada_n.get().strip())
            meta_val = int(entrada_meta.get().strip())
        except ValueError:
            messagebox.showerror("Entrada inválida", "Ingresa solo números enteros.")
            return

        ok, msg = validar_configuracion(n_val, meta_val)
        if not ok:
            messagebox.showerror("Configuración no válida", msg)
            return

        if modo == "local":
            config_pendiente = (n_val, meta_val)
            iniciar_partida_local()
        else:
            config_local_online = (n_val, meta_val)
            crear_partida_online()

    destino_volver = (
        select_local_peertopeer if modo == "local" else mostrar_lobby_online
    )

    boton_ok = tk.Button(
        window_title,
        text="CONTINUAR",
        font=(FUENTE_BOTONES, 16),
        bg="#BA324F",
        fg="#F3F2F2",
        command=confirmar,
    )
    boton_ok.place(relx=0.5, rely=0.58, anchor="center")

    boton_volver = tk.Button(
        window_title,
        text="VOLVER",
        font=(FUENTE_BOTONES, 14),
        command=destino_volver,
    )
    boton_volver.place(relx=0.5, rely=0.78, anchor="center")


def mostrar_lobby_online():
    global partida, mi_simbolo

    cerrar_conexiones()
    vaciar_cola()
    partida = None
    mi_simbolo = None
    limpiar_ventana()

    titulo = tk.Label(
        window_title,
        text="MODO ONLINE",
        font=(FUENTE_BOTONES, 24),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    titulo.place(relx=0.5, rely=0.18, anchor="center")

    boton_crear = tk.Button(
        window_title,
        text="CREAR PARTIDA",
        font=(FUENTE_BOTONES, 18),
        command=lambda: mostrar_configuracion("host"),
    )
    boton_crear.place(relx=0.5, rely=0.42, anchor="center")

    boton_unirse = tk.Button(
        window_title,
        text="UNIRSE A PARTIDA",
        font=(FUENTE_BOTONES, 18),
        command=unirse_partida_online,
    )
    boton_unirse.place(relx=0.5, rely=0.58, anchor="center")

    boton_volver = tk.Button(
        window_title,
        text="VOLVER",
        font=(FUENTE_BOTONES, 14),
        command=select_local_peertopeer,
    )
    boton_volver.place(relx=0.5, rely=0.78, anchor="center")


def asignar_jugadores():
    jugadores = ["Jugador 1", "Jugador 2"]
    random.shuffle(jugadores)
    return {"X": jugadores[0], "O": jugadores[1]}


def nombre_de(simbolo):
    if mi_simbolo is None:
        return nombres.get(simbolo, simbolo)
    if simbolo == mi_simbolo:
        return "Tú"
    return "El rival"


def iniciar_partida_local():
    global partida, mi_simbolo, nombres

    cerrar_conexiones()
    vaciar_cola()
    n_base, meta = config_pendiente
    partida = Partida(tamano_base=n_base, meta_raya=meta)
    mi_simbolo = None
    nombres = asignar_jugadores()
    mostrar_tablero()


# Pantallas del modo online

def obtener_ip_local():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def crear_partida_online():
    global servidor

    limpiar_ventana()

    titulo = tk.Label(
        window_title,
        text="CREAR PARTIDA",
        font=(FUENTE_BOTONES, 24),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    titulo.place(relx=0.5, rely=0.15, anchor="center")

    ip = obtener_ip_local()
    texto_ip = tk.Label(
        window_title,
        text=f"IP: {ip}    Puerto: {PUERTO}",
        font=("Arial", 16),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    texto_ip.place(relx=0.5, rely=0.3, anchor="center")

    texto_ayuda = tk.Label(
        window_title,
        text="En esta computadora usa 127.0.0.1. En otra, usa la IP del host.",
        font=("Arial", 12),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    texto_ayuda.place(relx=0.5, rely=0.37, anchor="center")

    texto_estado = tk.Label(
        window_title,
        text="Esperando al rival...",
        font=("Arial", 14),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    texto_estado.place(relx=0.5, rely=0.5, anchor="center")

    boton_volver = tk.Button(
        window_title,
        text="VOLVER",
        font=(FUENTE_BOTONES, 14),
        command=volver_al_menu,
    )
    boton_volver.place(relx=0.5, rely=0.75, anchor="center")

    servidor = Servidor()
    servidor.al_conectar = conexion_establecida
    servidor.al_recibir = mensaje_recibido
    servidor.al_desconectar = rival_desconectado

    try:
        servidor.iniciar(PUERTO)
    except OSError:
        servidor = None
        messagebox.showerror("Error", "No se pudo crear la partida. El puerto está ocupado.")
        mostrar_lobby_online()


def unirse_partida_online():
    limpiar_ventana()

    titulo = tk.Label(
        window_title,
        text="UNIRSE A PARTIDA",
        font=(FUENTE_BOTONES, 24),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    titulo.place(relx=0.5, rely=0.15, anchor="center")

    texto_ip = tk.Label(
        window_title,
        text="IP del host:",
        font=("Arial", 14),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    texto_ip.place(relx=0.5, rely=0.3, anchor="center")

    entrada_ip = tk.Entry(window_title, font=("Arial", 16))
    entrada_ip.insert(0, "127.0.0.1")
    entrada_ip.place(relx=0.5, rely=0.38, anchor="center")

    texto_estado = tk.Label(
        window_title,
        text="",
        font=("Arial", 14),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    texto_estado.place(relx=0.5, rely=0.48, anchor="center")

    boton_conectar = tk.Button(
        window_title,
        text="CONECTAR",
        font=(FUENTE_BOTONES, 16),
        command=lambda: conectar_guest(entrada_ip.get(), texto_estado),
    )
    boton_conectar.place(relx=0.5, rely=0.6, anchor="center")

    boton_volver = tk.Button(
        window_title,
        text="VOLVER",
        font=(FUENTE_BOTONES, 14),
        command=volver_al_menu,
    )
    boton_volver.place(relx=0.5, rely=0.78, anchor="center")


def conectar_guest(ip, texto_estado):
    global cliente, partida, mi_simbolo

    if ip == "":
        ip = "127.0.0.1"

    if cliente is not None:
        cliente.cerrar()

    texto_estado.config(text="Conectando...")
    partida = None
    mi_simbolo = None
    cliente = Cliente()
    cliente.al_conectar = conexion_establecida
    cliente.al_recibir = mensaje_recibido
    cliente.al_desconectar = rival_desconectado
    cliente.al_error = error_conexion
    cliente.conectar(ip, PUERTO)


def iniciar_partida_online_host():
    global partida, mi_simbolo

    n_base, meta = config_local_online
    partida = Partida(tamano_base=n_base, meta_raya=meta)
    mi_simbolo = random.choice(["X", "O"])
    simbolo_guest = "O" if mi_simbolo == "X" else "X"

    mostrar_tablero()
    servidor.enviar(
        {
            "tipo": "asignacion",
            "simbolo": simbolo_guest,
            "tamano_base": n_base,
            "meta_raya": meta,
        }
    )


# Callbacks de la conexion
def conexion_establecida():
    cola.put(("conectado", None))


def mensaje_recibido(mensaje):
    cola.put(("mensaje", mensaje))


def rival_desconectado():
    cola.put(("desconectado", None))


def error_conexion(texto):
    cola.put(("error", texto))


# Tablero dinamico y visualizacion de casillas / power-ups
def mostrar_tablero():
    global celdas_canvas, tamano_celda, label_estado, label_marcador, label_aviso, boton_reintentar

    limpiar_ventana()

    frame_top = tk.Frame(window_title, bg=COLOR_FONDO)
    frame_top.pack(fill="x", padx=16, pady=10)

    label_estado = tk.Label(
        frame_top,
        text="",
        font=("Arial", 13, "bold"),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    label_estado.pack(side="left")

    boton_volver = tk.Button(
        frame_top,
        text="VOLVER",
        font=(FUENTE_BOTONES, 11),
        command=volver_al_menu,
    )
    boton_volver.pack(side="right", padx=4)

    boton_reintentar = tk.Button(
        frame_top,
        text="REINTENTAR",
        font=(FUENTE_BOTONES, 11),
        state="disabled",
        command=solicitar_reintentar,
    )
    boton_reintentar.pack(side="right", padx=4)

    label_marcador = tk.Label(
        frame_top,
        text="",
        font=("Arial", 12, "bold"),
        bg=COLOR_FONDO,
        fg=COLOR_TEXTO,
    )
    label_marcador.pack(side="right", padx=12)

    label_aviso = tk.Label(
        window_title,
        text="",
        font=("Arial", 12, "bold"),
        bg=COLOR_FONDO,
        fg="#BA324F",
    )
    label_aviso.pack(pady=(0, 6))

    n_total = partida.tamano_total
    tamano_celda = max(36, min(68, 520 // n_total))

    frame_tablero = tk.Frame(window_title, bg=COLOR_FONDO)
    frame_tablero.pack(expand=True)

    celdas_canvas = [
        [None for _ in range(n_total)]
        for _ in range(n_total)
    ]

    for fila in range(n_total):
        for col in range(n_total):
            cv = tk.Canvas(
                frame_tablero,
                width=tamano_celda,
                height=tamano_celda,
                highlightthickness=1,
                highlightbackground="#cce6f4",
                bg=COLOR_FONDO,
                bd=0,
            )
            cv.grid(row=fila, column=col, padx=1, pady=1)
            cv.bind("<Button-1>", lambda e, r=fila, c=col: click_casilla(r, c, "izq"))
            cv.bind("<Button-3>", lambda e, r=fila, c=col: click_casilla(r, c, "der"))
            cv.bind("<Enter>", lambda e, r=fila, c=col: hover_casilla(r, c, True))
            cv.bind("<Leave>", lambda e, r=fila, c=col: hover_casilla(r, c, False))
            celdas_canvas[fila][col] = cv

    actualizar_tablero()


def hover_casilla(fila, col, entrando):
    if partida is None or celdas_canvas is None:
        return
    if partida.efecto_pendiente is None:
        return
    if partida.efecto_pendiente["tipo"] != POWERUP_1:
        return
    if not _control_local_activo():
        return
    if partida.desbloqueadas[fila][col]:
        return

    dibujar_casilla(fila, col, preview_hover=entrando)


def _control_local_activo():
    if mi_simbolo is None:
        return True
    if partida.efecto_pendiente is not None:
        return partida.efecto_pendiente["jugador"] == mi_simbolo
    return partida.turno == mi_simbolo


def dibujar_casilla(fila, col, preview_hover=False):
    cv = celdas_canvas[fila][col]
    cv.delete("all")
    cv.img_ref = None
    w = tamano_celda

    desbloqueada = partida.desbloqueadas[fila][col]
    ficha = partida.tablero[fila][col]

    # Casilla bloqueada/oculta: no se muestra salvo hover al activar Power-Up 1
    if not desbloqueada:
        if preview_hover and partida.puede_elegir_efecto(fila, col):
            cv.configure(bg="#7EC8E3", cursor="hand2")
            cv.create_text(
                w // 2,
                w // 2,
                text="ABRIR",
                font=("Arial", max(8, w // 6), "bold"),
                fill="#10375C",
            )
        else:
            cv.configure(bg=COLOR_FONDO, cursor="")
        return

    # Determinar si esta casilla esta restringida para el jugador actual en pantalla
    jugador_vista = mi_simbolo if mi_simbolo is not None else partida.turno
    restringida_vista = partida.casilla_restringida_para(fila, col, jugador_vista)

    if restringida_vista and ficha is None:
        # Negra para quien no puede usarla
        cv.configure(bg="#404040", cursor="arrow")
        cv.create_text(
            w // 2,
            w // 2,
            text="X",
            font=("Arial", max(10, w // 3), "bold"),
            fill="#555555",
        )
        return

    # Casilla desbloqueada y no restringida para el jugador actual
    cv.configure(bg="#282828", cursor="cross")

    # Si el otro jugador la tiene bloqueada, se dibuja gris con rayas para quien si puede usarla
    rival_vista = partida.rival_de(jugador_vista)
    if partida.casilla_restringida_para(fila, col, rival_vista) and ficha is None:
        cv.configure(bg="#B0BEC5")
        paso = 8
        for offset in range(-w, w * 2, paso):
            cv.create_line(
                offset,
                0,
                offset + w,
                w,
                fill="#607D8B",
                width=2,
            )

    # Mostrar power-up en la casilla si hay uno y no hay ficha encima
    pu = partida.powerup_en_tablero
    if ficha is None and pu is not None and pu["fila"] == fila and pu["col"] == col:
        tipo_pu = pu["tipo"]
        ruta_pu = RUTAS_POWERUPS.get(tipo_pu)
        foto_pu = (
            obtener_foto_escalada(tipo_pu, ruta_pu, int(w * 0.72), int(w * 0.72))
            if ruta_pu is not None
            else None
        )
        if foto_pu is not None:
            cv.img_ref = foto_pu
            cv.create_image(w // 2, w // 2, image=foto_pu, anchor="center")
        else:
            texto_pu = ETIQUETAS_EFECTO.get(tipo_pu, "PU")
            cv.create_text(
                w // 2,
                w // 2,
                text=texto_pu,
                font=("Arial", max(7, w // 7), "bold"),
                fill="#FFF59D",
            )

    # Mostrar ficha X u O
    if ficha is not None:
        ruta_ficha = RUTAS_FICHAS.get(ficha)
        foto_ficha = (
            obtener_foto_escalada(f"ficha_{ficha}", ruta_ficha, int(w * 0.74), int(w * 0.74))
            if ruta_ficha is not None
            else None
        )
        if foto_ficha is not None:
            cv.img_ref = foto_ficha
            cv.create_image(w // 2, w // 2, image=foto_ficha, anchor="center")
        else:
            color_ficha = "#FFFFFF" if ficha == "X" else COLOR_ROJOCLARO
            cv.create_text(
                w // 2,
                w // 2,
                text=ficha,
                font=("Arial", max(12, w // 2), "bold"),
                fill=color_ficha,
            )


def texto_estado():
    if partida.ganador is not None:
        if mi_simbolo is None:
            return f"{nombre_de(partida.ganador)} ({partida.ganador}) ha ganado"
        if partida.ganador == mi_simbolo:
            return f"Has ganado ({partida.ganador})"
        return f"El rival ha ganado ({partida.ganador})"

    if partida.empate:
        return "¡Empate! No quedan más movimientos válidos"

    if partida.efecto_pendiente is not None:
        ef = partida.efecto_pendiente["tipo"]
        quien = nombre_de(partida.efecto_pendiente["jugador"])
        mensajes = {
            POWERUP_1: f"{quien}: pasa el cursor sobre una casilla oculta y haz clic para abrirla",
            POWERUP_2: f"{quien}: haz clic (izq. o der.) sobre una ficha del rival para borrarla",
            POWERUP_3: f"{quien}: elige una casilla libre para bloquear al rival",
            POWERDOWN_2: f"{quien}: elige una casilla libre que NO podrás usar",
        }
        return mensajes.get(ef, "Selecciona una casilla...")

    if mi_simbolo is None:
        return f"Turno de {nombre_de(partida.turno)} ({partida.turno}) | Meta: {partida.meta_raya}"
    if partida.turno == mi_simbolo:
        return f"Tu turno ({mi_simbolo}) | Meta: {partida.meta_raya}"
    return f"Turno del rival ({partida.turno}) | Meta: {partida.meta_raya}"


def actualizar_tablero():
    if celdas_canvas is None or partida is None:
        return

    for fila in range(partida.tamano_total):
        for col in range(partida.tamano_total):
            dibujar_casilla(fila, col, preview_hover=False)

    if label_estado is not None:
        label_estado.config(text=texto_estado())

    if label_marcador is not None:
        label_marcador.config(
            text=f"Victorias -> X: {partida.victorias['X']} | O: {partida.victorias['O']}"
        )

    if boton_reintentar is not None:
        if partida.terminada() and (mi_simbolo is None or servidor is not None):
            boton_reintentar.config(state="normal")
        elif partida.terminada() and cliente is not None:
            # Permite solicitar o esperar reinicio; habilitado para solicitar al host
            boton_reintentar.config(state="normal")
        else:
            boton_reintentar.config(state="disabled")


def click_casilla(fila, col, boton_mouse="izq"):
    if partida is None:
        return
    if not _control_local_activo():
        return

    # 1) Si hay un efecto pendiente de seleccionar casilla
    if partida.efecto_pendiente is not None:
        if partida.efecto_pendiente["tipo"] == POWERUP_2 and boton_mouse not in ("izq", "der"):
            return
        if partida.resolver_efecto_pendiente(fila, col):
            mostrar_aviso("")
            actualizar_tablero()
            if servidor is not None:
                servidor.enviar(
                    {
                        "tipo": "resolver_efecto",
                        "fila": fila,
                        "col": col,
                        "powerup_spawn": partida.powerup_en_tablero,
                    }
                )
            elif cliente is not None:
                cliente.enviar(
                    {
                        "tipo": "resolver_efecto",
                        "fila": fila,
                        "col": col,
                    }
                )
        else:
            mostrar_aviso("No puedes presionar ahí")
        return

    # 2) Si es una jugada normal
    if partida.terminada():
        return

    jugador_vista = mi_simbolo if mi_simbolo is not None else partida.turno
    if partida.desbloqueadas[fila][col] and partida.casilla_restringida_para(fila, col, jugador_vista):
        mostrar_aviso("No puedes presionar ahí")
        return

    # Precalcular efecto random si es host o local para sincronizar online
    efecto_random_elegido = None
    if (
        partida.powerup_en_tablero is not None
        and partida.powerup_en_tablero["fila"] == fila
        and partida.powerup_en_tablero["col"] == col
        and partida.powerup_en_tablero["tipo"] == POWERRANDOM_1
        and cliente is None
    ):
        efecto_random_elegido = partida.elegir_random_efecto(partida.turno)

    if partida.aplicar_jugada(fila, col, efecto_forzado=efecto_random_elegido):
        mostrar_aviso("")
        actualizar_tablero()
        if servidor is not None:
            servidor.enviar(
                {
                    "tipo": "jugada",
                    "fila": fila,
                    "col": col,
                    "efecto_random": efecto_random_elegido,
                    "powerup_spawn": partida.powerup_en_tablero,
                }
            )
        elif cliente is not None:
            cliente.enviar(
                {
                    "tipo": "jugada",
                    "fila": fila,
                    "col": col,
                }
            )
    else:
        mostrar_aviso("No puedes presionar ahí")


def solicitar_reintentar():
    if partida is None or not partida.terminada():
        return

    if servidor is not None:
        siguiente = "O" if partida.turno == "X" else "X"
        partida.reiniciar_ronda(empieza=siguiente)
        mostrar_aviso("")
        actualizar_tablero()
        servidor.enviar({"tipo": "reiniciar", "empieza": siguiente})
    elif cliente is not None:
        cliente.enviar({"tipo": "solicitar_reinicio"})
    else:
        siguiente = "O" if partida.turno == "X" else "X"
        partida.reiniciar_ronda(empieza=siguiente)
        mostrar_aviso("")
        actualizar_tablero()


# Mensajes que llegan por la red
def procesar_mensaje(mensaje):
    global mi_simbolo, partida, config_local_online

    if servidor is None and cliente is None:
        return

    tipo = mensaje.get("tipo")

    if tipo == "asignacion":
        if mi_simbolo is None:
            simbolo = mensaje.get("simbolo")
            n_base = mensaje.get("tamano_base", config_local_online[0])
            meta = mensaje.get("meta_raya", config_local_online[1])
            ok, _ = validar_configuracion(n_base, meta)
            if ok and simbolo in ("X", "O"):
                config_local_online = (n_base, meta)
                partida = Partida(tamano_base=n_base, meta_raya=meta)
                mi_simbolo = simbolo
                mostrar_tablero()
        return

    if partida is None:
        return

    if tipo == "jugada":
        fila = mensaje.get("fila")
        col = mensaje.get("col")
        efecto_random = mensaje.get("efecto_random")
        spawn_sync = mensaje.get("powerup_spawn") if servidor is None else None

        if isinstance(fila, int) and isinstance(col, int):
            if partida.aplicar_jugada(
                fila,
                col,
                efecto_forzado=efecto_random,
                spawn_forzado=spawn_sync,
            ):
                if servidor is not None and partida.powerup_en_tablero is not None:
                    servidor.enviar(
                        {"tipo": "sync_spawn", "powerup_spawn": partida.powerup_en_tablero}
                    )
                actualizar_tablero()
        return

    if tipo == "resolver_efecto":
        fila = mensaje.get("fila")
        col = mensaje.get("col")
        spawn_sync = mensaje.get("powerup_spawn") if servidor is None else None

        if isinstance(fila, int) and isinstance(col, int):
            if partida.resolver_efecto_pendiente(fila, col, spawn_forzado=spawn_sync):
                if servidor is not None and partida.powerup_en_tablero is not None:
                    servidor.enviar(
                        {"tipo": "sync_spawn", "powerup_spawn": partida.powerup_en_tablero}
                    )
                actualizar_tablero()
        return

    if tipo == "sync_spawn":
        if servidor is None:
            partida.powerup_en_tablero = mensaje.get("powerup_spawn")
            actualizar_tablero()
        return

    if tipo == "solicitar_reinicio":
        if servidor is not None and partida.terminada():
            solicitar_reintentar()
        return

    if tipo == "reiniciar":
        empieza = mensaje.get("empieza", "X")
        partida.reiniciar_ronda(empieza=empieza)
        mostrar_aviso("")
        actualizar_tablero()


def procesar_cola():
    try:
        while True:
            evento, dato = cola.get_nowait()

            if evento == "conectado":
                if servidor is not None and servidor.activo and partida is None:
                    iniciar_partida_online_host()

            elif evento == "mensaje":
                procesar_mensaje(dato)

            elif evento == "desconectado":
                if partida is not None or cliente is not None:
                    if partida is not None and not partida.terminada():
                        messagebox.showwarning("Desconexión", "El rival se desconectó")
                    volver_al_menu()

            elif evento == "error":
                if partida is None and (servidor is not None or cliente is not None):
                    messagebox.showerror("Error", dato)
                    mostrar_lobby_online()

    except queue.Empty:
        pass

    window_title.after(100, procesar_cola)


def cerrar_conexiones():
    global servidor, cliente

    if servidor is not None:
        servidor.cerrar()
        servidor = None
    if cliente is not None:
        cliente.cerrar()
        cliente = None


def volver_al_menu():
    global partida, mi_simbolo, nombres

    cerrar_conexiones()
    vaciar_cola()
    partida = None
    mi_simbolo = None
    nombres = {}
    select_local_peertopeer()


def cerrar_todo():
    cerrar_conexiones()
    window_title.destroy()


if __name__ == "__main__":
    mostrar_inicio()
    window_title.protocol("WM_DELETE_WINDOW", cerrar_todo)
    window_title.after(100, procesar_cola)
    window_title.mainloop()