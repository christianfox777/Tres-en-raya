#Logica del juego Tres en Raya

import random


POWERUP_1 = "desbloquear_casilla"       # Desbloquea una casilla oculta
POWERUP_2 = "borrar_ficha_rival"        # Borra una ficha del rival
POWERUP_3 = "bloquear_casilla_rival"    # Casilla vacia desbloqueada que el rival no puede usar
POWERDOWN_1 = "turno_extra_rival"       # Da un turno extra al rival
POWERDOWN_2 = "bloquear_casilla_propia"   # Casilla vacia que el jugador actual no puede usar
POWERRANDOM_1 = "random"                # Power-up o power-down aleatorio (menor peso de down si lleva mas victorias)

EFECTOS_CON_SELECCION = {POWERUP_1, POWERUP_2, POWERUP_3, POWERDOWN_2}
EFECTOS_BASE_RANDOM = [
    POWERUP_1,
    POWERUP_2,
    POWERUP_3,
    POWERDOWN_1,
    POWERDOWN_2,
]
TODOS_LOS_EFECTOS = EFECTOS_BASE_RANDOM + [POWERRANDOM_1]

MIN_TAMANO_BASE = 3
MAX_TAMANO_BASE = 8  # Matriz total maxima: (8 + 2) x (8 + 2) = 10x10


def validar_configuracion(tamano_base, meta_raya):
    """
    Valida:
    - tamano_base (N): entero entre MIN_TAMANO_BASE y MAX_TAMANO_BASE.
      La matriz total sera (N + 2) x (N + 2).
    - meta_raya: entero >= 2 y estrictamente menor que el lado de la matriz total (N + 2).
    """
    if not isinstance(tamano_base, int) or isinstance(tamano_base, bool):
        return False, "El tamaño inicial debe ser un número entero."
    if not isinstance(meta_raya, int) or isinstance(meta_raya, bool):
        return False, "La cantidad para ganar debe ser un número entero."

    if not (MIN_TAMANO_BASE <= tamano_base <= MAX_TAMANO_BASE):
        return (
            False,
            f"El tamaño base debe estar entre {MIN_TAMANO_BASE} y {MAX_TAMANO_BASE} "
            f"(matriz total de {MIN_TAMANO_BASE + 2}x{MIN_TAMANO_BASE + 2} a "
            f"{MAX_TAMANO_BASE + 2}x{MAX_TAMANO_BASE + 2}).",
        )

    tamano_total = tamano_base + 2
    if meta_raya < 2 or meta_raya >= tamano_total:
        return (
            False,
            f"Con una matriz total de {tamano_total}x{tamano_total}, "
            f"ganar con {meta_raya} no es válido: debe ser entre 2 y {tamano_total - 1}.",
        )

    return True, None


