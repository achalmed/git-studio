// VistaCambios — la pestaña Cambios del repositorio: a la izquierda lo no preparado y lo preparado (por archivo) y el
// editor del commit; a la derecha la diferencia lado a lado del archivo elegido (VistaComparacion de gui-comun), por
// trozos (preparar, quitar, descartar) y por líneas sueltas: un clic elige una línea cambiada (Ctrl suma, Mayús un
// rango) y la barra de arriba prepara, quita o descarta solo esas. Descartar es una eliminación: siempre se confirma, y
// un archivo nuevo va a la papelera.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.SplitView {
    handle: Divisor {}
    id: raiz

    property var espacio
    property var ventana                     // para confirmar() y escritorio
    readonly property alias editor: editor
    readonly property alias comparacion: comparacion
    signal autoria(string ruta)
    orientation: Qt.Horizontal

    function confirmarCommit() {
        if (!editor.puede) { editor.enfocar(); return }
        const error = espacio.confirmar(editor.resumen, editor.cuerpo, editor.amend, editor.prepararTodo)
        if (error) ventana.notificar(error, "aviso")
    }
    function pedirDescartar(ruta) {
        ventana.confirmar({ titulo: "Descartar los cambios de " + ruta, operacion: "eliminacion", operacionTexto: "Eliminación",
                            consecuencias: "Los cambios no preparados de «" + ruta + "» se pierden y el archivo vuelve a como está en el índice. Si es un archivo nuevo sin seguimiento, va a la papelera.",
                            textoAceptar: "Descartar", icono: "edit-undo", destructiva: true },
                          () => espacio.descartar(ruta))
    }
    function pedirDescartarLineas(filas) {
        const ruta = espacio.diferencia.ruta
        ventana.confirmar({ titulo: "Descartar " + filas.length + " línea(s) de " + ruta, operacion: "eliminacion", operacionTexto: "Eliminación",
                            consecuencias: "Las líneas elegidas vuelven a como están en el índice; lo cambiado en ellas se pierde. El resto del archivo no se toca.",
                            textoAceptar: "Descartar las líneas", icono: "edit-undo", destructiva: true },
                          () => { if (espacio.descartarLineas(filas)) comparacion.limpiarSeleccion() })
    }
    function pedirDescartarTrozo(i) {
        const ruta = espacio.diferencia.ruta
        ventana.confirmar({ titulo: "Descartar el trozo " + (i + 1) + " de " + ruta, operacion: "eliminacion", operacionTexto: "Eliminación",
                            consecuencias: "Las líneas de ese trozo vuelven a como están en el índice; lo cambiado en él se pierde.",
                            textoAceptar: "Descartar el trozo", icono: "edit-undo", destructiva: true },
                          () => espacio.descartarTrozo(i))
    }

    Connections { target: raiz.espacio; function onConfirmado() { editor.limpiar() } }

    ColumnLayout {
        QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 22
        QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 14
        spacing: 0
        QQC2.SplitView {
            handle: Divisor { vertical: true }
            Layout.fillWidth: true
            Layout.fillHeight: true
            orientation: Qt.Vertical
            ListaArchivos {
                id: noPreparados
                QQC2.SplitView.fillHeight: true
                QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 4
                titulo: "No preparados"
                modelo: raiz.espacio.noPreparados
                rutaActual: raiz.espacio.diferencia.preparado ? "" : raiz.espacio.diferencia.ruta
                onElegido: ruta => raiz.espacio.verArchivo(ruta, false)
                onAccion: ruta => raiz.espacio.preparar(ruta)
                onTodo: raiz.espacio.prepararTodo()
                onDescartar: ruta => raiz.pedirDescartar(ruta)
                menuContextual: menuArchivo
            }
            ListaArchivos {
                id: preparados
                QQC2.SplitView.preferredHeight: Kirigami.Units.gridUnit * 9
                QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 4
                titulo: "Preparados"
                preparados: true
                modelo: raiz.espacio.preparados
                rutaActual: raiz.espacio.diferencia.preparado ? raiz.espacio.diferencia.ruta : ""
                onElegido: ruta => raiz.espacio.verArchivo(ruta, true)
                onAccion: ruta => raiz.espacio.quitar(ruta)
                onTodo: raiz.espacio.quitarTodo()
                menuContextual: menuArchivo
            }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        EditorCommit {
            id: editor
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            espacio: raiz.espacio
            preparados: raiz.espacio.preparados.filas
            noPreparados: raiz.espacio.noPreparados.filas
            conflictos: raiz.espacio.conflictos.filas > 0
            onConfirmar: raiz.confirmarCommit()
        }
    }

    ColumnLayout {
        QQC2.SplitView.fillWidth: true
        spacing: 0
        // las líneas elegidas: prepararlas, quitarlas o descartarlas sin tocar el resto del trozo
        QQC2.ToolBar {
            Layout.fillWidth: true
            visible: comparacion.filasElegidas.length > 0
            RowLayout {
                anchors.fill: parent
                QQC2.Label { text: comparacion.filasElegidas.length + (comparacion.filasElegidas.length === 1 ? " línea elegida" : " líneas elegidas"); Layout.fillWidth: true }
                QQC2.ToolButton {
                    visible: !raiz.espacio.diferencia.preparado
                    text: "Preparar las líneas"; icon.name: "list-add"; display: QQC2.AbstractButton.TextBesideIcon
                    onClicked: if (raiz.espacio.prepararLineas(comparacion.filasElegidas)) comparacion.limpiarSeleccion()
                }
                QQC2.ToolButton {
                    visible: !raiz.espacio.diferencia.preparado
                    text: "Descartar las líneas…"; icon.name: "edit-undo"; display: QQC2.AbstractButton.TextBesideIcon
                    onClicked: raiz.pedirDescartarLineas(comparacion.filasElegidas)
                }
                QQC2.ToolButton {
                    visible: raiz.espacio.diferencia.preparado
                    text: "Quitar las líneas del índice"; icon.name: "list-remove"; display: QQC2.AbstractButton.TextBesideIcon
                    onClicked: if (raiz.espacio.quitarLineas(comparacion.filasElegidas)) comparacion.limpiarSeleccion()
                }
                QQC2.ToolButton { text: "Soltar"; icon.name: "edit-clear"; display: QQC2.AbstractButton.IconOnly; Accessible.name: "Soltar la selección"; onClicked: comparacion.limpiarSeleccion() }
            }
        }
        VistaComparacion {
            id: comparacion
            Layout.fillWidth: true
            Layout.fillHeight: true
            diferencia: raiz.espacio.diferencia
            seleccionable: !raiz.espacio.diferencia.nuevo
            nombreAccesible: "Diferencia"
            accionesTrozo: raiz.espacio.diferencia.preparado
                           ? [{ clave: "quitar", texto: "Quitar trozo", icono: "list-remove", accesible: "Quitar del índice el trozo" }]
                           : [{ clave: "preparar", texto: "Preparar trozo", icono: "list-add" },
                              { clave: "descartar", texto: "Descartar", icono: "edit-undo", accesible: "Descartar el trozo", noEnNuevo: true }]
            mensajeVacio: raiz.espacio.cuantosCambios ? "Elija un archivo para ver su diferencia" : "El árbol de trabajo está limpio"
            onTrozoPedido: (clave, i) => {
                if (clave === "preparar") raiz.espacio.prepararTrozo(i)
                else if (clave === "quitar") raiz.espacio.quitarTrozo(i)
                else raiz.pedirDescartarTrozo(i)
            }
        }
    }

    QQC2.Menu {
        id: menuArchivo
        property string ruta: ""
        QQC2.MenuItem { text: "Abrir en " + raiz.espacio.nombreEditor; icon.name: "document-edit"; visible: raiz.espacio.hayEditor; height: visible ? implicitHeight : 0; onTriggered: raiz.espacio.abrirArchivoEnEditor(menuArchivo.ruta) }
        QQC2.MenuItem { text: "Abrir con su aplicación"; icon.name: "document-open"; onTriggered: raiz.ventana.escritorio.abrirConAplicacion(raiz.espacio.rutaAbsoluta(menuArchivo.ruta)) }
        QQC2.MenuItem { text: "Mostrar en Dolphin"; icon.name: "system-file-manager"; onTriggered: raiz.ventana.escritorio.mostrarEnDolphin(raiz.espacio.rutaAbsoluta(menuArchivo.ruta)) }
        QQC2.MenuItem { text: "Autoría (blame)…"; icon.name: "view-history"; onTriggered: raiz.autoria(menuArchivo.ruta) }
        QQC2.MenuSeparator {}
        QQC2.MenuItem { text: "Descartar los cambios…"; icon.name: "edit-undo"; enabled: !raiz.espacio.diferencia.preparado; onTriggered: raiz.pedirDescartar(menuArchivo.ruta) }
    }
}
