#Conexion del guest para el modo online
import socket
import json
import threading


class Cliente:

    def __init__(self):
        self.conexion = None
        self.archivo = None
        self.activo = False
        self.cerrando = False
        self.al_conectar = None
        self.al_recibir = None
        self.al_desconectar = None
        self.al_error = None

    def conectar(self, ip, puerto):
        hilo = threading.Thread(target = self.conectar_hilo, args = (ip, puerto))
        hilo.daemon = True
        hilo.start()

    def conectar_hilo(self, ip, puerto):
        try:
            self.conexion = socket.create_connection((ip, puerto), timeout = 5)
        except OSError:
            if self.al_error is not None:
                self.al_error("No se pudo conectar con el host")
            return

        if self.cerrando == True:
            self.conexion.close()
            return

        self.conexion.settimeout(None)
        self.archivo = self.conexion.makefile("r", encoding = "utf-8")
        self.activo = True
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
