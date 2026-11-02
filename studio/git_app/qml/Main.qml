// Main.qml — Git Studio: un espacio de trabajo al estilo Dolphin/Kate sobre GuiComun.VentanaStudio.
// Navegación (filtros por estado y grupos por prefijo de ruta) · tabla de repositorios · detalles del seleccionado
// (Resumen, Cambios con el campo de commit, Historial, Ramas y, solo si hay, Conflictos) · panel inferior (Salida,
// Registro, Resultados) · barra de estado. Informes es una vista alternativa del centro; Clonar y Sincronizar son
// diálogos. Ninguna llamada a git aquí: todo lo hacen los controladores de Python (studio.*).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard
import GuiComun
import "componentes"
import "paginas"

VentanaStudio {
    id: ventana

    readonly property var repos: studio.repositorios
    readonly property var ops: studio.operaciones
    readonly property var registro: studio.acciones
    property bool vistaInformes: false

    title: (repos.actual ? repos.actual + " — " : "") + "Git Studio"
    acciones: registro
    tareas: studio.tareas
    consola: studio.consola
    descripcion: descripcionStudio
    autor: "Edison Achalma (@achalmed)"
    resumen: repos.resumen
    contexto: repos.contexto
    claveAjustes: "ventana"

    function accion(nombre) { return registro.accion(nombre) }

    // ------------------------------------------------------------------ lo que Python pide a la interfaz
    Connections {
        target: studio.interfaz
        function onPedir(nombre, datos) {
            switch (nombre) {
            case "anadir": dialogoAnadir.abrir(); break
            case "clonar": dialogoClonar.abrir(); break
            case "sincronizar": dialogoSincronizar.abrir(false); break
            case "sincronizar_cli": dialogoSincronizar.abrir(true); break
            case "confirmar": ventana.confirmar(); break
            case "quitar": dialogoQuitar.abrir(); break
            case "configurar": dialogoConfigurar.abrir(); break
            case "rama": dialogoRama.abrir(); break
            case "remotos": dialogoRemotos.abrir(); break
            case "conflictos": ventana.irAPestana(4); break
            case "pestana_cambios": ventana.irAPestana(1); break
            case "pestana_historial": ventana.irAPestana(2); break
            case "pestana_ramas": ventana.irAPestana(3); break
            case "informes": ventana.vistaInformes = true; break
            case "actividad": ventana.vistaInformes = true; paginaInformes.consultarActividad(); break
            case "directorio_base": dialogoDirectorio.abrir(); break
            case "filtrar": filtro.forceActiveFocus(); filtro.selectAll(); break
            case "paleta": ventana.paleta.abrir(datos.texto || ""); break
            case "seleccionar_todo": tabla.seleccionarTodo(); break
            case "invertir_seleccion": tabla.invertirSeleccion(); break
            }
        }
    }
    Connections {
        target: ventana.repos
        function onAviso(texto, tipo) { ventana.mensajes.mostrar(texto, tipo) }
        function onIrA(nombre) {
            ventana.vistaInformes = false
            const fila = ventana.repos.filaVisibleDe(nombre)
            if (fila >= 0) { tabla.seleccionarFila(fila, true); tabla.vista.positionViewAtRow(fila, TableView.Contain); ventana.mostrarDetalles = true }
        }
        function onActualCambiado() { if (ventana.repos.actual) detalles.pestanaActual = ventana.repos.hayConflictos ? 4 : (ventana.repos.hayCambios ? 1 : 0) }
    }
    Connections { target: ventana.ops; function onAviso(texto, tipo) { ventana.mensajes.mostrar(texto, tipo) } }
    Connections { target: studio.clonado; function onAviso(texto, tipo) { ventana.mensajes.mostrar(texto, tipo) } }
    Connections {
        target: studio.informes
        function onAviso(texto, tipo) { ventana.mensajes.mostrar(texto, tipo) }
        function onGenerado(ruta) { ventana.mensajes.mostrar("Informe guardado en " + ruta, "positivo", [{ texto: "Abrir", icono: "document-open", ejecutar: () => studio.informes.abrir(ruta) }]) }
    }
    Connections {
        target: ventana.registro
        function onDisparada(nombre, marcada) {
            const columnas = { "ver.col.rama": 1, "ver.col.cambios": 3, "ver.col.ultimo": 6, "ver.col.actividad": 7, "ver.col.ruta": 8, "ver.col.remoto": 9 }
            if (nombre in columnas) tabla.mostrarColumna(columnas[nombre], marcada)
            else if (nombre === "ver.informes") ventana.vistaInformes = marcada
        }
    }
    onVistaInformesChanged: registro.marcar("ver.informes", vistaInformes)
    Shortcut { sequence: "Escape"; enabled: ventana.vistaInformes && !dialogoClonar.visible; onActivated: ventana.vistaInformes = false }

    function irAPestana(i) { ventana.mostrarDetalles = true; detalles.pestanaActual = i }
    function confirmar() {
        const texto = listaCambios.mensaje.trim()
        if (!repos.actual) { ventana.mensajes.mostrar("Selecciona un repositorio para confirmar sus cambios.", "informacion"); return }
        if (!texto) { irAPestana(1); listaCambios.enfocar(); return }
        const error = ops.confirmar(texto)
        if (error) ventana.mensajes.mostrar(error, "error")
        else listaCambios.limpiar()
    }

    // ------------------------------------------------------------------ barra: el filtro
    herramientasExtra: [
        Kirigami.SearchField {
            id: filtro
            Layout.preferredWidth: Kirigami.Units.gridUnit * 14
            placeholderText: "Filtrar (Ctrl+F)"
            onTextChanged: ventana.repos.filtrado.filtrar(text)
            Keys.onEscapePressed: { text = ""; tabla.forceActiveFocus() }
            Keys.onDownPressed: tabla.forceActiveFocus()
            Accessible.name: "Filtrar repositorios"
        }
    ]

    // ------------------------------------------------------------------ navegación
    navegacion: PanelNavegacion {
        actual: ventana.repos.filtro
        secciones: [
            { titulo: "Estado", filas: ventana.repos.filtros },
            { titulo: "Grupos", filas: ventana.repos.grupos }
        ]
        onElegida: nombre => { ventana.repos.fijarFiltro(nombre); ventana.vistaInformes = false }
    }

    // ------------------------------------------------------------------ centro: la tabla o los informes
    centro: StackLayout {
        currentIndex: ventana.vistaInformes ? 1 : 0
        TablaDatos {
            id: tabla
            modelo: ventana.repos.filtrado
            mensajeVacio: ventana.repos.total === 0 ? "No hay repositorios en repos-config.yml: añade uno (Ctrl+N) o clona desde GitHub (Ctrl+Mayús+N)"
                                                    : "Ningún repositorio coincide con el filtro"
            iconoVacio: "folder-git"
            columnas: [
                { ancho: 0, minimo: 9, conIcono: true },
                { ancho: 6, secundaria: true },
                { ancho: 9, semantica: true, conIcono: true },
                { ancho: 5.5 },
                { ancho: 1.8, alinear: "centro", mono: true },
                { ancho: 1.8, alinear: "centro", mono: true },
                { ancho: 12, secundaria: true, estrecho: true },
                { ancho: 5, secundaria: true, estrecho: true },
                { ancho: 14, secundaria: true, visible: false },
                { ancho: 14, secundaria: true, visible: false }
            ]
            onOrdenar: (columna, descendente) => ventana.repos.filtrado.ordenar(columna, descendente)
            onFilaActualCambiada: fila => ventana.repos.fijarActual(fila)
            onSeleccionCambiada: ventana.repos.fijarSeleccion(tabla.filasSeleccionadas())
            onActivada: fila => { ventana.repos.fijarActual(fila); ventana.mostrarDetalles = true }
            onSuprimir: dialogoQuitar.abrir()
            menuContextual: MenuAcciones {
                acciones: ventana.registro
                conAtajos: false
                elementos: [
                    { tipo: "accion", nombre: "repo.obtener" }, { tipo: "accion", nombre: "repo.enviar" }, { tipo: "accion", nombre: "repo.sincronizar" },
                    { tipo: "separador" },
                    { tipo: "accion", nombre: "repo.confirmar" }, { tipo: "accion", nombre: "repo.cambios" }, { tipo: "accion", nombre: "repo.historial" }, { tipo: "accion", nombre: "repo.ramas" },
                    { tipo: "separador" },
                    { tipo: "accion", nombre: "archivo.dolphin" }, { tipo: "accion", nombre: "archivo.terminal" },
                    { tipo: "separador" },
                    { tipo: "accion", nombre: "repo.cambiar_rama" }, { tipo: "accion", nombre: "repo.remotos" }, { tipo: "accion", nombre: "repo.conflictos" },
                    { tipo: "separador" },
                    { tipo: "accion", nombre: "repo.configurar" }, { tipo: "accion", nombre: "repo.habilitar" }, { tipo: "accion", nombre: "repo.quitar" }
                ]
            }
        }
        Informes { id: paginaInformes; onVolver: ventana.vistaInformes = false }
    }

    // ------------------------------------------------------------------ detalles del repositorio actual
    detalles: PanelDetalles {
        id: detalles
        readonly property var d: ventana.repos.detalles
        titulo: d.nombre || ""
        subtitulo: d.ruta || ""
        icono: "folder-git"
        accionesCabecera: [ventana.accion("archivo.dolphin"), ventana.accion("archivo.terminal")]
        pestanas: [
            { titulo: "Resumen" },
            { titulo: "Cambios", contador: ventana.repos.cambios.filas },
            { titulo: "Historial" },
            { titulo: "Ramas" },
            { titulo: "Conflictos", contador: ventana.repos.conflictos.filas, visible: ventana.repos.hayConflictos }
        ]
        mensajeVacio: "Selecciona un repositorio para ver sus detalles"

        QQC2.ScrollView {
            contentWidth: availableWidth
            Kirigami.FormLayout {
                width: parent.width - Kirigami.Units.largeSpacing * 2
                x: Kirigami.Units.largeSpacing
                y: Kirigami.Units.largeSpacing
                QQC2.Label { Kirigami.FormData.label: "Rama:"; text: (detalles.d.rama || "—") + (detalles.d.upstream ? " → " + detalles.d.upstream : ""); elide: Text.ElideMiddle; Layout.fillWidth: true }
                QQC2.Label { Kirigami.FormData.label: "Rama registrada:"; visible: !!detalles.d.rama_registro && detalles.d.rama_registro !== detalles.d.rama; text: detalles.d.rama_registro || ""; color: Kirigami.Theme.neutralTextColor }
                QQC2.Label { Kirigami.FormData.label: "Remoto:"; text: detalles.d.remoto || "—"; elide: Text.ElideMiddle; Layout.fillWidth: true }
                QQC2.Label {
                    Kirigami.FormData.label: "Estado:"
                    text: detalles.d.estado || ""
                    color: tabla.nivelColor(detalles.d.nivel, detalles.d.habilitado)
                }
                QQC2.Label { Kirigami.FormData.label: "Modificados:"; text: (detalles.d.modificados || 0) + " archivos" }
                QQC2.Label { Kirigami.FormData.label: "Sin seguimiento:"; text: String(detalles.d.sin_seguimiento || 0) }
                QQC2.Label { Kirigami.FormData.label: "Por enviar / por traer:"; text: (detalles.d.adelante || 0) + " / " + (detalles.d.atras || 0) }
                QQC2.Label { Kirigami.FormData.label: "Último commit:"; text: detalles.d.ultimo_completo || "—"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                QQC2.Label { Kirigami.FormData.label: "Ramas:"; text: (detalles.d.locales || 0) + " locales · " + (detalles.d.remotas || 0) + " remotas · " + (detalles.d.etiquetas || 0) + " etiquetas" }
                QQC2.Label { Kirigami.FormData.label: "Último análisis:"; text: detalles.d.ultimo_analisis || "nunca"; color: Kirigami.Theme.disabledTextColor }
                QQC2.Label { Kirigami.FormData.label: "Habilitado:"; text: detalles.d.habilitado ? "sí" : "no (no entra en la sincronización)" }
            }
        }
        ListaCambios { id: listaCambios; onConfirmar: ventana.confirmar(); onDiferencia: ruta => dialogoDiferencia.abrir(ruta) }
        ListaHistorial {}
        VistaRamas { onCambiarRama: dialogoRama.abrir() }
        VistaConflictos {}
    }

    // ------------------------------------------------------------------ panel inferior
    inferior: PanelInferior {
        consola: studio.consola
        extras: [{ titulo: "Resultados", componente: compResultados }]
        Connections { target: ventana.ops; function onResumenCambiado() { ventana.inferior.mostrarExtra(0) } }
    }
    Component { id: compResultados; TablaResultados { modelo: ventana.ops.resultados; resumen: ventana.ops.ultimoResumen } }

    // ------------------------------------------------------------------ diálogos
    DialogoAnadir { id: dialogoAnadir }
    DialogoClonar { id: dialogoClonar }
    DialogoSincronizar { id: dialogoSincronizar }
    DialogoConfigurar { id: dialogoConfigurar }
    DialogoRama { id: dialogoRama }
    DialogoRemotos { id: dialogoRemotos }
    DialogoDiferencia { id: dialogoDiferencia }
    DialogoDirectorio { id: dialogoDirectorio }
    Kirigami.PromptDialog {
        id: dialogoQuitar
        title: "Quitar de la lista"
        standardButtons: Kirigami.Dialog.Cancel
        customFooterActions: [Kirigami.Action { text: "Quitar"; icon.name: "list-remove"; onTriggered: { ventana.repos.quitarSeleccion(); dialogoQuitar.close() } }]
        function abrir() {
            const nombres = ventana.repos.seleccion.length ? ventana.repos.seleccion : (ventana.repos.actual ? [ventana.repos.actual] : [])
            if (!nombres.length) { ventana.mensajes.mostrar("Selecciona qué repositorios quitar.", "informacion"); return }
            subtitle = "Se quitan de repos-config.yml (la carpeta no se borra):\n\n" + nombres.join("\n")
            open()
        }
    }
    dialogoAjustes: DialogoAjustesStudio {}
}
