# Guía: soporte online Peer-to-Peer para Tres en Raya

> **Propósito de este archivo:** documentar los conceptos, librerías y pasos necesarios para
> añadir modo online P2P al juego. Es una guía de estudio y planificación, **no** una
> implementación ni una corrección del código actual.
>
> Este archivo está intencionalmente en `.gitignore`: no se sube al repositorio. Si tus
> compañeros lo necesitan, compártelo por otro medio (Drive, Discord, etc.).

---

## 0. Contexto del proyecto

- Juego de Tres en Raya en **Python 3** con interfaz **Tkinter**.
- Dos jugadores en el mismo equipo (modo local ya existente).
- Estado del juego manejado en memoria dentro de `juego.py` (matriz de botones, turno, ganador).
- `client.py` y `server.py` existen como archivos vacíos (posibles puntos de partida).
- Objetivo: que dos personas puedan jugar desde equipos distintos, idealmente **sin depender
  de un servidor central para la partida**.

---

## 1. Conceptos que hay que entender antes de programar

### 1.1 Qué significa "peer-to-peer" (P2P)

En P2P los dos programas se conectan **directamente entre sí**: cada uno es cliente y servidor
a la vez. No hay una máquina central que reciba los movimientos y decida quién gana.

Esto **no** significa que no haga falta ningún servidor auxiliar. En la práctica se suele
necesitar un servidor pequeño para:

- **Descubrimiento / señalización**: que los jugadores se encuentren (código de sala).
- **Retransmisión (relay)**: cuando la conexión directa es imposible por el NAT.

La partida en sí sigue siendo P2P; el servidor solo ayuda a establecer o mantener el canal.

### 1.2 Topología para 2 jugadores: host autoritativo

Con solo dos jugadores la topología es una única conexión. Hay dos roles:

| Rol | Responsabilidad |
|-----|-----------------|
| **Host (anfitrión)** | Abre el puerto, mantiene el estado oficial del tablero, valida movimientos, decide el ganador y difunde el estado. |
| **Guest (invitado)** | Se conecta, envía sus movimientos como *solicitudes*, recibe el estado autoritativo y lo dibuja. |

**Regla de oro:** el host es la única fuente de verdad. El invitado nunca modifica su tablero
por su cuenta: espera la confirmación/estado del host. Esto evita desincronizaciones y trampas.

Alternativa (no recomendada para empezar): ambos clientes aplican los movimientos localmente
("lockstep"). Es más simple en teoría pero exige determinismo total y es frágil ante
desconexiones o latencia.

### 1.3 El problema real: NAT, firewall y direcciones IP

Es la parte más difícil del P2P. Conceptos clave:

- **IP privada vs. IP pública:** dentro de una red local tu equipo tiene algo como
  `192.168.x.x`. En internet se ve una IP pública distinta, compartida por el router.
- **NAT (Network Address Translation):** el router traduce direcciones. Impide que alguien de
  fuera inicie una conexión hacia ti si no hay una regla explícita.
- **Port forwarding:** abrir manualmente un puerto en el router hacia tu equipo. Funciona, pero
  requiere acceso al router y una IP local fija; no es aceptable como única solución.
- **UPnP / NAT-PMP:** permiten que el programa pida al router que abra el puerto
  automáticamente. Cómodo, pero no todos los routers lo tienen habilitado.
- **STUN:** servidor público que le dice a un cliente "esta es tu IP/puerto tal como se ve
  desde fuera". Sirve para descubrir la dirección pública.
- **TURN:** servidor de retransmisión. Si la conexión directa falla, todo el tráfico pasa por
  él. Es la red de seguridad, pero consume ancho de banda del servidor (y no es P2P puro).
- **ICE (Interactive Connectivity Establishment):** protocolo que prueba todas las rutas
  posibles (directa, hole punching, relay) y elige la mejor.
- **Hole punching (UDP):** técnica para que ambos routers abran un hueco simultáneamente y se
  permita el tráfico entrante. No funciona con todos los tipos de NAT.
