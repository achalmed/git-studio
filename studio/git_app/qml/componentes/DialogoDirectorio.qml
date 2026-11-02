// DialogoDirectorio — «Cambiar el directorio base…»: la carpeta que contiene todos los repositorios del registro.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtQuick.Dialogs
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Directorio base de los repositorios"
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 30
    property string error: ""

    function abrir() { ruta.text = studio.repositorios.directorioBase; error = ""; open() }
    onAccepted: { error = studio.repositorios.fijarDirectorioBase(ruta.text); if (error) open() }

    FolderDialog { id: selector; title: "Directorio base"; onAccepted: ruta.text = selectedFolder.toString().replace("file://", "") }

    ColumnLayout {
        QQC2.Label { text: "Carpeta que contiene una subcarpeta por repositorio (repos-config.yml: base_directory)."; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        RowLayout {
            Layout.fillWidth: true
            QQC2.TextField { id: ruta; Layout.fillWidth: true; onAccepted: dialogo.accept() }
            QQC2.Button { icon.name: "folder"; text: "Elegir…"; onClicked: { selector.currentFolder = "file://" + ruta.text; selector.open() } }
        }
        Kirigami.InlineMessage { Layout.fillWidth: true; visible: dialogo.error !== ""; type: Kirigami.MessageType.Error; text: dialogo.error }
    }
}
