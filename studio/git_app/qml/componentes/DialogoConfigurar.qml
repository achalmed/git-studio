// DialogoConfigurar — «Configurar repositorio…»: rama registrada, si entra en la sincronización y (2026-11-10) su grupo
// en el panel de repositorios.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Configurar repositorio"
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 28
    property var d: ({})
    property string error: ""

    function abrir() {
        d = studio.repositorios.detalles
        if (!d.nombre) { ventana.mensajes.mostrar("Selecciona un repositorio.", "informacion"); return }
        rama.text = d.rama_registro || "main"; habilitado.checked = d.habilitado; grupo.editText = d.grupo_registro || ""; error = ""; open()
    }
    onAccepted: { error = studio.repositorios.configurar(d.nombre, rama.text, habilitado.checked, grupo.editText); if (error) open() }

    Kirigami.FormLayout {
        QQC2.Label { Kirigami.FormData.label: "Repositorio:"; text: dialogo.d.nombre || "" }
        QQC2.Label { Kirigami.FormData.label: "Ruta:"; text: dialogo.d.ruta || ""; elide: Text.ElideMiddle; Layout.fillWidth: true; color: Kirigami.Theme.disabledTextColor }
        QQC2.TextField { id: rama; Kirigami.FormData.label: "Rama registrada:"; onAccepted: dialogo.accept() }
        QQC2.ComboBox {
            id: grupo
            Kirigami.FormData.label: "Grupo:"
            editable: true
            model: studio.repositorios.gruposRegistro
            Layout.fillWidth: true
            QQC2.ToolTip.text: "El grupo del panel de repositorios; vacío, el de su carpeta"
            QQC2.ToolTip.visible: hovered
        }
        QQC2.CheckBox { id: habilitado; Kirigami.FormData.label: "Sincronización:"; text: "Habilitado (entra en sync.sh y en «Sincronizar»)" }
        Kirigami.InlineMessage { Layout.fillWidth: true; visible: dialogo.error !== ""; type: Kirigami.MessageType.Error; text: dialogo.error }
    }
}
