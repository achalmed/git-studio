// VistaHistorial — el historial como protagonista (GitKraken, Sublime Merge): el grafo de carriles de todas las ramas
// con las referencias (HEAD, ramas, etiquetas) sobre cada commit; abajo, el commit elegido (autor, fecha, mensaje), sus
// archivos y la diferencia lado a lado. Ctrl+clic en otro commit compara los dos (la comparación de estados).
// 2026-11-10: un clic elige (antes la fila se rehacía en bucle y el primer clic se perdía); ↑ ↓ Re Pág Av Pág Inicio Fin
// recorren; si la lista se rehace, vuelve al commit elegido; el mensaje largo tiene su propio desplazamiento y no tapa
// los archivos; las divisiones se ven (Divisor).
// 2026-11-18 (rediseño aprobado, la forma de Fork): el grafo al centro y, a la derecha, el commit elegido con sus archivos
// (lo añadido y lo quitado de cada uno en verde y rojo del tema) y la diferencia debajo. Arriba del grafo, los cambios sin
// confirmar como una fila más (llevan a Cambios). Una rama wip de más de 7 días (N 11.9) lleva su etiqueta en negativo.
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
    signal verCambios()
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
    orientation: Qt.Horizontal
    handle: Divisor {}

    function elegir(hash, comparar) {
        if (comparar && raiz.elegido && hash !== raiz.elegido) { raiz.comparado = hash; espacio.compararCon(hash); return }
        raiz.elegido = hash; raiz.comparado = ""
        espacio.elegirCommit(hash)
    }

    // ------------------------------------------------------------------ el grafo
    ListView {
        id: lista
        QQC2.SplitView.fillWidth: true
        QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 18
        clip: true
        spacing: 0
        model: raiz.espacio.historial
        currentIndex: -1
        keyNavigationEnabled: false          // las flechas eligen (mover), no solo mueven la fila actual
        activeFocusOnTab: true
        boundsBehavior: Flickable.StopAtBounds
        QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra1 }
        // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
        readonly property real anchoFila: width - (barra1.visible && barra1.size < 1 ? barra1.width : 0)
        Accessible.name: "Historial de commits"
        function mover(paso) {
            if (count === 0) return
            const i = Math.max(0, Math.min(count - 1, (currentIndex < 0 ? -1 : currentIndex) + paso))
            currentIndex = i
            positionViewAtIndex(i, ListView.Contain)
            const c = raiz.espacio.historial.fila(i)
            if (c.hash) raiz.elegir(c.hash, false)
        }
        Keys.onUpPressed: mover(-1)
        Keys.onDownPressed: mover(1)
        Keys.onPressed: evento => {
            const pagina = Math.max(1, Math.floor(height / (Kirigami.Units.gridUnit * 1.6)) - 1)
            if (evento.key === Qt.Key_PageDown) { mover(pagina); evento.accepted = true }
            else if (evento.key === Qt.Key_PageUp) { mover(-pagina); evento.accepted = true }
            else if (evento.key === Qt.Key_Home) { mover(-count); evento.accepted = true }
            else if (evento.key === Qt.Key_End) { mover(count); evento.accepted = true }
        }
        // la lista se rehízo (un commit nuevo, otra rama): la fila actual vuelve al commit elegido, sin elegir otro
        Connections {
            target: raiz.espacio
            function onHistorialCambiado() { lista.currentIndex = raiz.elegido ? raiz.espacio.indiceDeCommit(raiz.elegido) : -1 }
        }
        // como en Fork: los cambios sin confirmar, una fila encima del último commit
        header: QQC2.ItemDelegate {
            visible: raiz.espacio.cuantosCambios > 0
            width: lista.anchoFila
            height: visible ? Kirigami.Units.gridUnit * 1.6 : 0
            icon.name: "document-edit"
            text: "Cambios sin confirmar (" + raiz.espacio.cuantosCambios + ")"
            font.italic: true
            onClicked: raiz.verCambios()
            Accessible.name: text + ": ir a Cambios"
            QQC2.ToolTip.text: "Ir a Cambios (Ctrl+2)"
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        }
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
            width: ListView.view.anchoFila
            height: Kirigami.Units.gridUnit * 1.6
            padding: 0
            highlighted: hash === raiz.elegido || hash === raiz.comparado
            hoverEnabled: true
            // 2026-11-19: la elegida, teñida (sin marca: el grafo ocupa ese borde); el texto conserva sus colores
            background: FondoSeleccion { elegida: fila.highlighted; sobre: fila.hovered; pulsada: fila.pressed; foco: fila.visualFocus; conMarca: false; redondeada: false }
            readonly property color tenue: Kirigami.Theme.disabledTextColor
            // un MouseArea encima: el ItemDelegate se quedaba con la pulsación y el TapHandler a veces no la veía
            MouseArea {
                anchors.fill: parent
                z: 1
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: raton => {
                    lista.forceActiveFocus()
                    if (raton.button === Qt.RightButton) {
                        menuCommit.hash = fila.hash; menuCommit.corto = fila.corto; menuCommit.resumen = fila.resumen; menuCommit.popup()
                        return
                    }
                    if (raton.modifiers & Qt.ControlModifier) { raiz.elegir(fila.hash, true); return }
                    lista.currentIndex = fila.index
                    raiz.elegir(fila.hash, false)
                }
            }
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
                resaltada: false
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
                        readonly property bool vencida: (raiz.espacio.estado.wipVencidas || []).indexOf(texto) >= 0
                        radius: Kirigami.Units.cornerRadius
                        color: esCabeza ? (vencida ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.highlightColor)
                                        : Qt.alpha(vencida ? Kirigami.Theme.negativeTextColor : esEtiqueta ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.highlightColor, 0.18)
                        QQC2.ToolTip.text: vencida ? "Rama wip de más de 7 días: fusiónela o retírela (N 11.9)" : ""
                        QQC2.ToolTip.visible: vencida && chipRaton.hovered
                        HoverHandler { id: chipRaton }
                        implicitWidth: chip.implicitWidth + Kirigami.Units.smallSpacing * 2
                        implicitHeight: chip.implicitHeight + 2
                        Layout.maximumWidth: Kirigami.Units.gridUnit * 10
                        RowLayout {
                            id: chip
                            anchors.centerIn: parent
                            spacing: 2
                            Kirigami.Icon { source: parent.parent.esEtiqueta ? "tag" : "vcs-branch"; implicitWidth: Kirigami.Units.iconSizes.small * 0.75; implicitHeight: implicitWidth; color: parent.parent.esCabeza ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor; isMask: true }
                            QQC2.Label { text: parent.parent.texto; font: Kirigami.Theme.smallFont; elide: Text.ElideMiddle; Layout.maximumWidth: Kirigami.Units.gridUnit * 8; color: parent.parent.esCabeza ? Kirigami.Theme.highlightedTextColor : parent.parent.vencida ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.textColor }
                        }
                    }
                }
                QQC2.Label { text: fila.resumen; elide: Text.ElideRight; Layout.fillWidth: true; font.bold: fila.cabeza; font.weight: fila.cabeza ? Font.Bold : fila.highlighted ? Font.DemiBold : Font.Normal }
                QQC2.Label { text: fila.autor; color: fila.tenue; elide: Text.ElideRight; Layout.maximumWidth: Kirigami.Units.gridUnit * 8 }
                QQC2.Label { text: fila.hace; color: fila.tenue; font: Kirigami.Theme.smallFont; Layout.preferredWidth: Kirigami.Units.gridUnit * 4.5 }
                QQC2.Label { text: fila.corto; font.family: Kirigami.Theme.fixedWidthFont.family; color: fila.tenue; Layout.rightMargin: Kirigami.Units.smallSpacing }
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

    // ------------------------------------------------------------------ el commit elegido, a la derecha
    Item {
        QQC2.SplitView.preferredWidth: Math.max(Kirigami.Units.gridUnit * 22, raiz.width * 0.46)
        QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 18

        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 4
            visible: raiz.elegido === ""
            text: "Elija un commit"
            explanation: "Su mensaje, sus archivos y la diferencia aparecen aquí. Ctrl+clic en otro compara los dos."
            icon.name: "vcs-commit"
        }

        QQC2.SplitView {
            anchors.fill: parent
            orientation: Qt.Vertical
            handle: Divisor { vertical: true }
            visible: raiz.elegido !== ""

            // el mensaje arriba (con su desplazamiento) y los archivos abajo, con una división que se arrastra
            QQC2.SplitView {
                id: columnaCommit
                QQC2.SplitView.preferredHeight: Kirigami.Units.gridUnit * 15
                QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 8
                orientation: Qt.Vertical
                handle: Divisor { vertical: true }
                readonly property var c: raiz.espacio.commit

                QQC2.ScrollView {
                    id: mensaje
                    QQC2.SplitView.preferredHeight: Math.min(textoMensaje.implicitHeight + Kirigami.Units.smallSpacing * 2, columnaCommit.height * 0.45)
                    QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 3
                    contentWidth: availableWidth
                    clip: true

                    ColumnLayout {
                        id: textoMensaje
                        width: mensaje.availableWidth
                        spacing: Kirigami.Units.smallSpacing
                        readonly property var c: columnaCommit.c
                        Kirigami.InlineMessage {
                            Layout.fillWidth: true
                            visible: (textoMensaje.c.comparando || "") !== ""
                            type: Kirigami.MessageType.Information
                            text: "Comparando " + (textoMensaje.c.comparando || "") + " → " + (textoMensaje.c.corto || "") + " (Ctrl+clic en otro commit cambia la comparación)"
                            actions: [Kirigami.Action { text: "Volver al commit"; icon.name: "go-previous"; onTriggered: raiz.elegir(raiz.elegido, false) }]
                        }
                        Kirigami.Heading {
                            level: 4; text: textoMensaje.c.resumen || ""; wrapMode: Text.WordWrap
                            Layout.fillWidth: true; Layout.leftMargin: Kirigami.Units.smallSpacing; Layout.rightMargin: Kirigami.Units.smallSpacing
                        }
                        QQC2.Label {
                            text: (textoMensaje.c.autor || "") + " · " + (textoMensaje.c.fecha || "") + " · " + (textoMensaje.c.corto || "")
                            color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; wrapMode: Text.WordWrap
                            Layout.fillWidth: true; Layout.leftMargin: Kirigami.Units.smallSpacing
                        }
                        QQC2.Label {
                            visible: text !== ""; text: textoMensaje.c.cuerpo || ""; wrapMode: Text.WordWrap; textFormat: Text.PlainText
                            Layout.fillWidth: true; Layout.leftMargin: Kirigami.Units.smallSpacing; Layout.rightMargin: Kirigami.Units.smallSpacing
                            Layout.bottomMargin: Kirigami.Units.smallSpacing
                        }
                    }
                }

                ColumnLayout {
                    spacing: 0
                    QQC2.SplitView.fillHeight: true
                    QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 4
                    Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Archivos (" + raiz.espacio.archivosCommit.filas + ")" }
                    ListView {
                        id: archivos
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
                        readonly property real anchoFila: width - (barra2.visible && barra2.size < 1 ? barra2.width : 0)
                        model: raiz.espacio.archivosCommit
                        QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra2 }
                        Accessible.name: "Archivos del commit"
                        delegate: QQC2.ItemDelegate {
                            id: archivo
            hoverEnabled: true
            background: FondoSeleccion { elegida: archivo.highlighted; sobre: archivo.hovered; pulsada: archivo.pressed; foco: archivo.visualFocus }
                            required property string tipo
                            required property string ruta
                            required property string nombre
                            required property string carpeta
                            required property int anadidas
                            required property int quitadas
                            width: ListView.view.anchoFila
                            highlighted: ruta === raiz.espacio.diferenciaCommit.ruta
                            onClicked: raiz.espacio.verArchivoCommit(ruta)
                            TapHandler { acceptedButtons: Qt.RightButton; onTapped: { menuArchivoCommit.ruta = archivo.ruta; menuArchivoCommit.tipo = archivo.tipo; menuArchivoCommit.popup() } }
                            Accessible.name: tipo + " " + ruta + (anadidas >= 0 ? ", " + anadidas + " líneas añadidas, " + quitadas + " quitadas" : ", binario")
                            QQC2.ToolTip.text: ruta
                            QQC2.ToolTip.visible: hovered
                            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                            contentItem: RowLayout {
                                QQC2.Label {
                                    text: archivo.tipo; font.family: Kirigami.Theme.fixedWidthFont.family; font.bold: true; Layout.preferredWidth: Kirigami.Units.gridUnit
                                    color: archivo.tipo === "A" ? Kirigami.Theme.positiveTextColor : archivo.tipo === "D" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.neutralTextColor
                                }
                                QQC2.Label { text: archivo.nombre; elide: Text.ElideMiddle; Layout.fillWidth: true }
                                QQC2.Label { text: archivo.carpeta; elide: Text.ElideLeft; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; Layout.maximumWidth: Kirigami.Units.gridUnit * 7 }
                                QQC2.Label { visible: archivo.anadidas > 0; text: "+" + archivo.anadidas; color: Kirigami.Theme.positiveTextColor; font.family: Kirigami.Theme.fixedWidthFont.family }
                                QQC2.Label { visible: archivo.quitadas > 0; text: "−" + archivo.quitadas; color: Kirigami.Theme.negativeTextColor; font.family: Kirigami.Theme.fixedWidthFont.family }
                                QQC2.Label { visible: archivo.anadidas < 0; text: "binario"; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
                            }
                        }
                    }
                }
            }
            VistaComparacion {
                QQC2.SplitView.fillHeight: true
                QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 6
                diferencia: raiz.espacio.diferenciaCommit
                nombreAccesible: "Diferencia del commit"
                mensajeVacio: "Elija un archivo del commit"
            }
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
        QQC2.MenuItem { text: "Abrir en " + raiz.espacio.nombreEditor; icon.name: "document-edit"; visible: raiz.espacio.hayEditor; height: visible ? implicitHeight : 0; enabled: menuArchivoCommit.tipo !== "D"; onTriggered: raiz.espacio.abrirArchivoEnEditor(menuArchivoCommit.ruta) }
        QQC2.MenuItem { text: "Autoría en este commit (blame)…"; icon.name: "view-history"; enabled: menuArchivoCommit.tipo !== "D"; onTriggered: raiz.autoria(menuArchivoCommit.ruta, raiz.elegido) }
    }
    TextEdit { id: copia; visible: false }
}
