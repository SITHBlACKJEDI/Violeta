# Violeta · plan de publicación

> **Decisión de Alfa, 23 de noviembre de 2026.** Un solo repositorio:
> `SITHBlACKJEDI/Violeta`, privado, **sin colaboradores**, hasta el 90-95% del
> MVP. Después, una versión inicial en público «como hizo el creador de
> OpenClaw», **garantizando que la autoría siga siendo nuestra**.
>
> `SITHBlACKJEDI/Escarlatia` queda de copia, congelada en septiembre.

Este documento es el plan. No es código: casi nada de lo que decide si
conservas la autoría se escribe en Python.

---

## 0 · Lo que de verdad hizo OpenClaw

Lo busqué en vez de fiarme de lo que recordaba, porque el plan depende de los
detalles y me los podía estar inventando. Lo comprobado:

| | |
|---|---|
| Publicado | **noviembre de 2025**, por Peter Steinberger, como *Clawdbot* |
| 100.000 estrellas | **finales de enero de 2026** — unos dos meses |
| 247.000 estrellas y 47.700 forks | marzo de 2026 (Wikipedia) |
| Licencia | **MIT** |
| Nombre | renombrado **dos veces en tres días** (Moltbot, 27 ene; OpenClaw, 30 ene) por **reclamaciones de marca de Anthropic** |
| Final | febrero de 2026: el creador **entra en OpenAI**; el proyecto **no se vende**, pasa a una fundación |

Cuatro cosas de ahí nos importan, y ninguna es «hizo buen marketing»:

1. **Salió pronto y crudo.** No esperó a tener un producto. Dejó que las
   estrellas le dijeran qué construir.
2. **Hacía algo que nadie te dejaba hacer:** un agente de verdad, en **tu**
   máquina, al que le escribes desde el móvil. Violeta ya tiene esa forma
   exacta. La vía de Telegram que acabamos de terminar **es** ese gancho.
3. **Perdió el nombre, no el código.** La presión legal no vino por el
   software: vino por cómo se llamaba.
4. **Terminó en una fundación.** Que es exactamente lo que tú quieres evitar.

---

## 1 · «Autoría» son dos cosas, y sólo una te la garantiza una licencia

Esto es lo primero que hay que separar, porque si no, el plan se contradice
solo.

**Autoría como paternidad** — que conste que Violeta es tuya, que tu nombre va
dentro, que nadie puede decir que la escribió él. Esto lo garantiza cualquier
licencia, MIT incluida: el aviso de copyright tiene que viajar con el código.
Es casi imposible perderlo.

**Autoría como control** — que nadie la cierre y la venda por encima de ti, que
tú decidas a dónde va, que puedas cobrarla mañana. Esto **MIT no te lo
garantiza en absoluto.** Con MIT, el día que a alguien le interese de verdad,
puede coger Violeta, cambiarle el nombre, cerrarla y vender un servicio
encima, y tú no puedes hacer nada.

Y la prueba no es teórica, es el propio OpenClaw: Steinberger conserva el
crédito —nadie discute que es suyo— y el proyecto acabó en una fundación
mientras él se iba a trabajar a OpenAI. No le salió mal. Pero ése es el final
de ese camino, y es el que has dicho que no quieres.

**Así que «hazlo como OpenClaw» y «conserva el control» tiran en direcciones
opuestas.** No se puede tener el 100% de las dos. Lo que sí se puede es elegir
dónde ponerse en esa línea, a sabiendas.

---

## 2 · Las cuatro palancas que SÍ guardan la autoría

### 2.1 · El CLA — la más importante, y la que casi nadie pone a tiempo

Un **CLA** (acuerdo de licencia de contribuyente) es lo que firma quien te
manda código, y donde te concede a **ti** derechos amplios sobre lo que
aporta.

Por qué es la primera de la lista: **sin CLA, cada persona que te manda un
parche es dueña de sus líneas.** Cuando haya cincuenta contribuyentes, ya no
puedes cambiar la licencia ni vender una versión comercial, porque harían
falta cincuenta permisos. Y basta **uno** que diga que no, o que no conteste,
o que ya no esté localizable, para que quedes bloqueado para siempre en tu
propio proyecto.

