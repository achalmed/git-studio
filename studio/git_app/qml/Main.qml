// Main.qml — Git Studio (reingeniería 2026-11-02): un cliente de control de versiones sobre GuiComun.VentanaBase, no
// una variación de Dolphin. A la izquierda, los repositorios (búsqueda, filtros, grupos, ↑↓); a la derecha, el
// repositorio abierto: su cabecera (rama, remoto, traer · obtener · enviar · sincronizar) y sus pestañas Cambios
// (preparar por archivo, por trozo y por líneas sueltas, la diferencia lado a lado, el commit), Historial (el grafo de
// ramas, la diferencia de cada commit, cherry-pick y autoría), Ramas y etiquetas, Conflictos cuando los hay (con el
// resultado editable aquí mismo) y Guardados (stash). «Panorama» es la tabla de todos para los
// lotes, que se previsualizan antes de ejecutarse; Informes, otra vista. La salida de git, plegada abajo (F4).
// Ninguna llamada a git aquí: todo lo hacen los controladores de Python (studio.*). Ver docs/reingenieria.md.
// 2026-11-18 (rediseño aprobado, la forma de Fork): los repositorios a la izquierda (↑↓, un punto si hay cambios, las ramas
// wip de más de 7 días en negativo), el grafo al centro y las diferencias a la derecha; Historial es la primera pestaña
// (Ctrl+1) y Cambios la segunda (Ctrl+2). Los avisos sin acciones van a las notificaciones de KDE (Mensajes de gui-comun);
// un análisis que termina con la ventana sin foco también notifica.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtCore
import org.kde.kirigami as Kirigami
import GuiComun
import "componentes"
import "paginas"