- **CGNAT:** algunos proveedores ponen otra capa de NAT; ahí el P2P directo suele ser
  imposible y se necesita relay.
- **NAT simétrico:** el más problemático; cada destino ve un puerto distinto y el hole
  punching falla.

**Escalera práctica de dificultad (recomendada en este orden):**

1. **Misma LAN** → conexión directa por IP local. Simple y suficiente para demostrar P2P.
2. **Internet con port forwarding manual** → funciona, pero requiere configuración del router.
3. **Internet con UPnP** → automatiza el paso anterior cuando el router lo permite.
4. **STUN + ICE + TURN (WebRTC)** → solución estándar y robusta para internet.
5. **libp2p** → descubrimiento, hole punching, relay y direccionamiento ya resueltos, a costa
   de más complejidad y dependencias.

> Para un proyecto académico, la meta realista es LAN + (opcional) port forwarding/UPnP, y
> documentar que internet general requiere ICE/TURN o libp2p.

### 1.4 Transporte: TCP vs UDP

- **TCP:** orientado a conexión, entrega ordenada y confiable. Ideal para un juego por turnos:
  no hay prisa por milisegundos y simplifica mucho.
- **UDP:** sin garantías; necesario para tiempo real y para hole punching/WebRTC. Habría que
  añadir numeración, ACKs y retransmisión por tu cuenta.

**Recomendación:** empezar con TCP (`socket` + `asyncio` o hilos). Si más adelante se usa
WebRTC, este ya provee canales de datos confiables sobre UDP.

### 1.5 Framing y serialización de mensajes

TCP es un **flujo de bytes**, no una secuencia de mensajes. Un `recv()` puede devolver medio
mensaje o dos mensajes juntos. Hay que definir un marco:

- **Longitud prefijada** (recomendado): 4 bytes con el tamaño + payload.
- **Delimitador** (por ejemplo, un salto de línea) con JSON serializado en una sola línea.

Formatos de serialización:

- **JSON** (stdlib): legible, fácil de depurar. Suficiente para Tres en Raya.
- **MessagePack** (`msgpack`): binario, más compacto; útil si se envían muchos mensajes.
- **Protobuf**: esquema formal y versionado; excesivo para este proyecto.

### 1.6 Protocolo de juego: mensajes y estados

Define un **contrato de mensajes** antes de programar. Ejemplo conceptual (no es código):

```json
{"type": "hello", "version": 1, "name": "Ana"}
{"type": "welcome", "symbol": "X", "host_name": "Luis", "state": {...}}
{"type": "move_request", "row": 1, "col": 2, "seq": 7}
{"type": "state", "board": [["X",null,"O"], ...], "turn": "X", "winner": null, "seq": 8}
{"type": "rejected", "reason": "not_your_turn", "seq": 8}
{"type": "rematch_request"}
{"type": "ping", "t": 12345}
{"type": "pong", "t": 12345}
{"type": "error", "code": "...", "message": "..."}
```

Puntos importantes:

- **Versión del protocolo** en el saludo, para detectar incompatibilidades entre compañeros.
- **`seq` (número de secuencia)** para ordenar mensajes y descartar duplicados.
- **Idempotencia**: aplicar dos veces el mismo movimiento no debe romper el estado.
- **Mensajes de error explícitos** (no tu turno, casilla ocupada, partida terminada).
- **Estado completo** tras cada jugada es lo más simple y robusto para 3×3 (9 celdas).
  No hace falta optimizar con deltas.
- Define desde el inicio **quién empieza**, **asignación de X/O**, **rev ancha** y
  **rendición/abandono**.

### 1.7 Sincronización y validación

- El host valida: es el turno correcto, la celda está vacía, la partida no ha terminado.
- El invitado puede mostrar una previsualización optimista, pero debe corregirse con el
  siguiente `state` del host.
- **Nunca confíes en el cliente remoto.** Aunque sea un compañero de clase, el diseño
  correcto es que el host valide todo.
- Si el invitado recibe un `state`, reemplaza su tablero por el del host (last-writer-wins con
  autoridad del host).

