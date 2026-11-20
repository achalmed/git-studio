// DialogoLote — obtener, enviar o sincronizar varios repositorios **con previsualización**: antes de tocar nada, el plan
// repo por repo según el último análisis (qué se trae, qué se confirma, qué se envía, qué se salta y por qué), con una
// casilla por repo; «Volver a analizar» rehace el plan. El botón dice qué hará. Enviar y sincronizar publican en los
// remotos: este diálogo es su confirmación redactada. Las opciones de Sincronizar son las de sync.sh.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo

    property string tipo: "sincronizar"       // obtener · enviar · sincronizar
    property var plan: []
    property var nombres: []                   // vacío: todos los del registro
    property var excluidos: ({})
    readonly property var incluidos: plan.filter(p => p.incluido && !excluidos[p.repo]).map(p => p.repo)
    readonly property bool publica: tipo === "enviar" || (tipo === "sincronizar" && !soloVerificar.checked)

    title: tipo === "obtener" ? "Obtener cambios (pull)" : tipo === "enviar" ? "Enviar cambios (push)" : "Sincronizar repositorios"
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Cancel
    preferredWidth: Kirigami.Units.gridUnit * 40
    preferredHeight: Kirigami.Units.gridUnit * 30
    padding: Kirigami.Units.largeSpacing
    customFooterActions: [Kirigami.Action {
        text: {
            const n = dialogo.incluidos.length + (dialogo.incluidos.length === 1 ? " repositorio" : " repositorios")
            if (dialogo.tipo === "obtener") return "Obtener en " + n
            if (dialogo.tipo === "enviar") return "Enviar " + n
            return soloVerificar.checked ? "Verificar " + n : "Sincronizar " + n
        }
        icon.name: dialogo.tipo === "obtener" ? "vcs-pull" : dialogo.tipo === "enviar" ? "vcs-push" : "folder-sync"
        enabled: dialogo.incluidos.length > 0
        onTriggered: {
            studio.operaciones.ejecutarLote(dialogo.tipo, dialogo.incluidos, mensaje.text, soloVerificar.checked, sinPull.checked, porCli.checked)
            dialogo.close()
        }
    }]

    function abrir(tipo, cli, nombres) {
        dialogo.tipo = tipo
        dialogo.nombres = nombres || []
        dialogo.excluidos = ({})
        porCli.checked = !!cli; soloVerificar.checked = false; sinPull.checked = false; mensaje.text = ""
        rehacer()
        open()
    }
    function rehacer() { dialogo.plan = studio.operaciones.plan(dialogo.tipo, sinPull.checked, soloVerificar.checked, dialogo.nombres) }
    Connections { target: studio.repositorios; function onCambiado() { if (dialogo.opened) dialogo.rehacer() } }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: dialogo.publica
            type: Kirigami.MessageType.Warning
            text: "Publicación: los commits de los repositorios marcados se envían a sus remotos y quedan a la vista de quien tenga acceso. No se puede deshacer desde aquí."
        }
        RowLayout {
            Layout.fillWidth: true
            QQC2.Label {
                text: "Plan según el último análisis (" + studio.repositorios.haceAnalisis + "); si algo cambió desde entonces, vuelva a analizar."
                color: Kirigami.Theme.disabledTextColor; wrapMode: Text.WordWrap; Layout.fillWidth: true
            }
            QQC2.Button { text: "Volver a analizar"; icon.name: "view-refresh"; onClicked: studio.repositorios.reanalizar(dialogo.plan.map(p => p.repo)) }
        }
        Kirigami.FormLayout {
            visible: dialogo.tipo === "sincronizar"
            Layout.fillWidth: true
            QQC2.TextField { id: mensaje; Kirigami.FormData.label: "Mensaje del commit:"; placeholderText: studio.repositorios.mensajePorOmision; Layout.fillWidth: true }
            QQC2.CheckBox { id: soloVerificar; Kirigami.FormData.label: "Opciones:"; text: "Solo verificar (no toca nada; --check)"; onToggled: dialogo.rehacer() }
            QQC2.CheckBox { id: sinPull; text: "Sin pull previo (--no-pull)"; onToggled: dialogo.rehacer() }
            QQC2.CheckBox { id: porCli; text: "Ejecutar el sync.sh original (su salida, íntegra, en la salida)" }
        }
        ListView {
            id: lista
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: Kirigami.Units.gridUnit * 8
            clip: true
            model: dialogo.plan
            QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
            // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
            readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
            Accessible.name: "Plan por repositorio"
            delegate: QQC2.CheckDelegate {
                required property var modelData
                width: ListView.view.anchoFila
                enabled: modelData.incluido
                checked: modelData.incluido && !dialogo.excluidos[modelData.repo]
                onToggled: { const e = Object.assign({}, dialogo.excluidos); e[modelData.repo] = !checked; dialogo.excluidos = e }
                Accessible.name: modelData.repo + ": " + (modelData.pasos || modelData.motivo)
                contentItem: RowLayout {
                    spacing: Kirigami.Units.largeSpacing
                    QQC2.Label { text: modelData.repo; font.bold: true; Layout.preferredWidth: Kirigami.Units.gridUnit * 11; elide: Text.ElideMiddle }
                    QQC2.Label { text: modelData.pasos || "—"; Layout.fillWidth: true; elide: Text.ElideRight }
                    QQC2.Label {
                        text: modelData.motivo
                        visible: text !== ""
                        color: modelData.nivel === "negativo" ? Kirigami.Theme.negativeTextColor : modelData.nivel === "neutro" ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.disabledTextColor
                        font: Kirigami.Theme.smallFont; elide: Text.ElideRight; Layout.maximumWidth: Kirigami.Units.gridUnit * 16
                    }
                }
            }
            Kirigami.PlaceholderMessage { anchors.centerIn: parent; visible: lista.count === 0; text: "Ningún repositorio en el plan"; explanation: "Elija repositorios en el Panorama o uno en la lista" }
        }
    }
}
