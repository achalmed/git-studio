// VistaRamas — la pestaña «Ramas»: locales, remotas y etiquetas por secciones; la actual, marcada; doble clic en una
// local la activa; abajo, «Cambiar de rama…».
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    spacing: 0
    signal cambiarRama()
    readonly property var repos: studio.repositorios

    ListView {
        id: lista
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.repos.ramas
        section.property: "tipo"
        section.delegate: Kirigami.ListSectionHeader {
            required property string section
            width: ListView.view.width
            text: section === "local" ? "Locales" : section === "remota" ? "Remotas" : "Etiquetas"
        }
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        delegate: QQC2.ItemDelegate {
            id: fila
            required property string nombre
            required property string tipo
            required property bool actual
            width: ListView.view.width
            text: nombre
            icon.name: tipo === "etiqueta" ? "tag" : "vcs-branch"
            font.bold: actual
            onDoubleClicked: if (tipo === "local" && !actual) { const e = raiz.repos.cambiarRama(nombre); if (e) ventana.mensajes.mostrar(e, "error") }
            QQC2.ToolTip.text: tipo === "local" ? (actual ? "Rama actual" : "Doble clic: cambiar a esta rama") : nombre
            QQC2.ToolTip.visible: hovered
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                Kirigami.Icon { source: fila.icon.name; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
                QQC2.Label { text: fila.nombre; Layout.fillWidth: true; elide: Text.ElideMiddle; font.bold: fila.actual }
                Kirigami.Icon { visible: fila.actual; source: "checkmark"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
            }
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 2
            visible: lista.count === 0
            text: raiz.repos.actual ? "Sin ramas" : "Ningún repositorio seleccionado"
            icon.name: "vcs-branch"
        }
    }
    Kirigami.Separator { Layout.fillWidth: true }
    RowLayout {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        Item { Layout.fillWidth: true }
        QQC2.Button { text: "Cambiar de rama…"; icon.name: "vcs-branch"; enabled: raiz.repos.actual !== ""; onClicked: raiz.cambiarRama() }
    }
}
