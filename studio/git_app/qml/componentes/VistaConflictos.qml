// VistaConflictos — la resolución de conflictos (Fork, Meld): los archivos en conflicto a la izquierda; a la derecha,
// lado a lado, la versión nuestra (la rama actual) y la suya (la que entra), y debajo cómo está ahora el archivo con sus
// marcas. «Usar la nuestra», «usar la suya», abrir en el editor del escritorio y «marcar resuelto» (solo si no quedan
// marcas); arriba, abortar la fusión.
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

    function elegir(r) { raiz.ruta = r; raiz.v = r ? espacio.versiones(r) : ({}) }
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
        text: raiz.espacio.conflictos.filas > 0
              ? raiz.espacio.conflictos.filas + " archivo(s) en conflicto al fusionar «" + (raiz.espacio.estado.suya || "") + "» en «" + (raiz.espacio.estado.nuestra || raiz.espacio.estado.rama || "") + "». Resuelva cada uno y confirme."
              : "La fusión está en curso: no quedan conflictos; confirme para terminarla."
        actions: [Kirigami.Action {
            text: "Abortar la fusión…"; icon.name: "dialog-cancel"
            visible: raiz.espacio.estado.fusion === true
            onTriggered: studio.acciones.ejecutar("rama.abortar")
        }]
    }

    QQC2.SplitView {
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
                required property string ruta
                width: ListView.view.width
                text: ruta
                icon.name: "vcs-conflicting"
                highlighted: ruta === raiz.ruta
                onClicked: raiz.elegir(ruta)
            }
            Kirigami.PlaceholderMessage { anchors.centerIn: parent; width: parent.width - Kirigami.Units.gridUnit * 2; visible: lista.count === 0; text: "Sin conflictos"; icon.name: "vcs-normal" }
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
                    QQC2.ToolButton { text: "Abrir en el editor"; icon.name: "document-edit"; display: QQC2.AbstractButton.TextBesideIcon; onClicked: raiz.ventana.escritorio.abrirConAplicacion(raiz.espacio.rutaAbsoluta(raiz.ruta)) }
                    QQC2.ToolButton {
                        text: "Marcar resuelto"; icon.name: "dialog-ok-apply"; display: QQC2.AbstractButton.TextBesideIcon
                        onClicked: { const e = raiz.espacio.marcarResuelto(raiz.ruta); if (e) raiz.ventana.notificar(e, "aviso") }
                    }
                }
            }
            QQC2.SplitView {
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
                    QQC2.SplitView.preferredHeight: Kirigami.Units.gridUnit * 9
                    spacing: 0
                    Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Ahora en el árbol de trabajo" + (raiz.v.marcas ? " (con marcas de conflicto)" : "") }
                    VistaTexto { Layout.fillWidth: true; Layout.fillHeight: true; texto: raiz.v.resultado || ""; definicion: "Diff"; nombreAccesible: "El archivo con sus marcas" }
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
