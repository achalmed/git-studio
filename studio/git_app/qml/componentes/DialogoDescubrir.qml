// DialogoDescubrir — «Buscar repositorios sin registrar…» (Ctrl+Alt+N; 2026-11-10): lo que hay en el directorio base y
// no está en repos-config.yml, como lista marcable. Vienen marcados los sanos; los ignorados, no; los dañados (HEAD no
// resuelve: un `git init` vacío o una rama rota) se ven pero no se pueden marcar. Nada se escribe hasta «Añadir al registro», y entonces en una sola escritura. Los sanos sin marcar se
// pueden ignorar: el aviso del panel deja de contarlos (preferencia del usuario; el registro no cambia).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    readonly property var repos: studio.repositorios
    title: "Repositorios sin registrar"
    standardButtons: Kirigami.Dialog.Close
    padding: 0
    preferredWidth: Kirigami.Units.gridUnit * 36
    preferredHeight: Kirigami.Units.gridUnit * 28
    customFooterActions: [
        Kirigami.Action {
            text: "Ignorar los no marcados"; icon.name: "view-hidden"
            enabled: dialogo.repos.hallazgos.filas > dialogo.repos.hallazgosMarcados
            tooltip: "El aviso del panel deja de contarlos; siguen en esta lista"
            onTriggered: {
                const n = dialogo.repos.ignorarNoMarcados()
                if (n > 0) ventana.mensajes.mostrar(n + " ignorados: el aviso del panel ya no los cuenta.", "informacion")
            }
        },
        Kirigami.Action {
            text: dialogo.repos.hallazgosMarcados > 0 ? "Añadir " + dialogo.repos.hallazgosMarcados + " al registro" : "Añadir al registro"
            icon.name: "list-add"
            enabled: dialogo.repos.hallazgosMarcados > 0 && !dialogo.repos.buscando
            onTriggered: {
                const n = dialogo.repos.registrarHallazgos()
                if (n > 0) {
                    ventana.mensajes.mostrar(n + " repositorios añadidos a repos-config.yml. Analiza el estado (F5) para verlos al día.", "positivo")
                    if (dialogo.repos.sinRegistrar === 0) dialogo.close()
                }
            }
        }
    ]

    function abrir() { open(); lista.forceActiveFocus() }

    ColumnLayout {
        spacing: 0
        QQC2.Label {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            wrapMode: Text.WordWrap
            text: "Carpetas con .git en " + dialogo.repos.directorioBase + " (hasta tres niveles, sin carpetas ocultas ni worktrees) "
                  + "que no están en repos-config.yml. Se añaden con su rama principal (main o master si existen)."
        }
        Kirigami.Separator { Layout.fillWidth: true }
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            QQC2.Label {
                Layout.fillWidth: true
                text: dialogo.repos.buscando ? "Buscando…" : dialogo.repos.hallazgos.filas + " sin registrar · " + dialogo.repos.hallazgosMarcados + " marcados"
            }
            QQC2.ToolButton { text: "Marcar todo"; onClicked: dialogo.repos.marcarHallazgos(true) }
            QQC2.ToolButton { text: "Ninguno"; onClicked: dialogo.repos.marcarHallazgos(false) }
            QQC2.ToolButton { text: "Olvidar ignorados"; onClicked: dialogo.repos.olvidarIgnorados() }
            QQC2.ToolButton {
                icon.name: "view-refresh"; text: "Buscar de nuevo"; display: QQC2.AbstractButton.IconOnly; enabled: !dialogo.repos.buscando
                QQC2.ToolTip.text: text; QQC2.ToolTip.visible: hovered; onClicked: dialogo.repos.descubrir()
            }
        }
        ListView {
            id: lista
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 18       // una ListView no tiene altura implícita: el diálogo la dejaba en cero
            clip: true
            model: dialogo.repos.hallazgos
            QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
            // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
            readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
            delegate: QQC2.CheckDelegate {
                id: fila
                required property int index
                required property string nombre
                required property string rama
                required property string tipo
                required property bool valido
                required property bool ignorado
                required property bool marcado
                width: ListView.view.anchoFila
                text: nombre
                checked: marcado
                enabled: valido                         // un dañado (HEAD no resuelve) no se puede registrar
                onToggled: dialogo.repos.marcarHallazgo(index, checked)
                Accessible.name: nombre + ", " + fila.detalle
                readonly property string detalle: !valido ? "HEAD no resuelve: sin commits o rama dañada; revísalo antes de registrarlo"
                                                          : rama + (tipo === "submódulo" ? " · submódulo" : "") + (ignorado ? " · ignorado" : "")
                contentItem: RowLayout {
                    QQC2.Label { text: fila.nombre; Layout.preferredWidth: Kirigami.Units.gridUnit * 14; elide: Text.ElideMiddle }
                    QQC2.Label {
                        text: fila.detalle; Layout.fillWidth: true; elide: Text.ElideRight; font: Kirigami.Theme.smallFont
                        color: fila.valido ? Kirigami.Theme.disabledTextColor : Kirigami.Theme.negativeTextColor
                    }
                }
            }
            Kirigami.PlaceholderMessage {
                anchors.centerIn: parent
                width: parent.width - Kirigami.Units.gridUnit * 4
                visible: lista.count === 0
                text: dialogo.repos.buscando ? "Buscando repositorios…" : "Todos los repositorios del directorio base están en el registro"
                icon.name: "folder-git"
            }
        }
    }
}
