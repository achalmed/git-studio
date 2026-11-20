// DialogoAutoria — la autoría de un archivo (git blame): cada línea con el commit que la escribió por última vez, su
// autor y cuándo; las líneas seguidas del mismo commit se agrupan. Un clic en una línea lleva a su commit en el
// Historial. Solo lectura.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo

    property var espacio
    property string ref: ""
    signal irACommit(string hash)
    title: "Autoría de " + (espacio ? espacio.autoriaRuta : "") + (ref ? " en " + ref.substring(0, 8) : "")
    showCloseButton: false              // 2026-11-19: el pie ya cierra; la X de Kirigami es un círculo rojo en Colloid
    standardButtons: Kirigami.Dialog.Close
    // el «Cerrar» del pie, sin el icono del tema (en Colloid, un círculo rojo)
    onOpened: { const b = standardButton(Kirigami.Dialog.Close); if (b) b.icon.name = "" }
    padding: 0
    preferredWidth: Kirigami.Units.gridUnit * 60
    preferredHeight: Kirigami.Units.gridUnit * 34

    function abrir(ruta, ref) { dialogo.ref = ref || ""; espacio.verAutoria(ruta, dialogo.ref); open() }

    ListView {
        id: lista
        clip: true
        model: dialogo.espacio ? dialogo.espacio.autoria : null
        reuseItems: true
        QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
        // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
        readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
        Accessible.name: "Autoría por línea"
        delegate: QQC2.ItemDelegate {
            id: fila
            required property int index
            required property int numero
            required property string texto
            required property string hash
            required property string corto
            required property string autor
            required property string hace
            required property string resumen
            readonly property bool primera: index === 0 || dialogo.espacio.autoria.fila(index - 1).hash !== hash
            width: ListView.view.anchoFila
            padding: 0
            topPadding: primera ? Kirigami.Units.smallSpacing : 0
            enabled: hash !== ""
            onClicked: { dialogo.irACommit(hash); dialogo.close() }
            Accessible.name: "Línea " + numero + ": " + (hash ? autor + ", " + hace + ", " + resumen : "sin confirmar")
            QQC2.ToolTip.text: resumen
            QQC2.ToolTip.visible: hovered && hash !== ""
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                QQC2.Label {
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 18
                    text: fila.primera ? (fila.hash ? fila.corto + "  " + fila.autor + " · " + fila.hace : fila.autor) : ""
                    elide: Text.ElideRight
                    color: fila.hash ? Kirigami.Theme.textColor : Kirigami.Theme.neutralTextColor
                    font: Kirigami.Theme.smallFont
                    leftPadding: Kirigami.Units.smallSpacing
                }
                QQC2.Label { text: fila.numero; font: Kirigami.Theme.fixedWidthFont; color: Kirigami.Theme.disabledTextColor; horizontalAlignment: Text.AlignRight; Layout.preferredWidth: Kirigami.Units.gridUnit * 2.5 }
                QQC2.Label { text: fila.texto.replace(/\t/g, "    "); textFormat: Text.PlainText; font: Kirigami.Theme.fixedWidthFont; elide: Text.ElideRight; Layout.fillWidth: true }
            }
        }
        Kirigami.PlaceholderMessage { anchors.centerIn: parent; width: parent.width - Kirigami.Units.gridUnit * 4; visible: lista.count === 0; text: "Sin autoría"; icon.name: "view-history" }
    }
}