VentanaBase {
    id: ventana

    readonly property var repos: studio.repositorios
    readonly property var espacio: studio.espacio
    readonly property var ops: studio.operaciones
    readonly property var registro: studio.acciones
    property string vista: "repo"                   // repo · panorama · informes
    property int pestana: 0                         // 0 Historial · 1 Cambios · 2 Ramas · 3 Conflictos · 4 Guardados
    readonly property int pHistorial: 0
    readonly property int pCambios: 1
    readonly property int pRamas: 2
    readonly property int pConflictos: 3
    readonly property int pGuardados: 4
    property bool mostrarRepositorios: true
    property bool mostrarSalida: false

    title: (vista === "repo" && espacio.nombre ? espacio.nombre + (espacio.estado.rama ? " (" + espacio.estado.rama + ")" : "") + " — " : "") + "Git Studio"
    width: 1360
    height: 860
    minimumWidth: 900
    acciones: registro
    tareas: studio.tareas
    consola: studio.consola
    descripcion: descripcionStudio
    autor: "Edison Achalma (@achalmed)"
    claveAjustes: "ventana"
    onActiveChanged: if (active) espacio.recargarSiAntiguo()

    function irA(nombre) {
        const fila = repos.filaVisibleDe(nombre)
        if (fila < 0) { repos.fijarFiltro("todos") }
        repos.fijarActual(repos.filaVisibleDe(nombre))
        vista = "repo"
    }
    function verPestana(i) { vista = "repo"; pestana = i }
    // el alcance de un lote: en el panorama, la selección (o todos); con un repo abierto, ese repo
    function alcance() { return vista === "panorama" ? repos.seleccion : (espacio.nombre ? [espacio.nombre] : []) }
    function abrirLote(tipo) { dialogoLote.abrir(tipo, false, alcance()) }

    Settings {
        category: "espacio"
        property alias repositorios: ventana.mostrarRepositorios
        property alias salida: ventana.mostrarSalida
        property alias pestanaRepo: ventana.pestana     // 2026-11-18: clave nueva (el orden de las pestañas cambió)
    }

    // ------------------------------------------------------------------ lo que Python pide a la interfaz
    Connections {
        target: studio.interfaz
        function onPedir(nombre, datos) {
            switch (nombre) {
            case "anadir": dialogoAnadir.abrir(); break
            case "descubrir": dialogoDescubrir.abrir(); break
            case "clonar": dialogoClonar.abrir(); break
            case "obtener": ventana.abrirLote("obtener"); break
            case "enviar": ventana.abrirLote("enviar"); break
            case "sincronizar": ventana.abrirLote("sincronizar"); break
            case "sincronizar_cli": dialogoLote.abrir("sincronizar", true, ventana.alcance()); break
            case "confirmar": ventana.verPestana(ventana.pCambios); vistaCambios.confirmarCommit(); break
            case "configurar": dialogoConfigurar.abrir(); break
            case "agrupar": dialogoGrupo.abrir(); break
            case "remotos": dialogoRemotos.abrir(); break
            case "rama_nueva": dialogoNombre.abrir("rama", ""); break
            case "etiqueta_nueva": dialogoNombre.abrir("etiqueta", ""); break
            case "pestana_historial": ventana.verPestana(ventana.pHistorial); break
            case "pestana_cambios": ventana.verPestana(ventana.pCambios); break
            case "pestana_ramas": ventana.verPestana(ventana.pRamas); break
            case "pestana_conflictos": ventana.verPestana(ventana.pConflictos); break
            case "pestana_guardados": ventana.verPestana(ventana.pGuardados); break
            case "guardar_cambios": dialogoGuardar.abrir(); break
            case "guardar_conflicto": vistaConflictos.guardar(); break
            case "autoria": if (ventana.espacio.diferencia.ruta) dialogoAutoria.abrir(ventana.espacio.diferencia.ruta, ""); break
            case "panorama": ventana.vista = "panorama"; break
            case "informes": ventana.vista = ventana.vista === "informes" ? "repo" : "informes"; break
            case "actividad": ventana.vista = "informes"; paginaInformes.consultarActividad(); break
            case "directorio_base": dialogoDirectorio.abrir(); break
            case "filtrar": ventana.mostrarRepositorios = true; panelRepos.enfocar(); break
            case "seleccionar_todo": ventana.vista = "panorama"; panorama.tabla.seleccionarTodo(); break
            case "invertir_seleccion": ventana.vista = "panorama"; panorama.tabla.invertirSeleccion(); break
            case "repositorios": ventana.mostrarRepositorios = !ventana.mostrarRepositorios; break
            case "salida": ventana.mostrarSalida = !ventana.mostrarSalida; break
            case "paleta": ventana.paleta.abrir(datos.texto || ""); break
            case "commit": ventana.verPestana(ventana.pHistorial); vistaHistorial.elegir(datos.hash, false); break
            }
        }
    }
    Connections {
        target: ventana.repos
        function onAviso(texto, tipo) { ventana.notificar(texto, tipo) }
        function onIrA(nombre) { ventana.irA(nombre) }
        // un análisis largo (con fetch) que termina con la ventana sin foco: el resumen, a las notificaciones de KDE
        function onAnalizado(texto) { if (!ventana.active) ventana.notificar(texto, "positivo") }
    }
    Connections { target: ventana.espacio; function onAviso(texto, tipo) { ventana.notificar(texto, tipo) } }
    Connections {
        target: ventana.ops
        function onAviso(texto, tipo) { ventana.notificar(texto, tipo) }
        function onResumenCambiado() { ventana.mostrarSalida = true; salida.mostrarExtra(0) }
    }
    Connections { target: studio.clonado; function onAviso(texto, tipo) { ventana.notificar(texto, tipo) } }
    Connections {
        target: studio.informes
        function onAviso(texto, tipo) { ventana.notificar(texto, tipo) }
        // 2026-11-18: sin acciones, va a las notificaciones de KDE; abrirlo o verlo en Dolphin, en la lista de Informes
        function onGenerado(ruta) { ventana.notificar("Informe guardado en " + ruta, "positivo") }
    }
    Connections {
        target: ventana.registro
        function onDisparada(nombre, marcada) {
            const columnas = { "ver.col.rama": 1, "ver.col.cambios": 3, "ver.col.ultimo": 6, "ver.col.actividad": 7, "ver.col.ruta": 8, "ver.col.remoto": 9 }
            if (nombre in columnas) panorama.tabla.mostrarColumna(columnas[nombre], marcada)
        }
    }
    Connections {
        target: studio.tareas
        function onIniciada(nombre) { if (nombre === "sync.sh (CLI)") { ventana.mostrarSalida = true; salida.mostrarSalida() } }
    }
    onVistaChanged: registro.marcar("ver.informes", vista === "informes")
    onMostrarRepositoriosChanged: registro.marcar("ver.repositorios", mostrarRepositorios)
    onMostrarSalidaChanged: registro.marcar("ver.salida", mostrarSalida)
    Component.onCompleted: { registro.marcar("ver.repositorios", mostrarRepositorios); registro.marcar("ver.salida", mostrarSalida) }
    Shortcut { sequence: "Escape"; enabled: ventana.vista !== "repo" && !dialogoClonar.visible && !dialogoLote.visible; onActivated: ventana.vista = "repo" }

    // ------------------------------------------------------------------ el espacio
    QQC2.SplitView {
        handle: Divisor {}
        anchors.fill: parent
        orientation: Qt.Horizontal

        PanelRepositorios {
            id: panelRepos
            visible: ventana.mostrarRepositorios
            QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 16
            QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 11
            QQC2.SplitView.maximumWidth: Kirigami.Units.gridUnit * 26
            repos: ventana.repos
            panorama: ventana.vista === "panorama"
            onElegido: nombre => ventana.irA(nombre)
            onVerPanorama: ventana.vista = "panorama"
        }

        QQC2.SplitView {
            handle: Divisor { vertical: true }
            QQC2.SplitView.fillWidth: true
            orientation: Qt.Vertical

            StackLayout {
                QQC2.SplitView.fillHeight: true
                currentIndex: ventana.vista === "panorama" ? 1 : ventana.vista === "informes" ? 2 : (ventana.espacio.hayRepo ? 0 : 3)

                // 0 · el repositorio abierto
                ColumnLayout {
                    spacing: 0
                    CabeceraRepo { Layout.fillWidth: true; espacio: ventana.espacio; acciones: ventana.registro }
                    // 2026-11-19: las pestañas del repositorio como pozo (gui-comun 4.2), con su recuento; ← → con el teclado
                    QQC2.ToolBar {
                        Layout.fillWidth: true
                        position: QQC2.ToolBar.Header
                        RowLayout {
                            anchors.fill: parent
                            SelectorSegmentado {
                                id: pestanas
                                Layout.leftMargin: Kirigami.Units.smallSpacing
                                titulo: "Vista del repositorio"
                                readonly property int currentIndex: Math.min(ventana.pestana, 4)
                                opciones: [
                                    { clave: "0", texto: "Historial", icono: "vcs-commit" },
                                    { clave: "1", texto: "Cambios", icono: "document-edit",
                                      contador: ventana.espacio.cuantosCambios ? (ventana.espacio.noPreparados.filas + ventana.espacio.preparados.filas) : undefined },
                                    { clave: "2", texto: "Ramas y etiquetas", icono: "vcs-branch" },
                                    { clave: "3", texto: "Conflictos", color: Kirigami.Theme.negativeTextColor,
                                      contador: ventana.espacio.conflictos.filas,
                                      visible: ventana.espacio.conflictos.filas > 0 || ventana.espacio.estado.fusion === true },
                                    { clave: "4", texto: "Guardados", icono: "document-save",
                                      contador: ventana.espacio.guardados.filas ? ventana.espacio.guardados.filas : undefined }
                                ]
                                onElegida: clave => ventana.pestana = parseInt(clave)
                                Binding on actual { value: String(Math.min(ventana.pestana, 4)) }
                            }
                            Item { Layout.fillWidth: true }
                        }
                    }
                    StackLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        currentIndex: pestanas.currentIndex
                        VistaHistorial {
                            id: vistaHistorial
                            espacio: ventana.espacio; ventana: ventana
                            onCrearRamaEn: hash => dialogoNombre.abrir("rama", hash)
                            onEtiquetarEn: hash => dialogoNombre.abrir("etiqueta", hash)
                            onAutoria: (ruta, ref) => dialogoAutoria.abrir(ruta, ref)
                            onVerCambios: ventana.verPestana(ventana.pCambios)
                        }
                        VistaCambios { id: vistaCambios; espacio: ventana.espacio; ventana: ventana; onAutoria: ruta => dialogoAutoria.abrir(ruta, "") }
                        VistaRamasEtiquetas {
                            espacio: ventana.espacio; ventana: ventana
                            onNuevaRama: desde => dialogoNombre.abrir("rama", desde)
                            onNuevaEtiqueta: ref => dialogoNombre.abrir("etiqueta", ref)
                        }
                        VistaConflictos { id: vistaConflictos; espacio: ventana.espacio; ventana: ventana }
                        VistaGuardados { espacio: ventana.espacio; ventana: ventana; onGuardar: dialogoGuardar.abrir() }
                    }
                }
                // 1 · panorama
                VistaPanorama { id: panorama; repos: ventana.repos; acciones: ventana.registro; onAbrir: nombre => ventana.irA(nombre) }
                // 2 · informes
                Informes { id: paginaInformes; onVolver: ventana.vista = "repo" }
                // 3 · nada abierto
                Kirigami.PlaceholderMessage {
                    text: ventana.repos.actual && !ventana.espacio.hayRepo ? "«" + ventana.repos.actual + "» no es un repositorio git" : "Elija un repositorio"
                    explanation: ventana.repos.actual && !ventana.espacio.hayRepo ? "La carpeta no existe o no tiene .git; revise el directorio base (Herramientas) o quítelo del registro."
                                                                                 : "A la izquierda están los del registro; «Panorama de todos» los muestra en una tabla para operar por lotes."
                    icon.name: "folder-git"
                    helpfulAction: Kirigami.Action { text: "Panorama de todos"; icon.name: "view-list-details"; onTriggered: ventana.vista = "panorama" }
                }
            }

            PanelInferior {
                id: salida
                visible: ventana.mostrarSalida
                QQC2.SplitView.preferredHeight: Kirigami.Units.gridUnit * 9
                QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 5
                consola: studio.consola
                extras: [{ titulo: "Resultados", componente: compResultados }]
                onCerrar: ventana.mostrarSalida = false
            }
        }
    }
    Component { id: compResultados; TablaResultados { modelo: ventana.ops.resultados; resumen: ventana.ops.ultimoResumen } }

    footer: BarraEstado {
        resumen: ventana.repos.resumen
        contexto: ventana.espacio.nombre ? ventana.espacio.nombre + " · " + (ventana.espacio.estado.rama || "") : ""
        tareas: studio.tareas
        onProgresoPulsado: ventana.mostrarSalida = true
    }

    // ------------------------------------------------------------------ diálogos
    DialogoAnadir { id: dialogoAnadir }
    DialogoDescubrir { id: dialogoDescubrir }
    DialogoClonar { id: dialogoClonar }
    DialogoLote { id: dialogoLote }
    DialogoConfigurar { id: dialogoConfigurar }
    DialogoGrupo { id: dialogoGrupo }
    DialogoRemotos { id: dialogoRemotos }
    DialogoDirectorio { id: dialogoDirectorio }
    DialogoNombre { id: dialogoNombre; espacio: ventana.espacio; ventana: ventana }
    DialogoGuardar { id: dialogoGuardar; espacio: ventana.espacio }
    DialogoAutoria { id: dialogoAutoria; espacio: ventana.espacio; onIrACommit: hash => { ventana.verPestana(ventana.pHistorial); vistaHistorial.elegir(hash, false) } }
    dialogoAjustes: DialogoAjustesStudio {}
}