### 1.8 Ciclo de vida de la conexión

Define y maneja estos estados:

1. **Idle / menú** → elegir "Crear sala" o "Unirse".
2. **Listening / Connecting** → abrir puerto o conectar.
3. **Handshake** → intercambiar versión, nombres, asignación de símbolos.
4. **In-game** → movimientos y estados.
5. **Game over** → mostrar resultado, ofrecer revancha.
6. **Disconnected** → timeout, cierre ordenado, opción de reintentar.

Añade:

- **Heartbeat / ping-pong** cada pocos segundos para detectar conexiones muertas.
- **Timeout** en el handshake y en cada respuesta.
- **Reconexión**: al menos permitir volver a la sala; lo ideal es reenviar el estado completo.
- **Cierre limpio**: al cerrar la ventana, avisar al otro lado y cerrar sockets e hilos.

### 1.9 Seguridad mínima

- **Autenticación de sala:** un código o contraseña evita que cualquiera que escanee el puerto
  se una.
- **Cifrado:** si el tráfico sale a internet, usa **TLS** (`ssl` de la stdlib) o un protocolo
  con cifrado integrado (WebRTC usa DTLS; libp2p usa Noise). Para LAN puede omitirse al
  inicio, pero documenta la decisión.
- **No poner secretos en el repositorio** (claves, tokens). Usa variables de entorno o un
  archivo local ignorado por git.
- **Validación de entrada:** tamaños máximos de mensaje, límites de tasa, ignorar campos
  desconocidos, no ejecutar nada recibido.
- **Privacidad:** no enviar datos personales innecesarios; los nombres son opcionales.

---

## 2. Librerías recomendadas (Python)

### 2.1 Solo biblioteca estándar (para empezar)

| Módulo | Uso |
|--------|-----|
| `socket` | Conexiones TCP directas (host escucha, guest conecta). |
| `asyncio` | Alternativa moderna a hilos: `asyncio.start_server`, `open_connection`, `StreamReader/Writer`. |
| `threading` + `queue` | Red en un hilo aparte y comunicación con Tkinter por cola. |
| `ssl` | TLS sobre sockets TCP. |
| `json` | Serialización de mensajes. |
| `struct` | Prefijo de longitud binario para el framing. |
| `secrets`, `hashlib`, `hmac` | Códigos de sala, tokens, comparaciones seguras. |
| `ipaddress`, `socket.getaddrinfo` | Detectar IP local y validar direcciones. |
| `logging` | Diagnóstico de conexiones y errores. |

### 2.2 Descubrimiento y NAT (opcionales, por fases)

| Librería | Para qué | Cuándo usarla |
|----------|----------|---------------|
| `zeroconf` (python-zeroconf) | Descubrimiento automático en la misma LAN (mDNS/Bonjour). | Fase de comodidad en LAN. |
| `upnpclient` o `miniupnpc` | Pedir al router que abra un puerto (UPnP/NAT-PMP). | Cuando quieras evitar port forwarding manual. |
| `pystun3` | Consultar un servidor STUN y conocer tu IP/puerto público. | Diagnóstico previo a ICE. |
| `aioice` | Implementación de ICE/STUN/TURN a bajo nivel. | Si quieres control fino del hole punching. |
| `aiortc` | WebRTC (DataChannel) con ICE integrado. | **Opción recomendada para internet real.** |
| `py-libp2p` | P2P completo: identidad, DHT, hole punching, relay. | Si el proyecto crece y quieres P2P "de libro". |
| `websockets` | Servidor de señalización o relay basado en WebSocket. | Solo como apoyo, no para la partida directa. |

### 2.3 Elección recomendada según alcance

- **Demo académica sólida:** `socket`/`asyncio` + JSON + TCP en LAN, con opción de IP manual.
- **Internet sin dolores de cabeza:** `aiortc` (DataChannel) + un pequeño servidor de
  señalización (puede ser `websockets` o incluso un intercambio manual de códigos).
