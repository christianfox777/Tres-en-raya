# Conexion del host para el modo online (Tres en Raya dinamico)
import json
import socket
import threading


class Servidor:

    def __init__(self):
        self.socket_servidor = None
        self.conexion = None
        self.archivo = None
        self.activo = False
        self.cerrando = False
        self._lock_envio = threading.Lock()
        self.al_conectar = None
        self.al_recibir = None
        self.al_desconectar = None

    def iniciar(self, puerto):
        if self.socket_servidor is not None:
            self.cerrar()

        self.cerrando = False
        self.activo = False

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("", puerto))
            sock.listen(1)
        except OSError:
            sock.close()
            raise

        self.socket_servidor = sock
        self.activo = True

        hilo = threading.Thread(target=self._esperar_guest, daemon=True)
        hilo.start()

    def _esperar_guest(self):
        socket_actual = self.socket_servidor
        if socket_actual is None:
            return

        try:
            conexion, _direccion = socket_actual.accept()
        except OSError:
            return

        if self.cerrando:
            try:
                conexion.close()
            except OSError:
                pass
            return

        self.conexion = conexion
        self.archivo = conexion.makefile("r", encoding="utf-8")

        if self.al_conectar is not None:
            self.al_conectar()

        self._leer_mensajes()

    def _leer_mensajes(self):
        while self.activo and not self.cerrando and self.archivo is not None:
            try:
                linea = self.archivo.readline()
            except (OSError, ValueError):
                break

            if linea == "":
                break

            linea = linea.strip()
            if not linea:
                continue

            try:
                mensaje = json.loads(linea)
            except ValueError:
                continue

            if isinstance(mensaje, dict) and self.al_recibir is not None:
                self.al_recibir(mensaje)

        self.activo = False
        self._limpiar_cliente()

        if not self.cerrando and self.al_desconectar is not None:
            self.al_desconectar()

    def enviar(self, mensaje):
        if not self.activo or self.cerrando or self.conexion is None:
            return False

        try:
            payload = (json.dumps(mensaje, ensure_ascii=False) + "\n").encode("utf-8")
        except (TypeError, ValueError):
            return False

        with self._lock_envio:
            if not self.activo or self.cerrando or self.conexion is None:
                return False
            try:
                self.conexion.sendall(payload)
                return True
            except OSError:
                self.activo = False
                return False

    def _limpiar_cliente(self):
        if self.archivo is not None:
            try:
                self.archivo.close()
            except OSError:
                pass
            self.archivo = None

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

    def cerrar(self):
        self.cerrando = True
        self.activo = False

        self._limpiar_cliente()

        if self.socket_servidor is not None:
            try:
                self.socket_servidor.close()
            except OSError:
                pass
            self.socket_servidor = None