// DialogoRama — «Cambiar de rama…»: las ramas locales del repositorio actual, o una nueva.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Cambiar de rama"
    standardButtons: Kirigami.Dialog.Cancel
    padding: 0
    preferredWidth: Kirigami.Units.gridUnit * 28
    preferredHeight: Kirigami.Units.gridUnit * 24
    property string elegida: ""
    property string error: ""
    customFooterActions: [
        Kirigami.Action { text: "Crear y cambiar"; icon.name: "list-add"; enabled: nueva.text.trim() !== ""; onTriggered: dialogo.aplicar(studio.repositorios.crearRama(nueva.text)) },
        Kirigami.Action { text: "Cambiar"; icon.name: "vcs-branch"; enabled: dialogo.elegida !== ""; onTriggered: dialogo.aplicar(studio.repositorios.cambiarRama(dialogo.elegida)) }
    ]

    function abrir() {
        if (!studio.repositorios.actual) { ventana.mensajes.mostrar("Selecciona un repositorio.", "informacion"); return }
        elegida = ""; nueva.text = ""; error = ""; open()
    }
    function aplicar(resultado) {
        error = resultado
        if (!resultado) { close(); ventana.mensajes.mostrar("Rama cambiada en " + studio.repositorios.actual + ".", "positivo") }
    }

    ColumnLayout {
        spacing: 0
        ListView {
            id: lista
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: studio.repositorios.ramas
            delegate: QQC2.RadioDelegate {
                required property string nombre
                required property string tipo
                required property bool actual
                visible: tipo === "local"
                height: visible ? implicitHeight : 0
                width: ListView.view.width
                text: nombre + (actual ? "  (actual)" : "")
                checked: dialogo.elegida === nombre
                enabled: !actual
                onClicked: dialogo.elegida = nombre
            }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            QQC2.Label { text: "Nueva rama:" }
            QQC2.TextField { id: nueva; Layout.fillWidth: true; placeholderText: "wip/2026-11-01-tema" }
        }
        Kirigami.InlineMessage { Layout.fillWidth: true; Layout.margins: Kirigami.Units.smallSpacing; visible: dialogo.error !== ""; type: Kirigami.MessageType.Error; text: dialogo.error }
    }
}
