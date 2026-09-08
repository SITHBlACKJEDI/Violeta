# Los dos documentos, y cómo se hacen

**8 de septiembre de 2026.** Alfa los pidió así: «muy gráficos, muy visuales…
porque yo soy muy visual, de poner sobre la mesa un documento en blanco,
dibujar y mirar posibilidades».

| Archivo | Qué es |
|---|---|
| [GUIA_VISUAL.pdf](GUIA_VISUAL.pdf) | El recorrido por la aplicación: cada panel, cada botón, qué hace, y qué existe y no ha explorado todavía |
| [VISION_CELESTIA.pdf](VISION_CELESTIA.pdf) | Mi visión como arquitecta: los fosos, el riesgo real, los cuatro horizontes hasta el 2 de diciembre, y lo que le quitaría |

## Cómo se generan

    docs\hacer_pdf.bat

**Sin añadir ninguna dependencia, y eso no es casualidad.** La regla 7 del
SPEC son cinco dependencias; `reportlab` o `weasyprint` serían la sexta, y
para dos documentos no vale la pena. Edge ya está en cualquier Windows 11 y
sabe imprimir a PDF en modo headless, así que **el PDF sale del mismo motor
que pinta la aplicación**: lo que se ve en pantalla es lo que sale en papel, y
los diagramas son SVG escrito a mano, no imágenes que envejecen.

## Los números salen del código, no de mi memoria

El inventario de la guía —72 botones con su rótulo, 4 vistas, 27 herramientas,
109 endpoints, 16 piezas de interfaz— se sacó con `core/autoconocimiento.py`,
que lee el repositorio en el momento.

**Y por eso estos PDF envejecen y Violeta no.** Si mañana añadimos un panel,
aparece en la respuesta de `violeta_que_tengo` sin que nadie escriba nada,
mientras que estas páginas se quedan viejas. La guía es una foto; ella es el
espejo.

Al cambiar la interfaz de forma apreciable, hay que volver a medir el
inventario y regenerar. Toma dos minutos.

## Un detalle de maquetación, para quien los edite

El alto útil de una A4 horizontal con márgenes de 12mm son **186mm**. Se mide
forzando el ancho de impresión en el navegador, porque el ancho del panel de
vista previa no es el de la página y la medida sale mal:

```js
const mm = 96/25.4;
document.body.style.width = (269*mm) + 'px';
[...document.querySelectorAll('.hoja')].map(h => h.getBoundingClientRect().height/mm);
```

Lo aprendí midiendo mal dos veces: la primera versión salió con 17 páginas
para 10 secciones, con tablas partidas por la mitad.
