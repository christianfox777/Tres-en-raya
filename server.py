#Conexion del host para el modo online
import socket
import json
import threading


class Servidor:

    def __init__(self):
        self.socket_servidor = None
        self.conexion = None
        self.archivo = None
        self.activo = False
        self.cerrando = False
        self.al_conectar = None
        self.al_recibir = None
        self.al_desconectar = None

    def iniciar(self, puerto):
        self.socket_servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket_servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.socket_servidor.bind(("", puerto))
            self.socket_servidor.listen(1)
        except OSError:
            self.socket_servidor.close()
            self.socket_servidor = None
            raise
        self.activo = True
        hilo = threading.Thread(target = self.esperar_guest)
        hilo.daemon = True
        hilo.start()

    def esperar_guest(self):
        socket_actual = self.socket_servidor
        if socket_actual is None:
            return
        try:
            self.conexion, direccion = socket_actual.accept()
        except OSError:
            return
        self.archivo = self.conexion.makefile("r", encoding = "utf-8")
        if self.al_conectar is not None:
            self.al_conectar()
        self.leer_mensajes()

    def leer_mensajes(self):
        while self.activo == True:
            try:
                linea = self.archivo.readline()
            except (OSError, ValueError):
                break
            if linea == "":
                break
            try:
                mensaje = json.loads(linea)
            except ValueError:
                continue
            if self.al_recibir is not None:
                self.al_recibir(mensaje)

        self.activo = False
        if self.cerrando == False and self.al_desconectar is not None:
            self.al_desconectar()

    def enviar(self, mensaje):
        if self.activo == False or self.conexion is None:
            return
        texto = json.dumps(mensaje) + "\n"
        try:
            self.conexion.sendall(texto.encode("utf-8"))
        except OSError:
            self.activo = False

    def cerrar(self):
        self.cerrando = True
        self.activo = False
        if self.conexion is not None:
            try:
                self.conexion.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self.conexion.close()
            except OSError:
                pass
            self.conexion = None
        if self.socket_servidor is not None:
            try:
                self.socket_servidor.close()
            except OSError:
                pass
            self.socket_servidor = None