class Partida:

    def __init__(self, tamano_base=3, meta_raya=3, victorias=None):
        ok, error = validar_configuracion(tamano_base, meta_raya)
        if not ok:
            raise ValueError(error)

        self.tamano_base = tamano_base          # N inicial (ej. 5 -> 7x7)
        self.tamano_total = tamano_base + 2     # Matriz total (N + 2) x (N + 2)
        self.meta_raya = meta_raya              # Fichas consecutivas para ganar

        if victorias is None:
            self.victorias = {"X": 0, "O": 0}
        else:
            self.victorias = victorias

        self.reiniciar_ronda(empieza="X")

    def reiniciar_ronda(self, empieza="X"):
        self.tablero = [
            [None for _ in range(self.tamano_total)]
            for _ in range(self.tamano_total)
        ]

        # Matriz inicial N x N centrada dentro de (N + 2) x (N + 2)
        limite_inf = 1
        limite_sup = self.tamano_base  # inclusivo: 1 .. tamano_base

        self.desbloqueadas = [
            [
                limite_inf <= r <= limite_sup and limite_inf <= c <= limite_sup
                for c in range(self.tamano_total)
            ]
            for r in range(self.tamano_total)
        ]

        self.bloqueadas_para = {
            "X": set(),
            "O": set(),
        }

        self.turnos_extra = {
            "X": 0,
            "O": 0,
        }

        # Solo puede haber un power-up en el tablero a la vez:
        # {"fila": int, "col": int, "tipo": str} o None
        self.powerup_en_tablero = None

        # Si un efecto requiere elegir casilla:
        # {"tipo": str, "jugador": "X"|"O", "origen": (r, c), "desde_random": bool} o None
        self.efecto_pendiente = None

        self.ultimo_evento = None
        self.turno = empieza
        self.turno_global = 1
        self.ganador = None
        self.empate = False

    def rival_de(self, jugador):
        return "O" if jugador == "X" else "X"

    def terminada(self):
        return self.ganador is not None or self.empate

    def casilla_restringida_para(self, fila, col, jugador):
        return (fila, col) in self.bloqueadas_para[jugador]

    def puede_jugar_casilla(self, fila, col, jugador=None):
        if jugador is None:
            jugador = self.turno
        if self.terminada():
            return False
        if self.efecto_pendiente is not None:
            return False
        if not (0 <= fila < self.tamano_total and 0 <= col < self.tamano_total):
            return False
        if not self.desbloqueadas[fila][col]:
            return False
        if self.tablero[fila][col] is not None:
            return False
        if self.casilla_restringida_para(fila, col, jugador):
            return False
        return True

    def puede_elegir_efecto(self, fila, col):
        if self.efecto_pendiente is None:
            return False
        if not (0 <= fila < self.tamano_total and 0 <= col < self.tamano_total):
            return False

        tipo = self.efecto_pendiente["tipo"]
        jugador = self.efecto_pendiente["jugador"]
        rival = self.rival_de(jugador)

        if tipo == POWERUP_1:
            return not self.desbloqueadas[fila][col]

        if tipo == POWERUP_2:
            return self.desbloqueadas[fila][col] and self.tablero[fila][col] == rival

        if tipo == POWERUP_3:
            return (
                self.desbloqueadas[fila][col]
                and self.tablero[fila][col] is None
                and (fila, col) not in self.bloqueadas_para[rival]
            )

        if tipo == POWERDOWN_2:
            return (
                self.desbloqueadas[fila][col]
                and self.tablero[fila][col] is None
                and (fila, col) not in self.bloqueadas_para[jugador]
            )

        return False

    def elegir_random_efecto(self, jugador, rng=random):
        rival = self.rival_de(jugador)
        lleva_mas_victorias = self.victorias[jugador] > self.victorias[rival]

        pesos = []
        for efecto in EFECTOS_BASE_RANDOM:
            if efecto in (POWERDOWN_1, POWERDOWN_2) and lleva_mas_victorias:
                pesos.append(0.35)
            else:
                pesos.append(1.0)

        return rng.choices(EFECTOS_BASE_RANDOM, weights=pesos, k=1)[0]

    def aplicar_jugada(self, fila, col, efecto_forzado=None, spawn_forzado=None, rng=random):
        """
        1. Coloca la ficha del jugador actual.
        2. Revisa si hay ganador con `meta_raya` fichas seguidas; si gana, corta de inmediato
           y no ejecuta ningun power-up/down de la casilla.
        3. Si no gana y habia un power-up en la casilla, lo consume y aplica el efecto.
        4. Avanza el turno (respetando turnos extra) e intenta spawnear desde el turno 3.
        """
        jugador = self.turno
        if not self.puede_jugar_casilla(fila, col, jugador):
            return False

        self.ultimo_evento = None

        # 1) Colocar ficha
        self.tablero[fila][col] = jugador

        # Consumir power-up si estaba en esta casilla
        powerup_pisado = None
        if (
            self.powerup_en_tablero is not None
            and self.powerup_en_tablero["fila"] == fila
            and self.powerup_en_tablero["col"] == col
        ):
            powerup_pisado = self.powerup_en_tablero["tipo"]
            self.powerup_en_tablero = None

        # 2) Validar ganador (corta de inmediato sin activar power-ups)
        self.ganador = self.validar_ganador()
        if self.ganador is not None:
            self.victorias[self.ganador] += 1
            return True

        # 3) Aplicar efecto si cayo en power-up / power-down / random
        if powerup_pisado is not None:
            efecto_real = powerup_pisado
            if powerup_pisado == POWERRANDOM_1:
                efecto_real = (
                    efecto_forzado
                    if efecto_forzado in EFECTOS_BASE_RANDOM
                    else self.elegir_random_efecto(jugador, rng=rng)
                )

            self._activar_efecto(
                efecto_real,
                jugador,
                (fila, col),
                desde_random=(powerup_pisado == POWERRANDOM_1),
            )

        if self.efecto_pendiente is not None:
            return True

        # 4) Avanzar turno y spawnear si corresponde
        self._finalizar_paso_turno(jugador, spawn_forzado=spawn_forzado, rng=rng)
        return True

    def _activar_efecto(self, efecto, jugador, origen, desde_random=False):
        rival = self.rival_de(jugador)

        if efecto in EFECTOS_CON_SELECCION:
            self.efecto_pendiente = {
                "tipo": efecto,
                "jugador": jugador,
                "origen": origen,
                "desde_random": desde_random,
            }
            if not self._hay_casilla_valida_para_pendiente():
                self.efecto_pendiente = None
                self.ultimo_evento = {
                    "tipo": "efecto_sin_objetivo",
                    "efecto": efecto,
                    "jugador": jugador,
                    "desde_random": desde_random,
                }
            else:
                self.ultimo_evento = {
                    "tipo": "esperando_seleccion",
                    "efecto": efecto,
                    "jugador": jugador,
                    "desde_random": desde_random,
                }
            return

        if efecto == POWERDOWN_1:
            self.turnos_extra[rival] += 1
            self.ultimo_evento = {
                "tipo": "efecto_aplicado",
                "efecto": POWERDOWN_1,
                "jugador": jugador,
                "beneficiado": rival,
                "desde_random": desde_random,
            }

    def _hay_casilla_valida_para_pendiente(self):
        for r in range(self.tamano_total):
            for c in range(self.tamano_total):
                if self.puede_elegir_efecto(r, c):
                    return True
        return False

    def resolver_efecto_pendiente(self, fila, col, spawn_forzado=None, rng=random):
        if self.efecto_pendiente is None:
            return False
        if not self.puede_elegir_efecto(fila, col):
            return False

        tipo = self.efecto_pendiente["tipo"]
        jugador = self.efecto_pendiente["jugador"]
        rival = self.rival_de(jugador)
        desde_random = self.efecto_pendiente.get("desde_random", False)
        self.efecto_pendiente = None

        if tipo == POWERUP_1:
            self.desbloqueadas[fila][col] = True
        elif tipo == POWERUP_2:
            self.tablero[fila][col] = None
        elif tipo == POWERUP_3:
            self.bloqueadas_para[rival].add((fila, col))
        elif tipo == POWERDOWN_2:
            self.bloqueadas_para[jugador].add((fila, col))

        self.ultimo_evento = {
            "tipo": "efecto_resuelto",
            "efecto": tipo,
            "jugador": jugador,
            "objetivo": (fila, col),
            "desde_random": desde_random,
        }

        self._finalizar_paso_turno(jugador, spawn_forzado=spawn_forzado, rng=rng)
        return True

    def _finalizar_paso_turno(self, jugador_que_actuo, spawn_forzado=None, rng=random):
        rival = self.rival_de(jugador_que_actuo)

        if self.turnos_extra[rival] > 0:
            self.turnos_extra[rival] -= 1
            self.turno = rival
        elif self.turnos_extra[jugador_que_actuo] > 0:
            self.turnos_extra[jugador_que_actuo] -= 1
            self.turno = jugador_que_actuo
        else:
            self.turno = rival

        self.turno_global += 1

        if not self._tiene_movimientos_legales(self.turno):
            if not self._tiene_movimientos_legales(self.rival_de(self.turno)):
                self.empate = True
                return
            self.turno = self.rival_de(self.turno)

        if self.turno_global >= 3 and self.powerup_en_tablero is None:
            if spawn_forzado is not None:
                self.powerup_en_tablero = dict(spawn_forzado)
            else:
                self._spawnear_powerup(rng=rng)

    def _tiene_movimientos_legales(self, jugador):
        for r in range(self.tamano_total):
            for c in range(self.tamano_total):
                if (
                    self.desbloqueadas[r][c]
                    and self.tablero[r][c] is None
                    and not self.casilla_restringida_para(r, c, jugador)
                ):
                    return True
        return False

    def _spawnear_powerup(self, rng=random):
        casillas_azules_libres = []
        for r in range(self.tamano_total):
            for c in range(self.tamano_total):
                if (
                    self.desbloqueadas[r][c]
                    and self.tablero[r][c] is None
                    and self.powerup_en_tablero is None
                ):
                    casillas_azules_libres.append((r, c))

        if not casillas_azules_libres:
            return

        fila, col = rng.choice(casillas_azules_libres)
        tipo = rng.choice(TODOS_LOS_EFECTOS)
        self.powerup_en_tablero = {
            "fila": fila,
            "col": col,
            "tipo": tipo,
        }

    def validar_ganador(self):
        """
        Busca `self.meta_raya` fichas iguales consecutivas en horizontal, vertical
        o diagonales sobre casillas desbloqueadas del tablero `tamano_total x tamano_total`.
        """
        direcciones = [
            (0, 1),   # Horizontal
            (1, 0),   # Vertical
            (1, 1),   # Diagonal principal
            (1, -1),  # Diagonal secundaria
        ]

        for r in range(self.tamano_total):
            for c in range(self.tamano_total):
                ficha = self.tablero[r][c]
                if ficha is None or not self.desbloqueadas[r][c]:
                    continue

                for dr, dc in direcciones:
                    fin_r = r + (self.meta_raya - 1) * dr
                    fin_c = c + (self.meta_raya - 1) * dc

                    if not (0 <= fin_r < self.tamano_total and 0 <= fin_c < self.tamano_total):
                        continue

                    gana = True
                    for paso in range(1, self.meta_raya):
                        nr = r + paso * dr
                        nc = c + paso * dc
                        if not self.desbloqueadas[nr][nc] or self.tablero[nr][nc] != ficha:
                            gana = False
                            break

                    if gana:
                        return ficha

        return None