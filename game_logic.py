#Logica del juego Tres en Raya

class Partida:

    def __init__(self):
        self.tablero = [
            [None, None, None],
            [None, None, None],
            [None, None, None]
        ]
        self.turno = "X"
        self.ganador = None
        self.empate = False

    def jugada_valida(self, fila, columna):
        if self.terminada() == True:
            return False
        if fila < 0 or fila > 2 or columna < 0 or columna > 2:
            return False
        if self.tablero[fila][columna] is not None:
            return False
        return True

    def aplicar_jugada(self, fila, columna):
        if self.jugada_valida(fila, columna) == False:
            return False

        self.tablero[fila][columna] = self.turno
        self.ganador = self.validar_ganador()

        if self.ganador is None and self.tablero_lleno() == True:
            self.empate = True

        if self.ganador is None and self.empate == False:
            if self.turno == "X":
                self.turno = "O"
            else:
                self.turno = "X"

        return True

    def validar_ganador(self):
        for fila in range(3):
            casilla_0 = self.tablero[fila][0]
            casilla_1 = self.tablero[fila][1]
            casilla_2 = self.tablero[fila][2]

            if casilla_0 is not None and casilla_0 == casilla_1 and casilla_1 == casilla_2:
                return casilla_0

        for columna in range(3):
            casilla_0 = self.tablero[0][columna]
            casilla_1 = self.tablero[1][columna]
            casilla_2 = self.tablero[2][columna]

            if casilla_0 is not None and casilla_0 == casilla_1 and casilla_1 == casilla_2:
                return casilla_0

        casilla_0 = self.tablero[0][0]
        casilla_1 = self.tablero[1][1]
        casilla_2 = self.tablero[2][2]

        if casilla_0 is not None and casilla_0 == casilla_1 and casilla_1 == casilla_2:
            return casilla_0

        casilla_0 = self.tablero[0][2]
        casilla_1 = self.tablero[1][1]
        casilla_2 = self.tablero[2][0]

        if casilla_0 is not None and casilla_0 == casilla_1 and casilla_1 == casilla_2:
            return casilla_0

        return None

    def tablero_lleno(self):
        for fila in range(3):
            for columna in range(3):
                if self.tablero[fila][columna] is None:
                    return False
        return True

    def terminada(self):
        if self.ganador is not None or self.empate == True:
            return True
        return False