- **Máximo P2P y mínimo servidor:** `py-libp2p`, asumiendo curva de aprendizaje.
- **No recomendado:** intentar P2P directo a internet solo con `socket` y esperar que funcione
  en todas las redes; el NAT lo impedirá en muchos casos.

### 2.4 Integración con Tkinter (crítico)

Tkinter **no es thread-safe**: solo el hilo principal puede tocar widgets. Reglas:

- La red corre en un hilo (o en un event loop de `asyncio` en otro hilo).
- Los eventos de red se depositan en un `queue.Queue`.
- La UI los consume periódicamente con `widget.after(ms, callback)`.
- Nunca llames a `recv()` bloqueante ni a `await` dentro del callback de un botón.
- Al cerrar la ventana (`WM_DELETE_WINDOW`), cancela tareas, cierra sockets y detén hilos.

Con `asyncio` en otro hilo se usa `asyncio.run_coroutine_threadsafe(...)` para enviar acciones
desde la UI al loop de red.

---

## 3. Arquitectura propuesta

Separa en cuatro capas para no mezclar red con interfaz:

```
┌─────────────────────────────┐
│  UI (Tkinter)               │  botones, tablero, mensajes
├─────────────────────────────┤
│  Game core (lógica pura)    │  estado del tablero, turnos, ganador
├─────────────────────────────┤
│  Net session (protocolo)    │  handshake, mensajes, validación, estado
├─────────────────────────────┤
│  Transport (socket/WebRTC)  │  TCP, framing, TLS, conexión
└─────────────────────────────┘
```

Ventajas:

- La lógica del juego se puede probar sin red.
- Cambiar de TCP a WebRTC no obliga a reescribir la UI.
- El modo local y el online comparten el mismo núcleo.

Flujo de una partida:

1. Host pulsa "Crear sala" → abre puerto → muestra IP:puerto (o código de sala).
2. Guest pulsa "Unirse" → introduce IP:puerto (o código) → conecta.
3. Handshake: versión, nombres, quién es X/O, quién empieza.
4. Guest pulsa una celda → envía `move_request`.
5. Host valida → actualiza estado → envía `state` a ambos → ambos dibujan.
6. Al ganar/empatar → `game_over` → opción de revancha.
7. Cierre o desconexión → mensaje claro y limpieza de recursos.

---

## 4. Pasos de implementación por fases

### Fase 0 — Preparación del código (sin red)

**Meta:** separar la lógica del juego de la interfaz.

- Extraer el estado del tablero y las reglas a funciones/clases independientes de Tkinter
  (crear partida, aplicar movimiento, validar ganador, reiniciar).
- Hacer que el modo local use ese núcleo.
- Definir un modelo de estado serializable (por ejemplo, lista 3×3 + turno + ganador).

**Criterio de terminado:** se puede jugar en local sin que la lógica dependa de los widgets.

---

### Fase 1 — Conexión directa en LAN (TCP)

**Meta:** dos instancias del juego en la misma red intercambian un mensaje.

- Host: `bind` en `0.0.0.0` y puerto configurable (por ejemplo, 5555+), `listen`, `accept`.
- Guest: `connect` a la IP local del host.
- Mostrar en la UI la IP local del host (obtenida con `socket`).
- Enviar y recibir un mensaje de prueba.
- Integrar con Tkinter mediante hilo + `queue` + `after`.

**Criterio de terminado:** un "hola" viaja en ambos sentidos sin congelar la ventana.

**Errores típicos:** usar `127.0.0.1` en lugar de la IP de LAN; el firewall de Windows pide
permiso (hay que permitir en red privada); puerto ya ocupado.

---

### Fase 2 — Protocolo y sincronización del juego

**Meta:** partida completa host/guest.

- Definir mensajes (`hello`, `welcome`, `move_request`, `state`, `rejected`, `game_over`,
  `rematch`, `ping`/`pong`).
- Implementar framing (longitud + JSON) y validación de tamaño.
- Host autoritativo: valida turno, celda y fin de partida; difunde el estado.
- Guest: solo solicita movimientos y dibuja el estado recibido.
- Manejar errores: no es tu turno, celda ocupada, partida terminada.
- Asignación de símbolos y primer turno acordados en el handshake.