Con CLA puedes hacer lo contrario: publicar en abierto **y** vender licencias
comerciales de lo mismo. Es exactamente lo que hacen Grafana, Elastic o
MongoDB.

**Tiene que existir el día uno de abrir el repo.** Ponerlo después significa
perseguir uno a uno a todo el que ya contribuyó. Y es la única pieza de este
plan que, si llega tarde, **no se puede arreglar**.

> No soy abogada. El texto del CLA conviene que lo mire uno antes de
> publicarlo, sobre todo por la diferencia entre *concesión de licencia* y
> *cesión de derechos*: la primera suele bastar y asusta mucho menos.

### 2.2 · La licencia

| | Estrellas | ¿Te protege del que la cierre y la venda? | ¿Puedes venderla tú? |
|---|---|---|---|
| **MIT** | máximas | **no, nada** | sí, pero cualquiera también |
| **AGPL-3.0** | algo menos | **sí**: quien la modifique y la ofrezca como servicio tiene que publicar sus cambios | sí, **si tienes CLA** |
| **BSL / «fair source»** | bastantes menos | sí, pero no es open source y la comunidad lo nota | sí |

**Mi recomendación: AGPL-3.0 + CLA.**

El razonamiento: tu público son personas que van a correr Violeta **en su
propio ordenador**. A ésas, la AGPL no les molesta absolutamente nada — no
tienen que publicar nada, porque no están ofreciendo un servicio. A quien sí
le molesta es a la empresa que querría coger Violeta, cerrarla y venderla
hospedada. Que es justo de quien quieres protegerte.

O sea que la AGPL te cuesta muy poco **con este público en concreto**, y te
quita de encima el escenario que te preocupa. Y el CLA encima te deja vender
una licencia comercial a quien no quiera cumplir la AGPL. Open source de
verdad en una mano, producto en la otra.

El coste existe y no te lo voy a esconder: hay gente que evita la AGPL por
reflejo y alguna estrella se pierde. Creo que es barato por lo que compra.

Hoy el `LICENSE` es **propietario** y dice que el acceso al código no concede
ningún derecho. Está bien para ahora mismo. Cambiarlo es el acto de publicar.

### 2.3 · La marca — el nombre

**El código se puede bifurcar; el nombre no.** Ésa es la palanca de verdad, y
no está en ninguna licencia: es derecho de marcas, aparte.

Es literalmente lo que usó Anthropic contra *Clawdbot*. No fueron contra el
software: fueron contra cómo se llamaba, y lo cambió dos veces en tres días.

Y aquí tenemos un problema que conviene mirar de frente: **«Violeta» es una
palabra común.** Un nombre genérico es dificilísimo de registrar y casi
imposible de defender. Si mañana alguien saca otra cosa llamada Violeta, no
tienes de dónde agarrarte.

**Esto hay que decidirlo antes de publicar, no después.** Renombrar un
proyecto con cien mil estrellas es lo que tuvo que hacer OpenClaw, y lo hizo
empujado, no porque quisiera. Las opciones:

- Quedarse con Violeta sabiendo que el nombre no se puede defender.
- Buscar un nombre inventado y distintivo antes de abrir, y registrar ése.
- Un nombre compuesto que sí se defienda, con Violeta dentro.

Dime cuál y lo trabajamos. No lo decido yo.

### 2.4 · Los canales

El dominio, la organización de GitHub, el sitio de documentación, la cuenta
desde donde hablas. **Nada de esto lo toca ninguna licencia: es tuyo pase lo
que pase.** Un fork se queda con el código y sin el sitio al que va la gente.
Es más protección de la que parece.

---

## 3 · Lo que hay que hacer ANTES de abrir el repo

Casi nada es código, y está ordenado por «cuánto duele si llega tarde».

- [ ] **Sacar el correo de la empresa del historial.** Hay **un commit, el del
      23 de agosto de 2026, firmado con `oespinosa@curiva.io`.** En un repo
      público eso ata Violeta a Curiva delante de todo el mundo y para
      siempre, que es justo lo contrario de lo que has pedido desde el primer
      día. Los otros 274 commits están entre `enso.s.a.s@gmail.com` (224) y
      `oscar@example.com` (50), y ésos están bien. **Es un solo commit, pero
      reescribirlo cambia los identificadores de todos los posteriores: por
      eso toca hacerlo mientras el repo es privado y nadie lo ha clonado.**
      Después ya no se puede, porque estaría en cada copia que exista.
