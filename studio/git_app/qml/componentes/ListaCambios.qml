// ListaCambios — la pestaña «Cambios» de los detalles: los archivos con su tipo (mono, color semántico), la ruta y
// +/−; doble clic muestra la diferencia; abajo, el mensaje del commit y «Confirmar» (Ctrl+Intro).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    spacing: 0
    readonly property var repos: studio.repositorios
    readonly property string mensaje: campo.text
    signal confirmar()
    signal diferencia(string ruta)
    function enfocar() { campo.forceActiveFocus() }
    function limpiar() { campo.text = "" }

    function colorTipo(tipo) {
        switch (tipo) {
            case "M": case "R": return Kirigami.Theme.neutralTextColor
            case "A": return Kirigami.Theme.positiveTextColor
            case "D": case "U": return Kirigami.Theme.negativeTextColor
            default: return Kirigami.Theme.disabledTextColor
        }
    }

    ListView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.repos.cambios
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        delegate: QQC2.ItemDelegate {
            id: fila
            required property string tipo
            required property string ruta
            required property string detalle
            required property bool conflicto
            width: ListView.view.width
            text: ruta
            onDoubleClicked: raiz.diferencia(ruta)
            QQC2.ToolTip.text: (conflicto ? "En conflicto · " : "") + ruta + " · doble clic: diferencia"
            QQC2.ToolTip.visible: hovered
            Accessible.name: tipo + " " + ruta
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                QQC2.Label {
                    text: fila.tipo
                    font.family: Kirigami.Theme.fixedWidthFont.family
                    font.bold: true
                    color: raiz.colorTipo(fila.tipo)
                    Layout.preferredWidth: Kirigami.Units.gridUnit
                }
                QQC2.Label { text: fila.ruta; Layout.fillWidth: true; elide: Text.ElideMiddle }
                QQC2.Label { text: fila.detalle; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
            }
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 2
            visible: parent.count === 0
            text: raiz.repos.actual ? "Sin cambios" : "Ningún repositorio seleccionado"
            icon.name: "vcs-normal"
        }
    }
    Kirigami.Separator { Layout.fillWidth: true }
    RowLayout {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing
        QQC2.TextField {
            id: campo
            Layout.fillWidth: true
            placeholderText: "Mensaje del commit (Ctrl+Intro)"
            enabled: raiz.repos.hayCambios && !raiz.repos.hayConflictos
            Keys.onPressed: event => { if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && (event.modifiers & Qt.ControlModifier)) { raiz.confirmar(); event.accepted = true } }
            Accessible.name: "Mensaje del commit"
        }
        QQC2.Button {
            text: "Confirmar"
            icon.name: "vcs-commit"
            enabled: campo.enabled && campo.text.trim() !== ""
            onClicked: raiz.confirmar()
        }
    }
}
