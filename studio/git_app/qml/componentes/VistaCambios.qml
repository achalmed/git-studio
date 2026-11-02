// VistaCambios — la pestaña Cambios del repositorio: a la izquierda lo no preparado y lo preparado (por archivo) y el
// editor del commit; a la derecha la diferencia lado a lado del archivo elegido, por trozos (preparar, quitar,
// descartar). Descartar es una eliminación: siempre se confirma, y un archivo nuevo va a la papelera.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.SplitView {
    id: raiz

    property var espacio
    property var ventana                     // para confirmar() y escritorio
    readonly property alias editor: editor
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

    VistaDiferencia {
        QQC2.SplitView.fillWidth: true
        diferencia: raiz.espacio.diferencia
        modo: raiz.espacio.diferencia.preparado ? "preparado" : "no_preparado"
        mensajeVacio: raiz.espacio.cuantosCambios ? "Elija un archivo para ver su diferencia" : "El árbol de trabajo está limpio"
        onPreparar: i => raiz.espacio.prepararTrozo(i)
        onQuitar: i => raiz.espacio.quitarTrozo(i)
        onDescartar: i => raiz.pedirDescartarTrozo(i)
    }

    QQC2.Menu {
        id: menuArchivo
        property string ruta: ""
        QQC2.MenuItem { text: "Abrir con su aplicación"; icon.name: "document-open"; onTriggered: raiz.ventana.escritorio.abrirConAplicacion(raiz.espacio.rutaAbsoluta(menuArchivo.ruta)) }
        QQC2.MenuItem { text: "Mostrar en Dolphin"; icon.name: "system-file-manager"; onTriggered: raiz.ventana.escritorio.mostrarEnDolphin(raiz.espacio.rutaAbsoluta(menuArchivo.ruta)) }
        QQC2.MenuSeparator {}
        QQC2.MenuItem { text: "Descartar los cambios…"; icon.name: "edit-undo"; enabled: !raiz.espacio.diferencia.preparado; onTriggered: raiz.pedirDescartar(menuArchivo.ruta) }
    }
}
