# El cuaderno

**Todo lo que Alfa ha dicho que quiere para Violeta.** Nada se pierde aquí: si
una idea entra en este archivo, existe aunque tarde meses en programarse.

Cada idea lleva **de quién salió** y **en qué estado está**, porque «ya lo
hablamos» no es lo mismo que «ya está hecho», y confundir las dos cosas es como
se pierden los proyectos.

    ✅ hecho        🔨 en marcha      📋 planificado, con sitio en el roadmap
    🧊 en remojo    ❓ hay que decidir algo antes

Actualizado: 2026-09-02

---

## 1 · El cerebro y los modelos

| | Idea | De | Estado |
|---|---|---|---|
| 1.1 | Que sepa qué modelo lleva puesto, en chat y en agente | Alfa | ✅ |
| 1.2 | Que note si cambias de modelo a mitad de sesión | Alfa | ✅ |
| 1.3 | Avisar cuando dos modelos no caben en la RAM a la vez | Celestia | ✅ |
| 1.4 | Qwen3.6-35B-A3B por defecto en el agente, cambiable | Alfa | ✅ |
| 1.5 | Interruptores de razonar / ver / herramientas, según lo que soporte | Alfa | ✅ |
| 1.6 | **Que Violeta cambie de modelo sola**, o cuando se lo pidas hablando | Alfa | 📋 #18 |
| 1.7 | **Detectar el hardware y sugerir modelos** que le vayan a esa máquina | Alfa | 📋 #16 |
| 1.8 | Un modelo pequeño incluido en la instalación, que ayude a configurar | Alfa | 📋 #17 |
| 1.9 | Poder usar APIs de pago (Anthropic, OpenAI, quien sea) si el usuario quiere | Alfa | 📋 |
| 1.10 | Máximo contexto (262K) solo para trabajo largo; documentarlo en el manual | Alfa | 📋 |
| 1.11 | Contar tokens de verdad, con tokenizador, no estimando por caracteres | Celestia | 📋 #5 |

> **El principio de Alfa, y es el que define el producto:** que funcione con
> solo instalarla, gratis, en un ordenador normal. Lo de pago es una opción
> para quien la quiera, nunca un requisito. Esto decide el instalador, el
> modelo por defecto y a quién se le vende.

---

## 2 · Empoderar al modelo (la idea grande de Alfa)

> *«Un modelo que parece que falla en ciertas cosas no es que no pueda
> hacerlas, sino que le falta que lo configuremos, entrenemos, programemos,
> direccionemos y le demos todo lo que necesite para ser la mejor versión de
> sí mismo.»*

Tiene razón, y hay siete formas concretas de hacerlo. Cada una es programación
nuestra, no un modelo más grande.

| | Idea | Estado |
|---|---|---|
| 2.1 | **Que el arnés verifique, no el modelo.** Ejecutar lo construido, no leerlo | 📋 #9 |
| 2.2 | **Sacarle la aritmética.** Contar lo hace el código (ya hecho con `fs_list`) | ✅ |
| 2.3 | **Que consulte en vez de recordar.** El error de Flask fue memoria, no tontería: con la documentación delante no habría pasado | 📋 |
| 2.4 | **Segunda pasada.** Que revise su propio trabajo con ojos nuevos antes de entregar | 📋 #9 |
| 2.5 | **Gramática que le impida equivocarse de formato** (ya parcialmente) | 🔨 |
| 2.6 | **Enseñarle sus propios fallos.** La bitácora, metida en el prompt | 📋 |
| 2.7 | **Ejemplos de sus aciertos**, no de los de otro modelo | 🧊 |

---

## 3 · La interfaz: aspecto y personalización

