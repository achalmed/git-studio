// TablaResultados — la pestaña «Resultados» del panel inferior: el resultado por repositorio de la última
// operación (lo que era la tabla de la página Sincronizar), con el resumen arriba.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    property var modelo
    property string resumen: ""
    spacing: 0
    QQC2.Label {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        visible: raiz.resumen !== ""
        text: raiz.resumen
        elide: Text.ElideRight
    }
    Kirigami.Separator { Layout.fillWidth: true; visible: raiz.resumen !== "" }
    ListView {
        id: lista
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.modelo
        QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
        // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
        readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
        delegate: QQC2.ItemDelegate {
            id: fila
            required property string repo
            required property string resultado
            required property string detalle
            required property string nivel
            width: ListView.view.anchoFila
            text: repo
            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing
                QQC2.Label { text: fila.repo; Layout.preferredWidth: Kirigami.Units.gridUnit * 14; elide: Text.ElideMiddle }
                QQC2.Label {
                    text: fila.resultado
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 8
                    color: fila.nivel === "positivo" ? Kirigami.Theme.positiveTextColor : fila.nivel === "negativo" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.neutralTextColor
                }
                QQC2.Label { text: fila.detalle; Layout.fillWidth: true; elide: Text.ElideRight; color: Kirigami.Theme.disabledTextColor }
            }
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 2
            visible: lista.count === 0
            text: "Aquí aparece el resultado por repositorio de la última operación"
            icon.name: "view-list-details"
        }
    }
}
