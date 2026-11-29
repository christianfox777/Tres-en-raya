#Tres en Raya v1.0 Christian Suarez, Nicolas Rivera y Christopher Barreno
#27.09.2026
import tkinter as tk
from tkinter import messagebox
import random
import queue
import socket

from game_logic import Partida
from server import Servidor
from client import Cliente


PUERTO = 5050
COLOR_FONDO = "#CCE6F4"
COLOR_TEXTO = "#175676"
FUENTE_BOTONES = "Gill Sans Ultra Bold"

window_title = tk.Tk()
window_title.title("Tres en Raya v.1.0")
window_title.geometry("800x700")
window_title.configure(bg = COLOR_FONDO)

partida = None
mi_simbolo = None
nombres = {}
servidor = None
cliente = None
botones = None
label_estado = None
cola = queue.Queue()


def limpiar_ventana():
    global botones, label_estado
    for widget in window_title.winfo_children():
        widget.destroy()
    botones = None
    label_estado = None


def vaciar_cola():
    while True:
        try:
            cola.get_nowait()
        except queue.Empty:
            break


#Ventana de inicio
def mostrar_inicio():
    limpiar_ventana()

    titulo = tk.Label(window_title, text = "TRES EN RAYA",
                      font = (FUENTE_BOTONES, 24),
                      bg = COLOR_FONDO, fg = COLOR_TEXTO)
    titulo.place(relx = 0.5, rely = 0.12, anchor = "center")

    text1 = tk.Label(window_title, text = "Creado por:", font = ("Arial", 12),
                     bg = COLOR_FONDO, fg = COLOR_TEXTO)
    text1.place(relx = 0.5, rely = 0.18, anchor = "center")

    text2 = tk.Label(window_title, text = "Christian Suarez, Nicolas Rivera y Christopher Barreno",
                     font = ("Arial", 12), bg = COLOR_FONDO, fg = COLOR_TEXTO)
    text2.place(relx = 0.5, rely = 0.228, anchor = "center")

    boton_empezar = tk.Button(window_title, text = "EMPEZAR",
                              font = (FUENTE_BOTONES, 20),
                              bg = "#BA324F", fg = "#F3F2F2",
                              command = select_local_peertopeer)
    boton_empezar.place(relx = 0.5, rely = 0.8, anchor = "center")


#Seleccion modo local o modo peer to peer
def select_local_peertopeer():
    limpiar_ventana()

    boton_local = tk.Button(window_title,
                            text = "MODO LOCAL",
                            font = (FUENTE_BOTONES, 20),
                            command = iniciar_partida_local)
    boton_local.place(relx = 0.15, rely = 0.5)

    boton_peertopeer = tk.Button(window_title,
                                 text = "MODO ONLINE",
                                 font = (FUENTE_BOTONES, 20),
                                 command = mostrar_lobby_online)
    boton_peertopeer.place(relx = 0.58, rely = 0.5)

    boton_volver = tk.Button(window_title, text = "VOLVER",
                             font = (FUENTE_BOTONES, 14),
                             command = mostrar_inicio)
    boton_volver.place(relx = 0.5, rely = 0.8, anchor = "center")


#Player selection
def asignar_jugadores():
    jugadores = ["Jugador 1", "Jugador 2"]
    random.shuffle(jugadores)
    return {"X": jugadores[0], "O": jugadores[1]}


def nombre_de(simbolo):
    if mi_simbolo is None:
        return nombres[simbolo]
    if simbolo == mi_simbolo:
        return "Tú"
    return "El rival"


def iniciar_partida_local():
    global partida, mi_simbolo, nombres

    cerrar_conexiones()
    vaciar_cola()
    partida = Partida()
    mi_simbolo = None
    nombres = asignar_jugadores()
    mostrar_tablero()


#Pantallas del modo online
def mostrar_lobby_online():
    global partida, mi_simbolo

    cerrar_conexiones()
    vaciar_cola()
    partida = None
    mi_simbolo = None
    limpiar_ventana()

    titulo = tk.Label(window_title, text = "MODO ONLINE",
                      font = (FUENTE_BOTONES, 24),
                      bg = COLOR_FONDO, fg = COLOR_TEXTO)
    titulo.place(relx = 0.5, rely = 0.2, anchor = "center")

    boton_crear = tk.Button(window_title, text = "CREAR PARTIDA",
                            font = (FUENTE_BOTONES, 18),
                            command = crear_partida_online)
    boton_crear.place(relx = 0.5, rely = 0.45, anchor = "center")

    boton_unirse = tk.Button(window_title, text = "UNIRSE A PARTIDA",
                             font = (FUENTE_BOTONES, 18),
                             command = unirse_partida_online)
    boton_unirse.place(relx = 0.5, rely = 0.6, anchor = "center")

    boton_volver = tk.Button(window_title, text = "VOLVER",
                             font = (FUENTE_BOTONES, 14),
                             command = volver_al_menu)
    boton_volver.place(relx = 0.5, rely = 0.8, anchor = "center")


