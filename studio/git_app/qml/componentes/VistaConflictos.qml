// VistaConflictos — la pestaña «Conflictos» (solo existe cuando los hay): los archivos y qué hacer.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    spacing: 0
    readonly property var repos: studio.repositorios
    Kirigami.InlineMessage {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        visible: true
        type: Kirigami.MessageType.Warning
        text: "Estos archivos tienen conflictos de fusión. Resuélvelos en tu editor y confirma; hasta entonces la sincronización de este repositorio fallará."
        actions: [Kirigami.Action { text: "Abrir terminal aquí"; icon.name: "utilities-terminal"; onTriggered: raiz.repos.abrirTerminal() }]
    }
    ListView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.repos.conflictos
        delegate: QQC2.ItemDelegate {
            required property string ruta
            width: ListView.view.width
            text: ruta
            icon.name: "vcs-conflicting"
        }
    }
}
