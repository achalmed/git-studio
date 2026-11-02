// DialogoConfigurar — «Configurar repositorio…»: rama registrada y si entra en la sincronización.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Configurar repositorio"
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 28
    property var d: ({})
    property string error: ""

    function abrir() {
        d = studio.repositorios.detalles
        if (!d.nombre) { ventana.mensajes.mostrar("Selecciona un repositorio.", "informacion"); return }
        rama.text = d.rama_registro || "main"; habilitado.checked = d.habilitado; error = ""; open()
    }
    onAccepted: { error = studio.repositorios.configurar(d.nombre, rama.text, habilitado.checked); if (error) open() }

    Kirigami.FormLayout {
        QQC2.Label { Kirigami.FormData.label: "Repositorio:"; text: dialogo.d.nombre || "" }
        QQC2.Label { Kirigami.FormData.label: "Ruta:"; text: dialogo.d.ruta || ""; elide: Text.ElideMiddle; Layout.fillWidth: true; color: Kirigami.Theme.disabledTextColor }
        QQC2.TextField { id: rama; Kirigami.FormData.label: "Rama registrada:"; onAccepted: dialogo.accept() }
        QQC2.CheckBox { id: habilitado; Kirigami.FormData.label: "Sincronización:"; text: "Habilitado (entra en sync.sh y en «Sincronizar»)" }
        Kirigami.InlineMessage { Layout.fillWidth: true; visible: dialogo.error !== ""; type: Kirigami.MessageType.Error; text: dialogo.error }
    }
}
