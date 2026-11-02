// VistaDiferencia — la diferencia de un archivo lado a lado: a la izquierda lo de antes, a la derecha lo de después,
// con números de línea; una línea quitada y una añadida contiguas en la misma fila (como Meld o Sublime Merge). Cada
// trozo empieza con su cabecera y, según el modo, sus botones: preparar o descartar (cambios no preparados), quitar del
// índice (preparados) o ninguno (historial). Fondo de lo quitado y lo añadido con los colores semánticos del tema.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz

    property var diferencia                   // Diferencia (Python): ruta, filas, trozos, anadidas, quitadas, binario…
    property string modo: "lectura"           // "no_preparado" · "preparado" · "lectura"
    property string mensajeVacio: "Elija un archivo para ver su diferencia"
    signal preparar(int trozo)
    signal quitar(int trozo)
    signal descartar(int trozo)

    spacing: 0
    readonly property real anchoNumero: Kirigami.Units.gridUnit * 2.6

    // cabecera: el archivo y sus cifras
    QQC2.ToolBar {
        Layout.fillWidth: true
        visible: raiz.diferencia && raiz.diferencia.ruta !== ""
        position: QQC2.ToolBar.Header
        RowLayout {
            anchors.fill: parent
            spacing: Kirigami.Units.smallSpacing
            Kirigami.Icon { source: "text-x-generic"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
            QQC2.Label { text: raiz.diferencia ? raiz.diferencia.ruta : ""; elide: Text.ElideMiddle; Layout.fillWidth: true; font.bold: true }
            QQC2.Label {
                visible: raiz.diferencia && !raiz.diferencia.binario
                text: raiz.diferencia ? "+" + raiz.diferencia.anadidas + "  −" + raiz.diferencia.quitadas + " · " + raiz.diferencia.trozos + (raiz.diferencia.trozos === 1 ? " trozo" : " trozos") : ""
                color: Kirigami.Theme.disabledTextColor
                font: Kirigami.Theme.smallFont
            }
        }
    }
    Kirigami.InlineMessage {
        Layout.fillWidth: true
        visible: raiz.diferencia && raiz.diferencia.recortado
        type: Kirigami.MessageType.Information
        text: "La diferencia es muy larga: se muestran las primeras filas. Ábrala en su editor para verla entera."
    }

    ListView {
        id: lista
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.diferencia ? raiz.diferencia.filas : null
        reuseItems: true
        boundsBehavior: Flickable.StopAtBounds
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        Accessible.name: "Diferencia de " + (raiz.diferencia ? raiz.diferencia.ruta : "")

        delegate: Loader {
            id: fila
            required property string tipo
            required property int trozo
            required property int izqNum
            required property string izq
            required property string izqTipo
            required property int derNum
            required property string der
            required property string derTipo
            width: ListView.view.width
            sourceComponent: tipo === "trozo" ? cTrozo : cLinea
        }
    }
    Kirigami.PlaceholderMessage {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: !raiz.diferencia || raiz.diferencia.vacia
        text: raiz.diferencia && raiz.diferencia.binario ? "Archivo binario" : (raiz.diferencia && raiz.diferencia.ruta ? "Sin diferencias" : raiz.mensajeVacio)
        icon.name: raiz.diferencia && raiz.diferencia.binario ? "application-octet-stream" : "document-compare"
    }

    function fondo(tipo) {
        switch (tipo) {
        case "quitada": return Kirigami.Theme.negativeBackgroundColor
        case "anadida": return Kirigami.Theme.positiveBackgroundColor
        case "vacia": return Qt.alpha(Kirigami.Theme.textColor, 0.04)
        default: return "transparent"
        }
    }

    Component {
        id: cTrozo
        Rectangle {
            readonly property var f: parent
            implicitHeight: filaTrozo.implicitHeight + Kirigami.Units.smallSpacing * 2
            color: Kirigami.Theme.alternateBackgroundColor
            RowLayout {
                id: filaTrozo
                anchors.fill: parent
                anchors.leftMargin: Kirigami.Units.smallSpacing
                anchors.rightMargin: Kirigami.Units.smallSpacing
                spacing: Kirigami.Units.smallSpacing
                QQC2.Label {
                    text: f.izq + (f.der ? "  " + f.der : "")
                    font: Kirigami.Theme.fixedWidthFont
                    color: Kirigami.Theme.disabledTextColor
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
                QQC2.ToolButton {
                    visible: raiz.modo === "no_preparado"
                    text: "Preparar trozo"; icon.name: "list-add"
                    display: QQC2.AbstractButton.TextBesideIcon
                    onClicked: raiz.preparar(f.trozo)
                    Accessible.name: "Preparar el trozo " + (f.trozo + 1)
                }
                QQC2.ToolButton {
                    visible: raiz.modo === "no_preparado" && raiz.diferencia && !raiz.diferencia.nuevo
                    text: "Descartar"; icon.name: "edit-undo"
                    display: QQC2.AbstractButton.TextBesideIcon
                    onClicked: raiz.descartar(f.trozo)
                    Accessible.name: "Descartar el trozo " + (f.trozo + 1)
                }
                QQC2.ToolButton {
                    visible: raiz.modo === "preparado"
                    text: "Quitar trozo"; icon.name: "list-remove"
                    display: QQC2.AbstractButton.TextBesideIcon
                    onClicked: raiz.quitar(f.trozo)
                    Accessible.name: "Quitar del índice el trozo " + (f.trozo + 1)
                }
            }
        }
    }

    Component {
        id: cLinea
        Item {
            readonly property var f: parent
            implicitHeight: Math.max(izquierda.implicitHeight, derecha.implicitHeight)
            Mitad { id: izquierda; numero: f.izqNum; texto: f.izq; tipo: f.izqTipo; x: 0; width: Math.floor((parent.width - 1) / 2); height: parent.height }
            Kirigami.Separator { x: izquierda.width; height: parent.height }
            Mitad { id: derecha; numero: f.derNum; texto: f.der; tipo: f.derTipo; x: izquierda.width + 1; width: parent.width - x; height: parent.height }
        }
    }

    component Mitad: Rectangle {
        id: mitad
        property int numero: 0
        property string texto: ""
        property string tipo: "igual"
        color: raiz.fondo(tipo)
        implicitHeight: contenido.implicitHeight
        QQC2.Label {
            id: numeroLinea
            width: raiz.anchoNumero
            text: mitad.numero > 0 ? mitad.numero : ""
            horizontalAlignment: Text.AlignRight
            rightPadding: Kirigami.Units.smallSpacing
            font: Kirigami.Theme.fixedWidthFont
            color: Kirigami.Theme.disabledTextColor
            Accessible.ignored: true
        }
        QQC2.Label {
            id: contenido
            anchors.left: numeroLinea.right
            anchors.right: parent.right
            leftPadding: Kirigami.Units.smallSpacing
            text: mitad.tipo === "aviso" ? mitad.texto : mitad.texto.replace(/\t/g, "    ")
            textFormat: Text.PlainText
            wrapMode: Text.WrapAnywhere
            font: Kirigami.Theme.fixedWidthFont
            color: mitad.tipo === "aviso" ? Kirigami.Theme.disabledTextColor : Kirigami.Theme.textColor
        }
    }
}
