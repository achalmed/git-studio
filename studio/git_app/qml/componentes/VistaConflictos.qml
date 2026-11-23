// VistaConflictos — la resolución de conflictos (Fork, Meld): los archivos en conflicto a la izquierda; a la derecha,
// lado a lado, la versión nuestra (la rama actual) y la suya (la que entra), y debajo el archivo con sus marcas,
// **editable aquí mismo** (EditorTexto de gui-comun: se guarda con Ctrl+S o «Guardar», nunca solo; no pisa un cambio
// hecho fuera). «Usar la nuestra», «usar la suya», abrir en el editor del escritorio y «marcar resuelto» (guarda antes
// lo editado y solo si no quedan marcas); arriba, abortar la fusión o el cherry-pick.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz

    property var espacio
    property var ventana
    property string ruta: ""
    property var v: ({})
    spacing: 0

    function elegir(r) {
        if (resultado.modificado && r !== raiz.ruta && raiz.ruta !== "") guardar()       // no se pierde lo editado al cambiar de archivo
        raiz.ruta = r; raiz.v = r ? espacio.versiones(r) : ({})
        if (r) Qt.callLater(resultado.cargar)
    }
    // guarda lo editado en el archivo del árbol (Ctrl+S); devuelve verdadero si quedó guardado
    function guardar() {
        if (!raiz.ruta || !resultado.modificado) return true
        let e = resultado.guardar(false)
        if (e === "externo") {
            ventana.confirmar({ titulo: "El archivo cambió fuera de la ventana", operacion: "escritura", operacionTexto: "Escritura",
                                consecuencias: "«" + raiz.ruta + "» se modificó en el disco después de abrirlo aquí. Guardar lo sustituye por lo que se ve en el editor.",
                                textoAceptar: "Guardar igualmente", icono: "document-save" },
                              () => { resultado.guardar(true); raiz.v = raiz.espacio.versiones(raiz.ruta) })
            return false
        }
        if (e) { ventana.notificar(e, "error"); return false }
        raiz.v = raiz.espacio.versiones(raiz.ruta)
        return true
    }
    function marcar() {
        if (!guardar()) return
        const e = raiz.espacio.marcarResuelto(raiz.ruta)
        if (e) raiz.ventana.notificar(e, "aviso")
    }
    // tras releer: el elegido si sigue en conflicto; si no, el primero que quede (o nada)
    function refrescar() {
        const lista = raiz.espacio.rutasConflicto
        raiz.elegir(lista.indexOf(raiz.ruta) >= 0 ? raiz.ruta : (lista.length ? lista[0] : ""))
    }
    Connections { target: raiz.espacio; function onCambiado() { raiz.refrescar() } }
    Component.onCompleted: refrescar()

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        visible: raiz.espacio.estado.fusion === true || raiz.espacio.conflictos.filas > 0
        type: Kirigami.MessageType.Warning
        id: avisoConflicto
        readonly property string que: raiz.espacio.estado.cherryPick ? "el cherry-pick" : "la fusión"
        text: raiz.espacio.conflictos.filas > 0
              ? raiz.espacio.conflictos.filas + " archivo(s) en conflicto al " + (raiz.espacio.estado.cherryPick ? "copiar " : "fusionar ") + "«" + (raiz.espacio.estado.suya || "") + "» en «" + (raiz.espacio.estado.nuestra || raiz.espacio.estado.rama || "") + "». Resuelva cada uno y confirme."
              : (raiz.espacio.estado.cherryPick ? "El cherry-pick" : "La fusión") + " está en curso: no quedan conflictos; confirme para terminar."
        actions: [Kirigami.Action {
            text: "Abortar " + avisoConflicto.que + "…"; icon.name: "dialog-cancel"
            visible: raiz.espacio.estado.fusion === true
            onTriggered: studio.acciones.ejecutar("rama.abortar")
        }]
    }

    QQC2.SplitView {
        handle: Divisor {}
        Layout.fillWidth: true
        Layout.fillHeight: true
        orientation: Qt.Horizontal

        ListView {
            id: lista
            QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 16
            clip: true
            model: raiz.espacio.conflictos
            Accessible.name: "Archivos en conflicto"
            delegate: QQC2.ItemDelegate {
                id: conflicto
                required property string ruta
                width: ListView.view.width
                text: ruta
                highlighted: ruta === raiz.ruta
                hoverEnabled: true
                leftInset: Kirigami.Units.smallSpacing / 2
                rightInset: Kirigami.Units.smallSpacing / 2
                leftPadding: Kirigami.Units.largeSpacing
                background: FondoSeleccion { elegida: conflicto.highlighted; sobre: conflicto.hovered; pulsada: conflicto.pressed; foco: conflicto.visualFocus }
                // el archivo en conflicto: su etiqueta negativa y el nombre (antes, un círculo naranja a todo color)
                contentItem: RowLayout {
                    spacing: Kirigami.Units.smallSpacing
                    EtiquetaNivel { text: "U"; nivel: "negativo"; Accessible.name: "en conflicto" }
                    QQC2.Label { text: conflicto.ruta; elide: Text.ElideMiddle; Layout.fillWidth: true; font.weight: conflicto.highlighted ? Font.DemiBold : Font.Normal }
                }
                onClicked: raiz.elegir(ruta)
            }
            Kirigami.PlaceholderMessage { anchors.centerIn: parent; width: parent.width - Kirigami.Units.gridUnit * 2; visible: lista.count === 0; text: "Sin conflictos"; icon.name: "checkmark" }
        }

        ColumnLayout {
            QQC2.SplitView.fillWidth: true
            spacing: 0
            visible: raiz.ruta !== ""
            QQC2.ToolBar {
                Layout.fillWidth: true
                RowLayout {
                    anchors.fill: parent
                    QQC2.Label { text: raiz.ruta; font.bold: true; elide: Text.ElideMiddle; Layout.fillWidth: true }
                    QQC2.ToolButton { text: "Usar la nuestra"; icon.name: "go-previous"; display: QQC2.AbstractButton.TextBesideIcon; onClicked: raiz.espacio.usarVersion(raiz.ruta, "ours") }
                    QQC2.ToolButton { text: "Usar la suya"; icon.name: "go-next"; display: QQC2.AbstractButton.TextBesideIcon; onClicked: raiz.espacio.usarVersion(raiz.ruta, "theirs") }
                    QQC2.ToolButton { text: "Abrir fuera"; icon.name: "document-open"; display: QQC2.AbstractButton.TextBesideIcon; onClicked: raiz.ventana.escritorio.abrirConAplicacion(raiz.espacio.rutaAbsoluta(raiz.ruta)); QQC2.ToolTip.text: "En el editor del escritorio"; QQC2.ToolTip.visible: hovered }
                    QQC2.ToolButton {
                        text: "Marcar resuelto"; icon.name: "dialog-ok-apply"; display: QQC2.AbstractButton.TextBesideIcon
                        onClicked: raiz.marcar()
                    }
                }
            }
            QQC2.SplitView {
                handle: Divisor { vertical: true }
                Layout.fillWidth: true
                Layout.fillHeight: true
                orientation: Qt.Vertical
                RowLayout {
                    QQC2.SplitView.fillHeight: true
                    spacing: 0
                    ColumnLayout {
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; spacing: 0
                        Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Nuestra · " + (raiz.v.nombreNuestra || "") }
                        VistaTexto { Layout.fillWidth: true; Layout.fillHeight: true; texto: raiz.v.nuestra || ""; mensajeVacio: "No existe en nuestra rama"; nombreAccesible: "Versión nuestra" }
                    }
                    Kirigami.Separator { Layout.fillHeight: true }
                    ColumnLayout {
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; spacing: 0
                        Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Suya · " + (raiz.v.nombreSuya || "") }
                        VistaTexto { Layout.fillWidth: true; Layout.fillHeight: true; texto: raiz.v.suya || ""; mensajeVacio: "No existe en la otra rama"; nombreAccesible: "Versión suya" }
                    }
                }
                ColumnLayout {
                    QQC2.SplitView.preferredHeight: Kirigami.Units.gridUnit * 14
                    spacing: 0
                    RowLayout {
                        Layout.fillWidth: true
                        Kirigami.ListSectionHeader {
                            Layout.fillWidth: true
                            text: "El resultado, editable" + (raiz.v.marcas ? " (quedan marcas de conflicto)" : " (sin marcas)") + (resultado.modificado ? " · sin guardar" : "")
                        }
                        QQC2.ToolButton {
                            text: "Guardar"; icon.name: "document-save"; display: QQC2.AbstractButton.TextBesideIcon
                            enabled: resultado.modificado
                            onClicked: raiz.guardar()
                            QQC2.ToolTip.text: "Guardar lo editado en el archivo (Ctrl+S)"; QQC2.ToolTip.visible: hovered
                        }
                        QQC2.ToolButton { text: "Releer del disco"; icon.name: "view-refresh"; display: QQC2.AbstractButton.IconOnly; Accessible.name: text; onClicked: { resultado.recargarDesdeDisco(); raiz.v = raiz.espacio.versiones(raiz.ruta) } }
                    }
                    EditorTexto {
                        id: resultado
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        controlador: raiz.espacio.editorConflictos
                        ruta: raiz.v.rutaAbsoluta || ""
                        definicion: raiz.ruta ? raiz.espacio.editorConflictos.definicionDe(raiz.ruta) : ""
                        Accessible.name: "El resultado de " + raiz.ruta + ", editable"
                    }
                }
            }
        }
        Kirigami.PlaceholderMessage {
            QQC2.SplitView.fillWidth: true
            visible: raiz.ruta === ""
            text: raiz.espacio.conflictos.filas ? "Elija un archivo en conflicto" : "No hay conflictos"
            icon.name: "vcs-conflicting"
        }
    }
}
