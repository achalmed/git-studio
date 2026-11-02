// DialogoSincronizar — «Sincronizar…» (Ctrl+Mayús+S): pull · commit · push de la selección (o de todos los
// habilitados) con el mensaje, «solo verificar» (--check), «sin pull» (--no-pull) y, si se quiere, el sync.sh original.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Sincronizar repositorios"
    standardButtons: Kirigami.Dialog.Cancel
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 32
    property var nombres: []
    customFooterActions: [
        Kirigami.Action {
            text: soloVerificar.checked ? "Verificar" : "Sincronizar"
            icon.name: "folder-sync"
            onTriggered: { studio.operaciones.sincronizar(mensaje.text, soloVerificar.checked, sinPull.checked, porCli.checked); dialogo.close() }
        }
    ]

    function abrir(cli) {
        const sel = studio.repositorios.seleccion
        nombres = sel.length ? sel : (studio.repositorios.actual ? [studio.repositorios.actual] : [])
        porCli.checked = cli; soloVerificar.checked = false; sinPull.checked = false; mensaje.text = ""
        open()
        mensaje.forceActiveFocus()
    }

    Kirigami.FormLayout {
        QQC2.Label {
            Kirigami.FormData.label: "Repositorios:"
            text: dialogo.nombres.length ? dialogo.nombres.join(", ") : "todos los habilitados (" + studio.repositorios.total + " en el registro)"
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        QQC2.TextField { id: mensaje; Kirigami.FormData.label: "Mensaje del commit:"; placeholderText: studio.repositorios.mensajePorOmision; Layout.fillWidth: true }
        QQC2.CheckBox { id: soloVerificar; Kirigami.FormData.label: "Opciones:"; text: "Solo verificar (no toca nada; --check)" }
        QQC2.CheckBox { id: sinPull; text: "Sin pull previo (--no-pull)" }
        QQC2.CheckBox { id: porCli; text: "Ejecutar el sync.sh original (su salida íntegra en el panel inferior)" }
        QQC2.Label { text: "Flujo por repositorio: pull → add -A → commit → push. Un error en uno no detiene a los demás."; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor; wrapMode: Text.WordWrap; Layout.fillWidth: true }
    }
}
