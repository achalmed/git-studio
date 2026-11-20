// DialogoAnadir — «Añadir repositorio…» (Ctrl+N): la carpeta (relativa al directorio base) y su rama.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Añadir repositorio"
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 28
    property string error: ""

    function abrir() { nombre.text = ""; rama.text = "main"; error = ""; open(); nombre.forceActiveFocus() }
    onAccepted: {
        error = studio.repositorios.anadir(nombre.text, rama.text)
        if (error) { open() } else { ventana.mensajes.mostrar("«" + nombre.text + "» añadido a repos-config.yml. Analiza el estado (F5) para verlo al día.", "positivo") }
    }

    Kirigami.FormLayout {
        QQC2.Label { Kirigami.FormData.label: "Directorio base:"; text: studio.repositorios.directorioBase; elide: Text.ElideMiddle; Layout.fillWidth: true; color: Kirigami.Theme.disabledTextColor }
        QQC2.TextField { id: nombre; Kirigami.FormData.label: "Carpeta del repositorio:"; placeholderText: "p. ej. web/_pubs/axiomata"; Layout.fillWidth: true; onAccepted: dialogo.accept() }
        QQC2.TextField { id: rama; Kirigami.FormData.label: "Rama:"; text: "main"; onAccepted: dialogo.accept() }
        Kirigami.InlineMessage { Layout.fillWidth: true; visible: dialogo.error !== ""; type: Kirigami.MessageType.Error; text: dialogo.error }
    }
}
