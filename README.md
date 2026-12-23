# EDIFICIO VIVO · demo 3D interactiva

**Demo publicada:** [https://mrcastillof.github.io/edificio-vivo-3d/](https://mrcastillof.github.io/edificio-vivo-3d/)

![Vista general de EDIFICIO VIVO](assets/capturas/01-hero.png)

Maqueta conceptual de un edificio conectado de **seis niveles**. Combina un modelo arquitectónico creado en **Blender 4.5.9 LTS**, exportado a GLB, con un visor propio en **Three.js r169**. El proyecto es estático, autocontenido y se publica automáticamente con GitHub Pages.

## Contenido del demo

- **Seis niveles ilustrativos:** acceso y recepción, administración, consultorios, laboratorio clínico, educación y bienestar, y centro de datos con azotea.
- **Arquitectura detallada:** losas con bordes luminosos, vidrio traslúcido, muros e interiores amueblados. Cada piso es un nodo independiente y animable.
- **Sala técnica:** representación estilizada de un FortiGate-100F, racks, monitor de operación y ancla interactiva.
- **Nube FortiAnalyzer:** volumen luminoso, anillos orbitales y partículas conectadas visualmente al edificio mediante una corriente de logs.
- **Cinco etapas narradas:** Edificio → Niveles → Núcleo → Flujo → Nube.
- **Interacción:** órbita con arrastre, zoom con rueda, selección de pisos en la lista, en etiquetas o en la escena, separación vertical regulable, fachada de vidrio, flujos de datos, recorrido automático con pausa y atajos de teclado.
- **Diseño adaptable:** escritorio, tableta y móvil; sin scroll horizontal a 390 px.
- **Sin dependencias externas en tiempo de ejecución:** Three.js, addons y GLB se sirven desde el propio repositorio. No hay CDN, backend ni telemetría.

## Ver en local

Requisitos: Node.js 18 o superior.

```bash
npm run serve
# abrir http://127.0.0.1:4173/
```

También se incluye `iniciar-demo.cmd` para Windows, que abre el navegador automáticamente. Alternativa sin Node: `python -m http.server 4173 --bind 127.0.0.1`.

> Debe servirse por HTTP local. Si se abre `index.html` con doble clic (`file://`), el navegador bloquea los módulos y el GLB; el demo muestra una indicación para iniciar el servidor.

### Controles

| Acción | Cómo |
|---|---|
| Orbitar / acercar | Arrastrar / rueda del ratón |
| Seleccionar piso | Lista «Niveles», etiquetas del edificio o clic en la maqueta |
| Separar pisos | Deslizador «Separación de pisos» (0–100 %) |
| Activar/ocultar flujos | Interruptor «Flujos de datos» |
| Mostrar fachada de vidrio | Interruptor «Fachada de vidrio»; compacta el edificio a 0 % |
| Reproducir / pausar recorrido | Botón «Reproducir recorrido» o `Espacio` |
| Ir a etapa | Botones inferiores o teclas `1`–`5`; `←`/`→` adyacentes |
| Restablecer vista | Botón «Vista general» o `Esc` |

## Arquitectura del proyecto

| Ruta | Uso |
|---|---|
| `index.html` | Estructura de la interfaz y metadatos. |
| `styles.css` | Sistema visual oscuro, grilla responsive, controles y etiquetas. |
| `app.js` | Escena Three.js, carga GLB, cámara, flujos, narración y eventos. |
| `assets/modelo/edificio.glb` | Maqueta final optimizada: ~1,73 MB, 136 mallas, ~46 000 polígonos aproximados. |
| `assets/modelo/edificio_fuente.blend` | Fuente editable de Blender con cámara y luces de vista previa. |
| `source/build_edificio.py` | Script reproducible de modelado y exportación. |
| `assets/capturas/` | Capturas reales del QA y hoja de contacto. |
| `vendor/` | Three.js r169 y addons localmente vendorizados (MIT). |
| `serve.mjs` | Servidor estático local sin dependencias. |
| `scripts/verificar.mjs` | Verificación de integridad previa a la publicación. |

### Creación de la maqueta

1. **Blender 4.5.9 LTS headless** ejecuta `source/build_edificio.py`. La geometría se crea con `bpy`/`bmesh`, sin assets externos, y se exporta glTF binario Y-up con materiales PBR/emissive.
2. Las mallas se fusionan por nivel y material: pasan de 930 piezas a **136 mallas**. Se preservan las anclas `N1_FORTIGATE_100F` y `N1_ANCLA_FORTIGATE`.
3. El GLB resultante pesa **1,73 MB** y conserva los nodos `NIVEL_01` … `NIVEL_06` con metadatos de piso.
4. Three.js ilumina, postprocesa y anima: `GLTFLoader`, `OrbitControls`, `EffectComposer`, `UnrealBloomPass` y `OutputPass`. Los flujos, etiquetas proyectadas, vidrio, transiciones de cámara y recorrido se resuelven en el navegador. Se omitieron sombras dinámicas para priorizar fluidez en gráficos integrados.

Regenerar la maqueta y el GLB (requiere Blender 4.x/5.x instalado):

```bash
blender --background --factory-startup --python source/build_edificio.py
```

## Publicación y autogestión

El proyecto se publica con **GitHub Pages** directamente desde la rama `main`. GitHub Pages vuelve a construir y publicar el sitio automáticamente con cada push.

Antes de subir cambios, ejecuta `npm run verify`: comprueba archivos requeridos, integridad GLB, estructura de los seis niveles de la maqueta y ausencia de rutas locales o recursos remotos. El sitio publicado solo necesita los archivos estáticos; no hay compilación remota, secretos ni dependencias externas.

Comandos de mantenimiento:

```bash
npm run verify     # integridad técnica sin dependencias
npm run serve      # prueba local en 127.0.0.1:4173
git push origin main
```

La URL estable de Pages es **https://mrcastillof.github.io/edificio-vivo-3d/**. En GitHub: **Settings → Pages** muestra el origen (`main`, raíz del repositorio) y el historial de builds. No hay pasos de compilación ni secretos requeridos.

## Capa técnica y carácter ilustrativo

El panel «La capa técnica» resume el alcance real conocido de la solución: suscripción FortiGate-100F por 12 meses, add-on de 5 GB/día, capacidad licenciada de 6 GB/día y retención por defecto de 3 meses para analítica y 12 meses para archivo, sujeta a límites de ingesta y tasa. Se basa en el BOM FortiAnalyzer Version 2.0 y en documentación oficial de Fortinet (Ordering Guide, FortiAnalyzer Cloud 8.0.1 Release Notes, Service Description v1.6 y hoja de datos).

**La cantidad de pisos, su distribución, los ambientes, la ubicación del FortiGate-100F dentro de la maqueta y todos los flujos son una puesta en escena conceptual.** No corresponden a planos, inventario ni ubicación física real. Para convertirlo en un gemelo digital real habría que reemplazar la maqueta por la geometría autorizada del edificio y los datos de red suministrados.

## Validación realizada

QA real con **Microsoft Edge headless + Playwright Core**, Direct3D 11, a 1440×900 y móvil 390×844:

- carga HTTP 200, GLB y módulos locales cargados; `window.__DEMO__.ready === true`;
- cero errores de consola, excepciones JavaScript o peticiones fallidas;
- cinco etapas, seis pisos, deslizador, fachada de vidrio, flujos, autoplay/pausa, clic en etiqueta 3D y `Esc` verificados;
- el autoplay avanzó de la etapa 01 a la 02 y se pausó correctamente;
- escritorio sin desborde de viewport; móvil sin scroll horizontal;
- **~50–60 fps** en las vistas principales sobre Intel Iris Xe en la estación de prueba; el rendimiento depende de GPU, navegador y resolución;
- resultado del QA en `assets/capturas/qa.json`.

### Capturas

- [Vista general](assets/capturas/01-hero.png)
- [Lectura en capas](assets/capturas/02-capas.png)
- [Núcleo FortiGate-100F](assets/capturas/03-nucleo.png)
- [Flujos hacia la nube](assets/capturas/04-flujo.png)
- [FortiAnalyzer Cloud](assets/capturas/05-nube.png)
- [Fachada de vidrio](assets/capturas/09-fachada.png)
- [Hoja de contacto](assets/capturas/contact-sheet.png)
- [Móvil](assets/capturas/10-mobile.png)