**Criterio de terminado:** una partida completa se juega sin desincronización, con mensajes de
error correctos.

---

### Fase 3 — Salas, descubrimiento y experiencia de uso

**Meta:** que unirse sea fácil.

- Código de sala legible (por ejemplo, 6 caracteres) que el host muestra y el guest escribe.
- Opción A (LAN): anuncio con `zeroconf` para listar partidas cercanas.
- Opción B (internet): pequeño servidor de lobby/señalización que asocie código ↔ dirección.
- Mostrar estado de conexión en la UI: esperando, conectando, conectado, error.
- Botón de cancelar conexión y de salir de la sala.

**Criterio de terminado:** dos personas se conectan sin editar código ni saber redes.

---

### Fase 4 — Internet y NAT

**Meta:** jugar entre redes distintas.

Orden recomendado:

1. **Port forwarding manual** documentado (IP pública + puerto). Útil para pruebas.
2. **UPnP/NAT-PMP** con `upnpclient`/`miniupnpc` para automatizarlo cuando se pueda.
3. **STUN + ICE + TURN** con `aiortc` (DataChannel) o `aioice`. Necesitarás:
   - un servidor STUN público (o propio),
   - un servidor TURN de respaldo (o un proveedor),
   - un canal de señalización para intercambiar ofertas SDP/ICE.
4. **libp2p** si quieres identidad persistente, DHT, relay y hole punching integrados.

**Criterio de terminado:** dos equipos en redes distintas juegan, con relay como respaldo
cuando la conexión directa falla.

**Advertencia:** sin relay, algunos NAT/CGNAT harán imposible la conexión. Eso no es un bug
del juego; es una limitación de la red.

---

### Fase 5 — Robustez y seguridad

**Meta:** que la partida no se rompa ni se pueda manipular fácilmente.

- Heartbeat y detección de desconexión (timeout configurable).
- Reconexión o al menos mensaje claro y vuelta al menú.
- Revancha sin cerrar la conexión; intercambio de roles si se desea.
- TLS (`ssl`) o cifrado integrado si sale a internet.
- Autenticación por código/contraseña de sala.
- Límites de tamaño y tasa de mensajes; validación de todos los campos.
- Logging sin exponer datos sensibles.
- Cierre ordenado con `WM_DELETE_WINDOW`.

**Criterio de terminado:** cerrar una ventana, perder Wi-Fi o enviar basura no cuelga al otro
lado ni corrompe el estado.

---

### Fase 6 — Pruebas y entrega

- Pruebas unitarias del núcleo del juego (sin red).
- Pruebas de protocolo con mensajes válidos, inválidos, duplicados y fuera de orden.
- Matriz de pruebas manuales (ver sección 5).
- Documentación: cómo crear sala, cómo unirse, puertos usados, limitaciones conocidas.
- Empaquetado (`pyinstaller`) si se entrega como ejecutable, cuidando el firewall.

---

## 5. Matriz de pruebas

| Escenario | Qué verificar |
|-----------|---------------|
| Dos instancias en localhost | Protocolo y UI funcionan; base para depurar. |
| Dos equipos en la misma LAN | IP real, firewall, latencia normal. |
| Firewall de Windows bloqueando | Mensaje de error comprensible y guía al usuario. |
| Puerto ocupado | El host elige otro puerto o informa claramente. |
| Guest se desconecta a mitad | El host lo detecta y no congela la UI. |
| Host se desconecta a mitad | El guest vuelve al menú con aviso. |
| Mensajes duplicados/fuera de orden | El estado converge al del host. |
| Movimiento en celda ocupada / fuera de turno | Rechazo con `rejected`, sin cambios. |
| Victoria, empate y revancha | Estados correctos en ambos lados. |
| Latencia simulada | La UI sigue respondiendo (usar Clumsy en Windows o `tc netem` en Linux). |
| Red distinta (si aplica) | Port forwarding/UPnP/ICE según la fase alcanzada. |
| Cierre de ventana | Sockets e hilos se cierran; el otro lado recibe aviso. |

