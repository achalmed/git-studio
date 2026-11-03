// VistaHistorial — el historial como protagonista (GitKraken, Sublime Merge): el grafo de carriles de todas las ramas
// con las referencias (HEAD, ramas, etiquetas) sobre cada commit; abajo, el commit elegido (autor, fecha, mensaje), sus
// archivos y la diferencia lado a lado. Ctrl+clic en otro commit compara los dos (la comparación de estados).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.SplitView {
    id: raiz

    property var espacio
    property var ventana
    property string elegido: ""
    property string comparado: ""
    signal crearRamaEn(string hash)
    signal etiquetarEn(string hash)
    signal autoria(string ruta, string ref)

    function pedirCherryPick(hash, corto, resumen) {
        ventana.confirmar({ titulo: "Cherry-pick de " + corto, operacion: "escritura", operacionTexto: "Escritura",
                            consecuencias: "Se copia el commit «" + resumen + "» (" + corto + ") sobre «" + (espacio.estado.rama || "") + "» como un commit nuevo (git cherry-pick -x: el mensaje dice de dónde viene). Si choca, quedan conflictos para resolver en la pestaña Conflictos o abortar.",
                            textoAceptar: "Copiar el commit", icono: "vcs-commit" },
                          () => espacio.cherryPick(hash))
    }
    orientation: Qt.Vertical

    function elegir(hash, comparar) {
        if (comparar && raiz.elegido && hash !== raiz.elegido) { raiz.comparado = hash; espacio.compararCon(hash); return }
        raiz.elegido = hash; raiz.comparado = ""
        espacio.elegirCommit(hash)
    }

    // ------------------------------------------------------------------ el grafo
    ListView {
        id: lista
        QQC2.SplitView.fillHeight: true
        QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 8
        clip: true
        spacing: 0
        model: raiz.espacio.historial
        currentIndex: -1
        keyNavigationEnabled: true
        activeFocusOnTab: true
        boundsBehavior: Flickable.StopAtBounds
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        Accessible.name: "Historial de commits"
        onCurrentIndexChanged: if (currentItem) raiz.elegir(currentItem.hash, false)
        footer: QQC2.ToolButton {
            visible: raiz.espacio.estado.masHistorial === true
            width: lista.width
            text: "Cargar más commits"
            icon.name: "go-down"
            onClicked: raiz.espacio.masHistorial()
        }
        delegate: QQC2.ItemDelegate {
            id: fila
            required property int index
            required property string hash
            required property string corto
            required property string resumen
            required property string autor
            required property string hace
            required property var refs
            required property int columna
            required property var segmentos
            required property var colores
            required property int carriles
            required property bool cabeza
            width: ListView.view.width
            height: Kirigami.Units.gridUnit * 1.6
            padding: 0
            highlighted: hash === raiz.elegido || hash === raiz.comparado
            TapHandler {
                onTapped: (punto, boton) => {
                    lista.forceActiveFocus()
                    if (punto.modifiers & Qt.ControlModifier) { raiz.elegir(fila.hash, true); return }
                    if (lista.currentIndex === fila.index) raiz.elegir(fila.hash, false)
                    else lista.currentIndex = fila.index
                }
            }
            TapHandler { acceptedButtons: Qt.RightButton; onTapped: { menuCommit.hash = fila.hash; menuCommit.corto = fila.corto; menuCommit.resumen = fila.resumen; menuCommit.popup() } }
            Accessible.name: corto + " " + resumen + " · " + autor + " · " + hace
            // el grafo ocupa la fila entera de arriba abajo (fuera del relleno del delegado): así los carriles se tocan
            GrafoFila {
                id: grafo
                x: 0
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                width: Math.min(implicitWidth, Kirigami.Units.gridUnit * 10)
                segmentos: fila.segmentos
                colores: fila.colores
                columna: fila.columna
                carriles: fila.carriles
                cabeza: fila.cabeza
                resaltada: fila.highlighted
            }
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                Item { Layout.preferredWidth: grafo.width - fila.leftPadding; Layout.fillHeight: true }
                Repeater {
                    model: fila.refs
                    delegate: Rectangle {
                        required property string modelData
                        readonly property bool esEtiqueta: modelData.startsWith("tag: ")
                        readonly property bool esCabeza: modelData.startsWith("HEAD")
                        readonly property string texto: modelData.replace("tag: ", "").replace("HEAD -> ", "")
                        radius: Kirigami.Units.cornerRadius
                        color: esCabeza ? Kirigami.Theme.highlightColor : Qt.alpha(esEtiqueta ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.highlightColor, 0.18)
                        implicitWidth: chip.implicitWidth + Kirigami.Units.smallSpacing * 2
                        implicitHeight: chip.implicitHeight + 2
                        Layout.maximumWidth: Kirigami.Units.gridUnit * 10
                        RowLayout {
                            id: chip
                            anchors.centerIn: parent
                            spacing: 2
                            Kirigami.Icon { source: parent.parent.esEtiqueta ? "tag" : "vcs-branch"; implicitWidth: Kirigami.Units.iconSizes.small * 0.75; implicitHeight: implicitWidth; color: parent.parent.esCabeza ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor; isMask: true }
                            QQC2.Label { text: parent.parent.texto; font: Kirigami.Theme.smallFont; elide: Text.ElideMiddle; Layout.maximumWidth: Kirigami.Units.gridUnit * 8; color: parent.parent.esCabeza ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor }
                        }
                    }
                }
                QQC2.Label { text: fila.resumen; elide: Text.ElideRight; Layout.fillWidth: true; font.bold: fila.cabeza }
                QQC2.Label { text: fila.autor; color: Kirigami.Theme.disabledTextColor; elide: Text.ElideRight; Layout.maximumWidth: Kirigami.Units.gridUnit * 8 }
                QQC2.Label { text: fila.hace; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; Layout.preferredWidth: Kirigami.Units.gridUnit * 4.5 }
                QQC2.Label { text: fila.corto; font.family: Kirigami.Theme.fixedWidthFont.family; color: Kirigami.Theme.disabledTextColor; Layout.rightMargin: Kirigami.Units.smallSpacing }
            }
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 4
            visible: lista.count === 0
            text: raiz.espacio.estado.sinCommits ? "Todavía no hay commits" : "Sin historial"
            icon.name: "view-history"
        }
    }

    // ------------------------------------------------------------------ el commit elegido
    QQC2.SplitView {
        QQC2.SplitView.preferredHeight: Kirigami.Units.gridUnit * 16
        QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 8
        orientation: Qt.Horizontal
        visible: raiz.elegido !== ""

        ColumnLayout {
            QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 20
            QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 12
            spacing: Kirigami.Units.smallSpacing
            readonly property var c: raiz.espacio.commit
            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: (parent.c.comparando || "") !== ""
                type: Kirigami.MessageType.Information
                text: "Comparando " + (parent.c.comparando || "") + " → " + (parent.c.corto || "") + " (Ctrl+clic en otro commit cambia la comparación)"
                actions: [Kirigami.Action { text: "Volver al commit"; icon.name: "go-previous"; onTriggered: raiz.elegir(raiz.elegido, false) }]
            }
            Kirigami.Heading { level: 4; text: parent.c.resumen || ""; wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.leftMargin: Kirigami.Units.smallSpacing }
            QQC2.Label {
                text: (parent.c.autor || "") + " · " + (parent.c.fecha || "") + " · " + (parent.c.corto || "")
                color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; wrapMode: Text.WordWrap
                Layout.fillWidth: true; Layout.leftMargin: Kirigami.Units.smallSpacing
            }
            QQC2.Label { visible: text !== ""; text: parent.c.cuerpo || ""; wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.leftMargin: Kirigami.Units.smallSpacing; textFormat: Text.PlainText }
            Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Archivos (" + raiz.espacio.archivosCommit.filas + ")" }
            ListView {
                id: archivos
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: raiz.espacio.archivosCommit
                QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
                Accessible.name: "Archivos del commit"
                delegate: QQC2.ItemDelegate {
                    required property string tipo
                    required property string ruta
                    required property string nombre
                    required property string carpeta
                    width: ListView.view.width
                    highlighted: ruta === raiz.espacio.diferenciaCommit.ruta
                    onClicked: raiz.espacio.verArchivoCommit(ruta)
                    TapHandler { acceptedButtons: Qt.RightButton; onTapped: { menuArchivoCommit.ruta = parent.ruta; menuArchivoCommit.tipo = parent.tipo; menuArchivoCommit.popup() } }
                    Accessible.name: tipo + " " + ruta
                    contentItem: RowLayout {
                        QQC2.Label { text: parent.parent.tipo; font.family: Kirigami.Theme.fixedWidthFont.family; font.bold: true; Layout.preferredWidth: Kirigami.Units.gridUnit
                                     color: parent.parent.tipo === "A" ? Kirigami.Theme.positiveTextColor : parent.parent.tipo === "D" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.neutralTextColor }
                        QQC2.Label { text: parent.parent.nombre; elide: Text.ElideMiddle; Layout.fillWidth: true }
                        QQC2.Label { text: parent.parent.carpeta; elide: Text.ElideLeft; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; Layout.maximumWidth: Kirigami.Units.gridUnit * 7 }
                    }
                }
            }
        }
        VistaComparacion {
            QQC2.SplitView.fillWidth: true
            diferencia: raiz.espacio.diferenciaCommit
            nombreAccesible: "Diferencia del commit"
            mensajeVacio: "Elija un archivo del commit"
        }
    }

    QQC2.Menu {
        id: menuCommit
        property string hash: ""
        property string corto: ""
        property string resumen: ""
        QQC2.MenuItem { text: "Cherry-pick a la rama actual…"; icon.name: "vcs-commit"; enabled: !raiz.espacio.estado.fusion; onTriggered: raiz.pedirCherryPick(menuCommit.hash, menuCommit.corto, menuCommit.resumen) }
        QQC2.MenuSeparator {}
        QQC2.MenuItem { text: "Comparar con el elegido"; icon.name: "document-compare"; enabled: raiz.elegido !== "" && raiz.elegido !== menuCommit.hash; onTriggered: raiz.elegir(menuCommit.hash, true) }
        QQC2.MenuItem { text: "Crear una rama aquí…"; icon.name: "vcs-branch"; onTriggered: raiz.crearRamaEn(menuCommit.hash) }
        QQC2.MenuItem { text: "Crear una etiqueta aquí…"; icon.name: "tag"; onTriggered: raiz.etiquetarEn(menuCommit.hash) }
        QQC2.MenuSeparator {}
        QQC2.MenuItem { text: "Copiar el identificador"; icon.name: "edit-copy"; onTriggered: { copia.text = menuCommit.hash; copia.selectAll(); copia.copy() } }
    }
    QQC2.Menu {
        id: menuArchivoCommit
        property string ruta: ""
        property string tipo: ""
        QQC2.MenuItem { text: "Autoría en este commit (blame)…"; icon.name: "view-history"; enabled: menuArchivoCommit.tipo !== "D"; onTriggered: raiz.autoria(menuArchivoCommit.ruta, raiz.elegido) }
    }
    TextEdit { id: copia; visible: false }
}