- [ ] **El CLA.** Redactado, revisado por un abogado y automatizado en el repo.
      La única pieza irreversible si llega tarde (§2.1).
- [ ] **Decidir el nombre** y asegurarlo (§2.3).
- [ ] **Decidir la licencia** y sustituir el `LICENSE` propietario (§2.2).
- [ ] **Mover el repo a una organización de GitHub tuya**, no a la cuenta
      personal. Te deja añadir mantenedores sin dar acceso a tu cuenta, y
      trasladar un repo con cien mil estrellas después es ruidoso.
- [ ] **README en inglés, con un vídeo de treinta segundos.** Nadie lee: miran.
      Y lo que tiene que verse en esos treinta segundos es el gancho del §0:
      le escribes a Violeta por Telegram desde el móvil y hace algo real en tu
      ordenador.
- [ ] **Repasar `TERCEROS.md`** contra la licencia nueva.
- [ ] `data/` fuera del control de versiones. **Ya está comprobado**: sólo hay
      tres `.example` versionados, ningún dato real.

---

## 4 · El 90% del MVP — aquí discrepo, y lo digo

Has puesto la puerta en el 90-95% del MVP. Lo entiendo, pero creo que va
contra el propio ejemplo que quieres seguir.

OpenClaw no salió al 90%. Salió crudo, y **las estrellas le dijeron qué
construir**. Esperar al 90% de un MVP que has definido tú solo, en privado,
es llegar al 90% de tus propias suposiciones sobre lo que la gente quiere.

**Mi recomendación: que la puerta no sea un porcentaje, sea una frase.** Ésta:

> *Un desconocido la pone en marcha en diez minutos en su máquina, y hace una
> cosa que le sorprende.*

De eso estamos mucho más cerca que del 90%. La primera mitad ya la probamos
—se clona y arranca; para eso están `test_se_puede_clonar.py` y
`SETUP_LINUX.md`—. La segunda mitad es el Telegram, y ya funciona.

Dicho esto: **es tu decisión, no la mía.** Si dices 90%, trabajamos al 90% y
no vuelvo sobre ello.

---

## 5 · Lo que OpenClaw pagó y nosotros podemos no pagar

Aquel proyecto se hizo viral **y** se llevó un repaso de seguridad enorme:
agentes con acceso total a la máquina, instancias expuestas a internet, gente
descubriendo lo que había aceptado.

Violeta ejecuta shell. Va a recibir exactamente el mismo escrutinio.

La diferencia es que nosotros **ya tenemos la respuesta construida**, y no de
ayer: 15 de las 41 herramientas propias piden permiso antes de actuar; cada ejecución
real queda en la bitácora; si una ruta se sale de tus carpetas se avisa con su
color; y `SETUP_LINUX.md` ya dice por qué no se ata a `0.0.0.0` y manda abrir
un túnel.

Eso no es un parche que pondremos cuando nos lo echen en cara. **Es una
ventaja, y en el anuncio va delante, no en el pie de página.** Es nuestra
mejor diferencia frente a lo que salió viral antes.

---

## 6 · Cosa abierta que no he tocado

**Marc sigue siendo colaborador en `Escarlatia`**, y ese repo contiene el
proyecto entero a fecha de septiembre. Si «trabajamos en privado nosotros» es
el criterio, ahí hay una puerta abierta que no he cerrado: no me lo has
pedido, y retirarle el acceso a alguien no es una decisión mía.

Dime qué hago: dejarlo así, o retirar la colaboración.

---

## Fuentes del §0

- [OpenClaw — Wikipedia](https://en.wikipedia.org/wiki/OpenClaw)
- [Peter Steinberger — Wikipedia](https://en.wikipedia.org/wiki/Peter_Steinberger_(programmer))
- [CNBC, 2 feb 2026 — From Clawdbot to Moltbot to OpenClaw](https://www.cnbc.com/2026/02/02/openclaw-open-source-ai-agent-rise-controversy-clawdbot-moltbot-moltbook.html)
- [Medium — OpenClaw: what it is, who «owns» it](https://medium.com/@fahey_james/openclaw-what-it-is-who-owns-it-and-why-it-suddenly-matters-00b8b43603e2)
