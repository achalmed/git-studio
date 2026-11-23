// ListaArchivos — una lista de archivos con cambios (no preparados, preparados o en conflicto), como en Fork o Kate:
// el tipo (M A D R ? U) con su color semántico, el nombre y su carpeta; el botón de la fila prepara o quita; Intro hace
// lo mismo y Supr descarta (solo los no preparados). Elegir una fila muestra su diferencia.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz

    property string titulo: ""
    property var modelo
    property bool preparados: false
    property string iconoAccion: preparados ? "list-remove" : "list-add"
    property string textoAccion: preparados ? "Quitar del índice" : "Preparar"
    property string textoTodo: preparados ? "Quitar todo" : "Preparar todo"
    property string rutaActual: ""
    property var menuContextual: null
    signal elegido(string ruta)
    signal accion(string ruta)
    signal todo()
    signal descartar(string ruta)

    spacing: 0
    readonly property alias vista: lista

    function colorTipo(tipo) {
        switch (tipo) {
            case "M": case "R": case "C": return Kirigami.Theme.neutralTextColor
            case "A": return Kirigami.Theme.positiveTextColor
            case "D": case "U": return Kirigami.Theme.negativeTextColor
            default: return Kirigami.Theme.disabledTextColor
        }
    }
    function nombreTipo(tipo) {
        return { "M": "modificado", "A": "añadido", "D": "borrado", "R": "renombrado", "C": "copiado", "?": "nuevo, sin seguimiento", "U": "en conflicto", "T": "cambio de tipo" }[tipo] || tipo
    }

    Kirigami.ListSectionHeader {
        Layout.fillWidth: true
        text: raiz.titulo + " (" + (raiz.modelo ? raiz.modelo.filas : 0) + ")"
        QQC2.ToolButton {
            visible: raiz.modelo && raiz.modelo.filas > 0
            text: raiz.textoTodo
            icon.name: raiz.preparados ? "list-remove" : "list-add"
            display: QQC2.AbstractButton.TextBesideIcon
            onClicked: raiz.todo()
            Accessible.name: raiz.textoTodo
        }
    }
    ListView {
        id: lista
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.modelo
        currentIndex: -1
        keyNavigationEnabled: true
        activeFocusOnTab: true
        QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
        // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
        readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
        Accessible.name: raiz.titulo
        Keys.onReturnPressed: if (currentItem) raiz.accion(currentItem.ruta)
        Keys.onEnterPressed: if (currentItem) raiz.accion(currentItem.ruta)
        Keys.onDeletePressed: if (currentItem && !raiz.preparados) raiz.descartar(currentItem.ruta)
        onCurrentIndexChanged: if (currentItem) raiz.elegido(currentItem.ruta)
        delegate: QQC2.ItemDelegate {
            id: fila
            required property int index
            required property string ruta
            required property string tipo
            required property string nombre
            required property string carpeta
            required property string origen
            width: ListView.view.anchoFila
            highlighted: ruta === raiz.rutaActual
            hoverEnabled: true
            leftInset: Kirigami.Units.smallSpacing / 2
            rightInset: Kirigami.Units.smallSpacing / 2
            topInset: 1
            bottomInset: 1
            leftPadding: Kirigami.Units.largeSpacing
            background: FondoSeleccion { elegida: fila.highlighted; sobre: fila.hovered; pulsada: fila.pressed; foco: fila.visualFocus }
            onClicked: { lista.currentIndex = index; lista.forceActiveFocus(); raiz.elegido(ruta) }
            onDoubleClicked: raiz.accion(ruta)
            TapHandler { acceptedButtons: Qt.RightButton; onTapped: { lista.currentIndex = fila.index; raiz.elegido(fila.ruta); if (raiz.menuContextual) { raiz.menuContextual.ruta = fila.ruta; raiz.menuContextual.popup() } } }
            Accessible.name: nombreTipo(tipo) + ": " + ruta
            QQC2.ToolTip.text: ruta + (origen ? " (antes " + origen + ")" : "") + " · " + raiz.nombreTipo(tipo)
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                // el tipo como plaquita: la letra sobre un tinte de su color (antes, un carácter suelto)
                Rectangle {
                    Layout.preferredWidth: Kirigami.Units.gridUnit
                    Layout.preferredHeight: Kirigami.Units.gridUnit
                    Layout.alignment: Qt.AlignVCenter
                    radius: Kirigami.Units.cornerRadius
                    color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, raiz.colorTipo(fila.tipo), 0.18)
                    border.width: 1
                    border.color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, raiz.colorTipo(fila.tipo), 0.45)
                    QQC2.Label {
                        anchors.centerIn: parent
                        text: fila.tipo
                        font.family: Kirigami.Theme.fixedWidthFont.family
                        font.pointSize: Kirigami.Theme.smallFont.pointSize
                        font.bold: true
                        color: raiz.colorTipo(fila.tipo)
                        Accessible.ignored: true
                    }
                }
                QQC2.Label { text: fila.nombre; elide: Text.ElideMiddle; Layout.fillWidth: true }
                QQC2.Label { text: fila.carpeta; elide: Text.ElideLeft; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; Layout.maximumWidth: Kirigami.Units.gridUnit * 8 }
                QQC2.ToolButton {
                    icon.name: raiz.iconoAccion
                    text: raiz.textoAccion
                    display: QQC2.AbstractButton.IconOnly
                    QQC2.ToolTip.text: raiz.textoAccion + " (Intro)"
                    QQC2.ToolTip.visible: hovered
                    Accessible.name: raiz.textoAccion + " " + fila.ruta
                    onClicked: raiz.accion(fila.ruta)
                }
            }
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 2
            visible: lista.count === 0
            text: raiz.preparados ? "Nada preparado" : "Sin cambios"
            explanation: raiz.preparados ? "Prepare archivos o trozos para el próximo commit" : ""
            icon.name: raiz.preparados ? "vcs-added" : "vcs-normal"
        }
    }
}
