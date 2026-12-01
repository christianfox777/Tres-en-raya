# Conexion del guest para el modo online (Tres en Raya dinamico)
import json
import socket
import threading


class Cliente:

    def __init__(self):
        self.conexion = None
        self.archivo = None
        self.activo = False
        self.cerrando = False
        self._lock_envio = threading.Lock()
        self.al_conectar = None
        self.al_recibir = None
        self.al_desconectar = None
        self.al_error = None

    def conectar(self, ip, puerto):
        if self.conexion is not None or self.activo:
            self.cerrar()

        self.cerrando = False
        self.activo = False

        hilo = threading.Thread(
            target=self._conectar_hilo,
            args=(ip, puerto),
            daemon=True,
        )
        hilo.start()

    def _conectar_hilo(self, ip, puerto):
        try:
            sock = socket.create_connection((ip, puerto), timeout=5)
        except OSError:
            if not self.cerrando and self.al_error is not None:
                self.al_error("No se pudo conectar con el host")
            return

        if self.cerrando:
            try:
                sock.close()
            except OSError:
                pass
            return

        try:
            sock.settimeout(None)
            self.conexion = sock
            self.archivo = sock.makefile("r", encoding="utf-8")
        except OSError:
            self._limpiar_conexion()
            if not self.cerrando and self.al_error is not None:
                self.al_error("Error al inicializar la conexión con el host")
            return

        self.activo = True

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
        self._limpiar_conexion()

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

    def _limpiar_conexion(self):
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
        self._limpiar_conexion()