| | Idea | De | Estado |
|---|---|---|---|
| 3.1 | **4 diseños alternativos** al actual, para comparar | Alfa | 🔨 hoy |
| 3.2 | **5 versiones de interfaz** para elegir la primaria | Alfa | 📋 |
| 3.3 | Estudio de gustos en aplicaciones agénticas, en internet | Alfa | 🧊 |
| 3.4 | **Selector de skins**, mínimo 5 completas | Alfa | 📋 |
| 3.5 | Personalizar colores, paneles, tipografía, grosor de líneas, separadores | Alfa | 📋 |
| 3.6 | **Que Violeta te cambie la skin ella misma**, con un cuestionario | Alfa | 📋 |
| 3.7 | Que los usuarios creen skins, las intercambien y **las vendan** | Alfa | 🧊 |
| 3.8 | Tamaño de letra y de paneles desde Config | Alfa | 📋 |
| 3.9 | Una columna, dos modos | Celestia | 📋 #12 |
| 3.10 | Pestañas de chat estilo navegador | Alfa | 📋 #13 |
| 3.11 | Reorganizar los tres paneles: izquierda navega, centro conversa, derecha vigila | Celestia | 📋 #14 |
| 3.12 | Bloques de código con color y botón de copiar | Celestia | 📋 #15 |

### El avatar

| | Idea | Estado |
|---|---|---|
| 3.13 | Poder elegir la forma: átomo, molécula, figuras geométricas | 📋 |
| 3.14 | **Mascota virtual** — abre la aplicación a los niños | 📋 |
| 3.15 | Que Violeta te pregunte cuál prefieres | 📋 |

---

## 4 · Memoria y conocimiento

| | Idea | De | Estado |
|---|---|---|---|
| 4.1 | **Conectar con Obsidian** o equivalente libre | Alfa | ❓ ver abajo |
| 4.2 | Compactación automática de contexto | Celestia | 📋 #8 |
| 4.3 | Biblioteca, tablero, bitácora | — | ✅ |
| 4.4 | Limpiar el ruido de la memoria | Celestia | ✅ |

> **Sobre Obsidian, decidido:** no se integra con Obsidian, **se integra con
> su formato**. Un vault es una carpeta de archivos `.md` con `[[enlaces]]`, y
> eso Violeta ya sabe leerlo y escribirlo con las herramientas que tiene.
> Obsidian es gratis para uso personal pero **no es código abierto** y para
> uso comercial se paga; atarse a él sería atarse a una licencia ajena. Al
> formato no se ata nadie: lo leen Obsidian, Logseq, Foam, y un `cat`.

---

## 5 · Herramientas, skills y conectores

| | Idea | Estado |
|---|---|---|
| 5.1 | 22 herramientas propias | ✅ |
| 5.2 | Cliente MCP | ✅ |
| 5.3 | `python_run` | ✅ |
| 5.4 | **Skills**: paquetes de instrucciones para tareas repetidas | 📋 |
| 5.5 | **Hooks**: que algo se dispare solo al ocurrir X | 📋 |
| 5.6 | **Conectores** a servicios (correo, calendario, GitHub) — vía MCP | 📋 |
| 5.7 | Tareas con hora: «cada día a las 8, mírame las noticias» | 📋 |
| 5.8 | Que lo adjuntado llegue al modelo | 🔨 #6 |

---

## 6 · Producto

| | Idea | Estado |
|---|---|---|
| 6.1 | Ejecutable que se instala | 📋 #19 |
| 6.2 | Licencias que se venden | 📋 #20 |
| 6.3 | Instalador pequeño; el modelo se baja al arrancar | 📋 |
| 6.4 | Repositorio privado y LICENSE propietaria | ✅ |
| 6.5 | Manual, con lo del contexto máximo | 📋 |
| 6.6 | Fecha: **2 de diciembre de 2026** | — |

---

## 7 · En remojo

Ni malas ni descartadas: **hoy no tocan**. Se sacan cuando lo de arriba esté.

- Mercado de skins entre usuarios (3.7)
- Estudio de gustos en internet (3.3)
- Ejemplos de aciertos propios para el prompt (2.7)
- Que Violeta se reprograme a sí misma sin supervisión — **no antes de que
  9 y 10 estén, o vende reembolsos**
- Multiagente (ya se decidió en agosto: Violeta es un agente único)

---

## Cómo se usa este cuaderno

**Aquí entra todo.** [ROADMAP_20.md](ROADMAP_20.md) es lo que se está haciendo
ahora, en orden; esto es el depósito completo. Una idea puede vivir aquí meses
antes de subir al roadmap, y eso está bien: lo que no puede es perderse.

Cuando algo pasa a 🔨 o ✅, se anota también en el roadmap. Cuando algo lleva
mucho en 🧊, se revisa si sigue teniendo sentido.