def obtener_ip_local():
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


def crear_partida_online():
    global servidor

    limpiar_ventana()

    titulo = tk.Label(window_title, text = "CREAR PARTIDA",
                      font = (FUENTE_BOTONES, 24),
                      bg = COLOR_FONDO, fg = COLOR_TEXTO)
    titulo.place(relx = 0.5, rely = 0.15, anchor = "center")

    ip = obtener_ip_local()
    texto_ip = tk.Label(window_title, text = f"IP: {ip}    Puerto: {PUERTO}",
                        font = ("Arial", 16), bg = COLOR_FONDO, fg = COLOR_TEXTO)
    texto_ip.place(relx = 0.5, rely = 0.3, anchor = "center")

    texto_ayuda = tk.Label(window_title,
                           text = "En esta computadora usa 127.0.0.1. En otra, usa la IP de tu Mac.",
                           font = ("Arial", 12), bg = COLOR_FONDO, fg = COLOR_TEXTO)
    texto_ayuda.place(relx = 0.5, rely = 0.37, anchor = "center")

    texto_estado = tk.Label(window_title, text = "Esperando al rival...",
                            font = ("Arial", 14), bg = COLOR_FONDO, fg = COLOR_TEXTO)
    texto_estado.place(relx = 0.5, rely = 0.5, anchor = "center")

    boton_volver = tk.Button(window_title, text = "VOLVER",
                             font = (FUENTE_BOTONES, 14),
                             command = volver_al_menu)
    boton_volver.place(relx = 0.5, rely = 0.75, anchor = "center")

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

    titulo = tk.Label(window_title, text = "UNIRSE A PARTIDA",
                      font = (FUENTE_BOTONES, 24),
                      bg = COLOR_FONDO, fg = COLOR_TEXTO)
    titulo.place(relx = 0.5, rely = 0.15, anchor = "center")

    texto_ip = tk.Label(window_title, text = "IP del host:",
                        font = ("Arial", 14), bg = COLOR_FONDO, fg = COLOR_TEXTO)
    texto_ip.place(relx = 0.5, rely = 0.3, anchor = "center")

    entrada_ip = tk.Entry(window_title, font = ("Arial", 16))
    entrada_ip.insert(0, "127.0.0.1")
    entrada_ip.place(relx = 0.5, rely = 0.38, anchor = "center")

    texto_estado = tk.Label(window_title, text = "",
                            font = ("Arial", 14), bg = COLOR_FONDO, fg = COLOR_TEXTO)
    texto_estado.place(relx = 0.5, rely = 0.48, anchor = "center")

    boton_conectar = tk.Button(window_title, text = "CONECTAR",
                               font = (FUENTE_BOTONES, 16),
                               command = lambda: conectar_guest(entrada_ip.get(), texto_estado))
    boton_conectar.place(relx = 0.5, rely = 0.6, anchor = "center")

    boton_volver = tk.Button(window_title, text = "VOLVER",
                             font = (FUENTE_BOTONES, 14),
                             command = volver_al_menu)
    boton_volver.place(relx = 0.5, rely = 0.78, anchor = "center")


def conectar_guest(ip, texto_estado):
    global cliente, partida, mi_simbolo

    if ip == "":
        ip = "127.0.0.1"

    if cliente is not None:
        cliente.cerrar()

    texto_estado.config(text = "Conectando...")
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

    partida = Partida()
    mi_simbolo = random.choice(["X", "O"])

    if mi_simbolo == "X":
        simbolo_guest = "O"
    else:
        simbolo_guest = "X"

    mostrar_tablero()
    servidor.enviar({"tipo": "asignacion", "simbolo": simbolo_guest})


#Callbacks de la conexion
def conexion_establecida():
    cola.put(("conectado", None))


def mensaje_recibido(mensaje):
    cola.put(("mensaje", mensaje))


def rival_desconectado():
    cola.put(("desconectado", None))


