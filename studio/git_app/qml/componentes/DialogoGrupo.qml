// DialogoGrupo — «Poner en un grupo…» (2026-11-10): el mismo grupo del panel de repositorios para el elegido o para la
// selección del panorama, en una sola escritura de repos-config.yml. Vacío: vuelven al grupo de su carpeta.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    readonly property var repos: studio.repositorios
    readonly property var nombres: repos.seleccion.length > 0 ? repos.seleccion : (repos.actual ? [repos.actual] : [])
    title: "Poner en un grupo"
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 26

    function abrir() {
        if (nombres.length === 0) { ventana.mensajes.mostrar("Selecciona un repositorio.", "informacion"); return }
        const d = repos.detalles
        grupo.editText = nombres.length === 1 ? (d.grupo_registro || "") : ""
        open(); grupo.forceActiveFocus()
    }
    onAccepted: {
        const n = repos.agruparSeleccion(grupo.editText)
        if (n > 0) ventana.mensajes.mostrar(n === 1 ? "Grupo guardado." : n + " repositorios en «" + (grupo.editText || "su carpeta") + "».", "positivo")
    }

    Kirigami.FormLayout {
        QQC2.Label {
            Kirigami.FormData.label: dialogo.nombres.length === 1 ? "Repositorio:" : "Repositorios:"
            text: dialogo.nombres.length <= 3 ? dialogo.nombres.join(", ") : dialogo.nombres.length + " elegidos"
            elide: Text.ElideRight; Layout.fillWidth: true
        }
        QQC2.ComboBox {
            id: grupo
            Kirigami.FormData.label: "Grupo:"
            editable: true
            model: dialogo.repos.gruposRegistro
            Layout.fillWidth: true
            onAccepted: dialogo.accept()
        }
        QQC2.Label {
            text: "Uno de la lista o uno nuevo. Vacío: el grupo de su carpeta."
            color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; wrapMode: Text.WordWrap; Layout.fillWidth: true
        }
    }
}
