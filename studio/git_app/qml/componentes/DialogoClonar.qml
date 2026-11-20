// DialogoClonar — «Clonar desde GitHub…» (Ctrl+Mayús+N) en dos pasos: 1) usuario, token por sesión y la lista
// remota marcable; 2) destino y opciones del clonador (profundidad, protocolo, rama, exclusiones, forks, instantánea
// sin .git, simulación, alta en repos-config.yml). Mismas opciones que script_git_download_respos.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

Kirigami.Dialog {
    id: dialogo
    readonly property var clon: studio.clonado
    property int paso: 0
    title: "Clonar desde GitHub · " + (paso === 0 ? "1 de 2: elegir" : "2 de 2: opciones")
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Cancel
    padding: 0
    preferredWidth: Kirigami.Units.gridUnit * 40
    preferredHeight: Kirigami.Units.gridUnit * 30
    customFooterActions: [
        Kirigami.Action { text: "Atrás"; icon.name: "go-previous"; visible: dialogo.paso === 1; onTriggered: dialogo.paso = 0 },
        Kirigami.Action { text: "Siguiente"; icon.name: "go-next"; visible: dialogo.paso === 0; enabled: dialogo.clon.marcados > 0; onTriggered: dialogo.paso = 1 },
        Kirigami.Action {
            text: simular.checked ? "Simular" : "Clonar"; icon.name: "download"; visible: dialogo.paso === 1
            onTriggered: {
                dialogo.clon.clonar({ destino: destino.text, profundidad: profundidad.editText, protocolo: protocolo.currentText, rama: rama.text,
                                      excluir: excluir.text, forks: forks.checked, sinGit: sinGit.checked, simular: simular.checked, registrar: registrar.checked })
                dialogo.close()
            }
        }
    ]

    function abrir() {
        paso = 0
        usuario.text = clon.usuario; token.text = ""; destino.text = clon.destino; excluir.text = clon.excluir
        profundidad.editText = clon.profundidad; protocolo.currentIndex = clon.protocolo === "https" ? 1 : 0
        open(); usuario.forceActiveFocus()
    }
    ElegirCarpeta { id: selector; titulo: "Carpeta destino del clonado"; onElegida: r => destino.text = r }

    StackLayout {
        currentIndex: dialogo.paso

        // --- paso 1: usuario, token y la lista marcable
        ColumnLayout {
            spacing: 0
            Kirigami.FormLayout {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                RowLayout {
                    Kirigami.FormData.label: "Usuario u organización:"
                    QQC2.TextField { id: usuario; Layout.fillWidth: true; onAccepted: dialogo.clon.consultar(usuario.text, token.text) }
                    QQC2.Button { text: "Consultar"; icon.name: "view-refresh"; enabled: !dialogo.clon.consultando; onClicked: dialogo.clon.consultar(usuario.text, token.text) }
                }
                QQC2.TextField {
                    id: token
                    Kirigami.FormData.label: "Token (opcional):"
                    echoMode: TextInput.Password
                    placeholderText: dialogo.clon.hayToken ? "se usa GITHUB_TOKEN del entorno" : "solo por sesión; nunca se guarda"
                    Layout.fillWidth: true
                }
            }
            Kirigami.Separator { Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.smallSpacing
                QQC2.Label { text: dialogo.clon.remotos.filas + " repositorios · " + dialogo.clon.marcados + " marcados"; Layout.fillWidth: true }
                QQC2.ToolButton { text: "Marcar todo"; onClicked: dialogo.clon.marcarTodos(true) }
                QQC2.ToolButton { text: "Ninguno"; onClicked: dialogo.clon.marcarTodos(false) }
            }
            ListView {
                id: lista
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: dialogo.clon.remotos
                QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
                // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
                readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
                delegate: QQC2.CheckDelegate {
                    required property int index
                    required property string nombre
                    required property string descripcion
                    required property bool fork
                    required property bool marcado
                    width: ListView.view.anchoFila
                    text: nombre + (fork ? "  (fork)" : "")
                    checked: marcado
                    onToggled: dialogo.clon.marcar(index, checked)
                    contentItem: RowLayout {
                        QQC2.Label { text: parent.parent.text; Layout.preferredWidth: Kirigami.Units.gridUnit * 14; elide: Text.ElideRight }
                        QQC2.Label { text: descripcion; Layout.fillWidth: true; elide: Text.ElideRight; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
                    }
                }
                Kirigami.PlaceholderMessage {
                    anchors.centerIn: parent
                    width: parent.width - Kirigami.Units.gridUnit * 4
                    visible: lista.count === 0
                    text: dialogo.clon.consultando ? "Consultando la API de GitHub…" : "Consulta la lista de repositorios del usuario"
                    icon.name: "download"
                }
            }
        }

        // --- paso 2: destino y opciones
        QQC2.ScrollView {
            contentWidth: availableWidth
            Kirigami.FormLayout {
                width: parent.width - Kirigami.Units.largeSpacing * 2
                x: Kirigami.Units.largeSpacing
                y: Kirigami.Units.largeSpacing
                RowLayout {
                    Kirigami.FormData.label: "Carpeta destino:"
                    QQC2.TextField { id: destino; Layout.fillWidth: true }
                    QQC2.Button { icon.name: "folder"; text: "Elegir…"; onClicked: selector.abrir(destino.text) }
                }
                QQC2.ComboBox { id: profundidad; Kirigami.FormData.label: "Profundidad:"; editable: true; model: ["1", "10", "full"] }
                QQC2.ComboBox { id: protocolo; Kirigami.FormData.label: "Protocolo:"; model: ["ssh", "https"] }
                QQC2.TextField { id: rama; Kirigami.FormData.label: "Rama (opcional):"; placeholderText: "la por omisión de cada repo" }
                QQC2.TextField { id: excluir; Kirigami.FormData.label: "Excluir (coma):"; placeholderText: "repo-a, repo-b"; Layout.fillWidth: true }
                QQC2.CheckBox { id: forks; Kirigami.FormData.label: "Opciones:"; text: "Incluir forks" }
                QQC2.CheckBox { id: sinGit; text: "Instantánea sin carpeta .git" }
                QQC2.CheckBox { id: simular; text: "Simular (no clona; dice qué haría)" }
                QQC2.CheckBox { id: registrar; text: "Registrar los clonados en repos-config.yml"; checked: true }
                QQC2.Label { text: dialogo.clon.marcados + " repositorios marcados"; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
            }
        }
    }
}
