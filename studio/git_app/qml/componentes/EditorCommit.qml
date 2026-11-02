// EditorCommit — el mensaje del commit al estilo de GitHub Desktop y Sublime Merge: el resumen (guía de 50
// caracteres) y la descripción (líneas de 72), «Modificar el último commit» (--amend, que trae su mensaje) y «Preparar
// todo» cuando no hay nada preparado. Ctrl+Intro confirma.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz

    property var espacio
    property int preparados: 0
    property int noPreparados: 0
    property bool conflictos: false
    readonly property string resumen: campoResumen.text
    readonly property string cuerpo: campoCuerpo.text
    readonly property bool amend: casillaAmend.checked
    readonly property bool prepararTodo: preparados === 0 && !amend
    readonly property bool puede: !conflictos && campoResumen.text.trim() !== "" && (preparados > 0 || noPreparados > 0 || amend)
    signal confirmar()

    function limpiar() { campoResumen.text = ""; campoCuerpo.text = ""; casillaAmend.checked = false }
    function enfocar() { campoResumen.forceActiveFocus() }

    spacing: Kirigami.Units.smallSpacing

    RowLayout {
        Layout.fillWidth: true
        QQC2.TextField {
            id: campoResumen
            Layout.fillWidth: true
            placeholderText: "Resumen del commit"
            enabled: !raiz.conflictos
            Accessible.name: "Resumen del commit"
            Keys.onPressed: event => { if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && (event.modifiers & Qt.ControlModifier)) { raiz.confirmar(); event.accepted = true } }
        }
        QQC2.Label {
            text: campoResumen.text.length
            color: campoResumen.text.length > 72 ? Kirigami.Theme.negativeTextColor : campoResumen.text.length > 50 ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.disabledTextColor
            font: Kirigami.Theme.smallFont
            QQC2.ToolTip.text: "Un resumen corto: hasta 50 caracteres (72 como mucho)"
            QQC2.ToolTip.visible: zonaContador.hovered
            HoverHandler { id: zonaContador }
        }
    }
    QQC2.ScrollView {
        Layout.fillWidth: true
        Layout.preferredHeight: Kirigami.Units.gridUnit * 4
        QQC2.TextArea {
            id: campoCuerpo
            placeholderText: "Descripción (opcional): el porqué del cambio"
            wrapMode: TextEdit.Wrap
            enabled: !raiz.conflictos
            Accessible.name: "Descripción del commit"
            Keys.onPressed: event => { if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && (event.modifiers & Qt.ControlModifier)) { raiz.confirmar(); event.accepted = true } }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        QQC2.CheckBox {
            id: casillaAmend
            text: "Modificar el último commit"
            enabled: !raiz.conflictos
            onToggled: if (checked && raiz.espacio && campoResumen.text.trim() === "") { const m = raiz.espacio.ultimoMensaje(); campoResumen.text = m.resumen; campoCuerpo.text = m.cuerpo }
            QQC2.ToolTip.text: "git commit --amend: reescribe el último commit (no lo haga si ya lo envió)"
            QQC2.ToolTip.visible: hovered
        }
        Item { Layout.fillWidth: true }
        QQC2.Button {
            text: raiz.amend ? "Modificar el commit" : (raiz.prepararTodo ? "Preparar todo y confirmar" : "Confirmar " + raiz.preparados + (raiz.preparados === 1 ? " archivo" : " archivos"))
            icon.name: "vcs-commit"
            enabled: raiz.puede
            onClicked: raiz.confirmar()
            QQC2.ToolTip.text: "Ctrl+Intro"
            QQC2.ToolTip.visible: hovered
        }
    }
}
