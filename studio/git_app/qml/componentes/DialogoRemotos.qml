// DialogoRemotos — «Administrar remotos…»: los remotos del repositorio actual; añadir y quitar.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Remotos de " + studio.repositorios.actual
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Close
    // el «Cerrar» del pie, sin el icono del tema (en Colloid, un círculo rojo)
    onOpened: { const b = standardButton(Kirigami.Dialog.Close); if (b) b.icon.name = "" }
    padding: 0
    preferredWidth: Kirigami.Units.gridUnit * 34
    preferredHeight: Kirigami.Units.gridUnit * 20
    property string error: ""

    function abrir() {
        if (!studio.repositorios.actual) { ventana.mensajes.mostrar("Selecciona un repositorio.", "informacion"); return }
        nombre.text = "origin"; url.text = ""; error = ""; open()
    }

    ColumnLayout {
        spacing: 0
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: studio.repositorios.remotos
            delegate: QQC2.ItemDelegate {
                id: fila
                required property string nombre
                required property string url
                width: ListView.view.width
                text: nombre
                contentItem: RowLayout {
                    QQC2.Label { text: fila.nombre; font.bold: true; Layout.preferredWidth: Kirigami.Units.gridUnit * 6 }
                    QQC2.Label { text: fila.url; Layout.fillWidth: true; elide: Text.ElideMiddle; color: Kirigami.Theme.disabledTextColor }
                    QQC2.ToolButton { icon.name: "list-remove"; text: "Quitar"; display: QQC2.AbstractButton.IconOnly; QQC2.ToolTip.text: "Quitar el remoto"; QQC2.ToolTip.visible: hovered
                                      onClicked: dialogo.error = studio.repositorios.quitarRemoto(fila.nombre) }
                }
            }
            Kirigami.PlaceholderMessage { anchors.centerIn: parent; width: parent.width - Kirigami.Units.gridUnit * 2; visible: parent.count === 0; text: "Sin remotos"; icon.name: "network-server" }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            QQC2.TextField { id: nombre; placeholderText: "origin"; Layout.preferredWidth: Kirigami.Units.gridUnit * 7 }
            QQC2.TextField { id: url; placeholderText: "git@github.com:usuario/repo.git"; Layout.fillWidth: true }
            QQC2.Button { text: "Añadir"; icon.name: "list-add"; enabled: nombre.text.trim() !== "" && url.text.trim() !== ""
                          onClicked: { dialogo.error = studio.repositorios.anadirRemoto(nombre.text, url.text); if (!dialogo.error) url.text = "" } }
        }
        Kirigami.InlineMessage { Layout.fillWidth: true; Layout.margins: Kirigami.Units.smallSpacing; visible: dialogo.error !== ""; type: Kirigami.MessageType.Error; text: dialogo.error }
    }
}
