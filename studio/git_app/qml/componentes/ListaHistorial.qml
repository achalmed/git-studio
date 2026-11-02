// ListaHistorial — la pestaña «Historial»: hash (mono, tenue), mensaje, hace cuánto; autor y fecha en la ayuda.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ListView {
    id: lista
    clip: true
    model: studio.repositorios.historial
    QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
    delegate: QQC2.ItemDelegate {
        id: fila
        required property string hash
        required property string mensaje
        required property string hace
        required property string autor
        required property string fecha
        width: ListView.view.width
        text: mensaje
        QQC2.ToolTip.text: hash + " · " + autor + " · " + fecha
        QQC2.ToolTip.visible: hovered
        contentItem: RowLayout {
            spacing: Kirigami.Units.smallSpacing
            QQC2.Label { text: fila.hash; font.family: Kirigami.Theme.fixedWidthFont.family; color: Kirigami.Theme.disabledTextColor }
            QQC2.Label { text: fila.mensaje; Layout.fillWidth: true; elide: Text.ElideRight }
            QQC2.Label { text: fila.hace; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
        }
    }
    Kirigami.PlaceholderMessage {
        anchors.centerIn: parent
        width: parent.width - Kirigami.Units.gridUnit * 2
        visible: lista.count === 0
        text: studio.repositorios.actual ? "Sin commits" : "Ningún repositorio seleccionado"
        icon.name: "view-history"
    }
}