---

## 6. Errores comunes (y cómo evitarlos)

1. **Bloquear el hilo de Tkinter** con `recv()`, `accept()` o `sleep()` → la ventana se congela.
   Usa hilo/cola o `asyncio` aparte.
2. **Asumir que un `recv()` equivale a un mensaje** → usa framing por longitud o delimitador.
3. **Confiar en el cliente** → el host debe validar todos los movimientos.
4. **No manejar desconexiones** → `recv` devuelve `b""`; hay que cerrar y avisar.
5. **Olvidar timeouts** → una conexión muerta deja la UI esperando para siempre.
6. **Usar `127.0.0.1` para LAN** → el otro equipo no podrá conectar; usa la IP de red.
7. **No permitir Python en el firewall de Windows** → conexiones rechazadas sin explicación.
8. **Elegir un puerto privilegiado (<1024)** → problemas de permisos; usa 1024–65535.
9. **No cerrar hilos/sockets al salir** → el proceso queda vivo o el puerto bloqueado.
10. **Mezclar lógica de red y widgets** → código imposible de probar y mantener.
11. **Ignorar NAT/CGNAT** → concluir que "el P2P no funciona" cuando en realidad hace falta
    relay o ICE.
12. **No versionar el protocolo** → compañeros con versiones distintas fallan de forma confusa.
13. **Prometer P2P 100 % directo** → en internet no siempre es posible; documenta el relay.

---

## 7. Checklist de aceptación

- [ ] El modo local sigue funcionando igual que antes.
- [ ] La lógica del juego está separada de Tkinter y es testeable.
- [ ] Host y guest se conectan por IP/puerto en LAN.
- [ ] El protocolo tiene versión, framing, `seq` y mensajes de error.
- [ ] El host es autoritativo y valida cada movimiento.
- [ ] Se puede jugar una partida completa, con victoria, empate y revancha.
- [ ] La UI nunca se congela por la red.
- [ ] Se detectan y gestionan desconexiones y timeouts.
- [ ] El cierre de ventana libera recursos y avisa al otro lado.
- [ ] Si hay internet: port forwarding/UPnP o ICE/TURN documentado y probado.
- [ ] Si hay internet: cifrado y autenticación de sala.
- [ ] README actualizado con instrucciones y limitaciones conocidas.

---

## 8. Referencias

- Documentación de `socket`: https://docs.python.org/3/library/socket.html
- Documentación de `asyncio` (streams): https://docs.python.org/3/library/asyncio-stream.html
- Documentación de `ssl`: https://docs.python.org/3/library/ssl.html
- Documentación de `queue`: https://docs.python.org/3/library/queue.html
- Tkinter y `after`: https://docs.python.org/3/library/tkinter.html
- python-zeroconf: https://python-zeroconf.readthedocs.io/
- upnpclient: https://github.com/flyte/upnpclient
- aioice: https://github.com/aiortc/aioice
- aiortc: https://github.com/aiortc/aiortc
- py-libp2p: https://github.com/libp2p/py-libp2p
- websockets: https://websockets.readthedocs.io/
- RFC 8445 (ICE): https://datatracker.ietf.org/doc/html/rfc8445
- RFC 5389 (STUN): https://datatracker.ietf.org/doc/html/rfc5389
- RFC 8656 (TURN): https://datatracker.ietf.org/doc/html/rfc8656
- WebRTC overview: https://webrtc.org/getting-started/overview
- libp2p docs: https://docs.libp2p.io/

---

## 9. Resumen en una frase

Empieza con **TCP + JSON en LAN** con un **host autoritativo** y una **UI que nunca bloquea**;
cuando eso funcione, añade **salas/descubrimiento** y después **STUN/ICE/TURN o libp2p** para
internet, entendiendo que el NAT puede exigir un **relay** y que el P2P directo no está
garantizado en todas las redes.
