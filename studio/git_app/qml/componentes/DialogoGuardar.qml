// DialogoGuardar — «Guardar los cambios» (git stash push): un mensaje para reconocerlo después y si se guardan también
// los archivos nuevos sin seguimiento. Es una escritura: el árbol queda limpio (la tarea verifica que hay un guardado
// más y que no quedan cambios).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo

    property var espacio
    title: "Guardar los cambios"
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 28
    customFooterActions: [Kirigami.Action { text: "Guardar y limpiar el árbol"; icon.name: "document-save"; onTriggered: dialogo.aceptar() }]

    function abrir() { mensaje.text = ""; nuevos.checked = false; open(); mensaje.forceActiveFocus() }
    function aceptar() { espacio.guardarCambios(mensaje.text, nuevos.checked); close() }

    Kirigami.FormLayout {
        QQC2.Label {
            Layout.fillWidth: true
            Layout.maximumWidth: Kirigami.Units.gridUnit * 24
            wrapMode: Text.WordWrap
            text: "Lo no confirmado de «" + (dialogo.espacio ? dialogo.espacio.nombre : "") + "» (" + (dialogo.espacio ? dialogo.espacio.noPreparados.filas + dialogo.espacio.preparados.filas : 0)
                  + " archivo(s), preparados o no) se aparta en la lista de guardados y el árbol vuelve al último commit."
        }
        QQC2.TextField { id: mensaje; Kirigami.FormData.label: "Mensaje:"; placeholderText: "opcional: qué estaba haciendo"; onAccepted: dialogo.aceptar(); Layout.fillWidth: true }
        QQC2.CheckBox { id: nuevos; text: "Incluir los archivos nuevos sin seguimiento" }
    }
}