def error_conexion(texto):
    cola.put(("error", texto))


#Tablero
def mostrar_tablero():
    global botones, label_estado

    limpiar_ventana()

    frame_estado = tk.Frame(window_title, width = 400, height = 200)
    frame_estado.pack(fill = "x")

    if mi_simbolo is None:
        texto_inicial = f"{nombre_de('X')} es X y empieza | {nombre_de('O')} es O"
    else:
        texto_inicial = f"Eres {mi_simbolo}. Empieza X"

    label_estado = tk.Label(frame_estado, text = texto_inicial)
    label_estado.place(relx = 0.5, rely = 0.12, anchor = "center")

    boton_volver = tk.Button(frame_estado, text = "VOLVER",
                             font = (FUENTE_BOTONES, 14),
                             command = volver_al_menu)
    boton_volver.place(relx = 0.9, rely = 0.12, anchor = "center")

    frame_tablero = tk.Frame(window_title, width = 400, height = 400)
    frame_tablero.pack(fill = "x")

    botones = [
        [None, None, None],
        [None, None, None],
        [None, None, None]
    ]

    for fila in range(3):
        for columna in range(3):
            boton = tk.Button(frame_tablero,
                              text = "",
                              width = 20,
                              height = 10,
                              cursor = "cross",
                              command = lambda r = fila, c = columna: jugar(r, c))
            boton.grid(row = fila, column = columna)
            botones[fila][columna] = boton

    actualizar_tablero()


def estado_boton():
    if partida.terminada() == True:
        return "disabled"
    if mi_simbolo is not None and partida.turno != mi_simbolo:
        return "disabled"
    return "normal"


def tablero_vacio():
    for fila in range(3):
        for columna in range(3):
            if partida.tablero[fila][columna] is not None:
                return False
    return True


def texto_estado():
    if partida.ganador is not None:
        if mi_simbolo is None:
            return f"{nombre_de(partida.ganador)} ({partida.ganador}) ha ganado"
        if partida.ganador == mi_simbolo:
            return f"Has ganado ({partida.ganador})"
        return f"El rival ha ganado ({partida.ganador})"

    if tablero_vacio() == True:
        if mi_simbolo is None:
            return f"{nombre_de('X')} es X y empieza | {nombre_de('O')} es O"
        return f"Eres {mi_simbolo}. Empieza X"

    return "No hay ganadores"


def actualizar_tablero():
    if botones is None or partida is None:
        return

    for fila in range(3):
        for columna in range(3):
            valor = partida.tablero[fila][columna]
            if valor is None:
                botones[fila][columna].config(text = "", state = estado_boton())
            else:
                botones[fila][columna].config(text = valor, state = estado_boton())

    if label_estado is not None:
        label_estado.config(text = texto_estado())


def jugar(fila, columna):
    if partida is None:
        return
    if mi_simbolo is not None and partida.turno != mi_simbolo:
        return
    if partida.aplicar_jugada(fila, columna) == False:
        return

    actualizar_tablero()

    if servidor is not None:
        servidor.enviar({"tipo": "jugada", "fila": fila, "columna": columna})
    elif cliente is not None:
        cliente.enviar({"tipo": "jugada", "fila": fila, "columna": columna})


#Mensajes que llegan por la red
def procesar_mensaje(mensaje):
    global mi_simbolo, partida

    if servidor is None and cliente is None:
        return

    tipo = mensaje.get("tipo")

    if tipo == "asignacion":
        if mi_simbolo is None:
            simbolo = mensaje.get("simbolo")
            if simbolo == "X" or simbolo == "O":
                partida = Partida()
                mi_simbolo = simbolo
                mostrar_tablero()
        return

    if partida is None:
        return

    if tipo == "jugada":
        if mi_simbolo is not None and partida.turno == mi_simbolo:
            return

        fila = mensaje.get("fila")
        columna = mensaje.get("columna")

        if isinstance(fila, int) and isinstance(columna, int):
            if partida.aplicar_jugada(fila, columna) == True:
                actualizar_tablero()


def procesar_cola():
    try:
        while True:
            evento, dato = cola.get_nowait()

            if evento == "conectado":
                if servidor is not None and servidor.activo == True and partida is None:
                    iniciar_partida_online_host()

            elif evento == "mensaje":
                procesar_mensaje(dato)

            elif evento == "desconectado":
                if partida is not None or cliente is not None:
                    if partida is not None and partida.terminada() == False:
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
