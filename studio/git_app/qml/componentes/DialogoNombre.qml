// DialogoNombre — pide el nombre de una rama nueva o de una etiqueta (y desde dónde): «Nueva rama» (Ctrl+Mayús+B)
// desde la actual, desde otra rama o desde un commit del historial; «Nueva etiqueta» con mensaje opcional (anotada).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo

    property var espacio
    property var ventana
    property string que: "rama"            // rama · etiqueta
    property string desde: ""
    title: que === "rama" ? "Nueva rama" : "Nueva etiqueta"
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 26
    customFooterActions: [Kirigami.Action {
        text: dialogo.que === "rama" ? (cambiar.checked ? "Crear y cambiar" : "Crear la rama") : "Crear la etiqueta"
        icon.name: dialogo.que === "rama" ? "vcs-branch" : "tag"
        enabled: nombre.text.trim() !== ""
        onTriggered: dialogo.aceptar()
    }]

    function abrir(que, desde) {
        dialogo.que = que; dialogo.desde = desde || ""
        nombre.text = ""; mensaje.text = ""; cambiar.checked = true
        open(); nombre.forceActiveFocus()
    }
    function aceptar() {
        const e = que === "rama" ? espacio.crearRama(nombre.text, desde, cambiar.checked) : espacio.crearEtiqueta(nombre.text, desde, mensaje.text)
        if (e) { ventana.notificar(e, "aviso"); return }
        close()
    }

    Kirigami.FormLayout {
        QQC2.TextField { id: nombre; Kirigami.FormData.label: "Nombre:"; placeholderText: dialogo.que === "rama" ? "wip/2026-11-02-tema" : "v1.2.0"; onAccepted: dialogo.aceptar(); Layout.fillWidth: true }
        QQC2.Label { Kirigami.FormData.label: "Desde:"; text: dialogo.desde ? dialogo.desde : (dialogo.que === "rama" ? "la rama actual (" + (dialogo.espacio ? dialogo.espacio.estado.rama || "" : "") + ")" : "el último commit (HEAD)"); font.family: Kirigami.Theme.fixedWidthFont.family }
        QQC2.CheckBox { id: cambiar; visible: dialogo.que === "rama"; text: "Cambiar a la rama nueva" }
        QQC2.TextField { id: mensaje; visible: dialogo.que === "etiqueta"; Kirigami.FormData.label: "Mensaje:"; placeholderText: "opcional: la hace anotada"; Layout.fillWidth: true }
    }
}
