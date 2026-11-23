// PanelRepositorios — los repositorios del registro, como la barra lateral de Fork: búsqueda, filtros por estado con
// su contador, cada repo con el emblema de su estado (los de Dolphin), su rama, lo que va por delante y por detrás y
// los cambios; agrupados por carpeta. Arriba, «Panorama»: todos en una tabla para operar por lotes.
// 2026-11-10: los grupos son los del registro (`group:`; si no, la carpeta), con su contador, y se pliegan con un clic
// (se recuerda); el botón derecho sobre un repo abre sus acciones (configurar, poner en un grupo, quitar…).
// 2026-11-18 (rediseño aprobado): un punto en color neutro junto al nombre si hay cambios sin confirmar, y una línea en
// color negativo con las ramas wip de más de 7 días (N 11.9: «wip/<fecha>-<tema>, de 7 días como mucho»).
import QtQuick
import QtCore
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz

    property var repos
    property bool panorama: false
    signal elegido(string nombre)
    signal verPanorama()
    readonly property alias buscador: buscar
    spacing: 0

    function enfocar() { buscar.forceActiveFocus(); buscar.selectAll() }

    // los grupos plegados, por nombre (se guardan entre sesiones)
    Settings { id: ajustesPanel; category: "PanelRepositorios"; property string plegados: "{}" }
    property var plegados: { try { return JSON.parse(ajustesPanel.plegados) } catch (e) { return {} } }
    function plegar(grupo) {
        const p = Object.assign({}, plegados)
        if (p[grupo]) delete p[grupo]; else p[grupo] = true
        ajustesPanel.plegados = JSON.stringify(p)
    }
    readonly property var contadores: {
        const m = {}
        for (const g of raiz.repos.grupos) m[g.texto] = g.contador
        return m
    }

    Kirigami.SearchField {
        id: buscar
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        placeholderText: "Buscar repositorio (Ctrl+F)"
        onTextChanged: raiz.repos.filtrado.filtrar(text)
        Keys.onDownPressed: { lista.forceActiveFocus(); if (lista.currentIndex < 0) lista.currentIndex = 0 }
        Keys.onEscapePressed: text = ""
        Accessible.name: "Buscar repositorio"
    }
    // 2026-11-19: los filtros como píldoras con su recuento (OpcionColor de gui-comun 4.2): el elegido teñido y con
    // borde; los que no tienen nada que mostrar se ocultan (Todos siempre); los de problemas llevan el punto negativo
    Flow {
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.smallSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        Layout.bottomMargin: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing / 2
        Repeater {
            model: raiz.repos.filtros
            delegate: OpcionColor {
                required property var modelData
                visible: modelData.nombre === "todos" || modelData.contador > 0 || raiz.repos.filtro === modelData.nombre
                text: modelData.texto + "  " + modelData.contador
                color: modelData.nombre === "problemas" || modelData.nombre === "wip" ? Kirigami.Theme.negativeTextColor : "transparent"
                icon.name: modelData.nombre === "problemas" || modelData.nombre === "wip" ? "" : modelData.icono
                compacta: true
                elegida: raiz.repos.filtro === modelData.nombre
                onClicked: raiz.repos.fijarFiltro(modelData.nombre)
                Accessible.name: modelData.texto + ", " + modelData.contador + (elegida ? ", elegido" : "")
            }
        }
    }
    QQC2.ItemDelegate {
        id: panorama
        Layout.fillWidth: true
        hoverEnabled: true
        leftInset: Kirigami.Units.smallSpacing / 2
        rightInset: Kirigami.Units.smallSpacing / 2
        background: FondoSeleccion { elegida: panorama.highlighted; sobre: panorama.hovered; pulsada: panorama.pressed; foco: panorama.visualFocus }
        contentItem: RowLayout {
            spacing: Kirigami.Units.smallSpacing
            Kirigami.Icon { source: "view-list-details"; isMask: true; color: Kirigami.Theme.textColor; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
            QQC2.Label { text: panorama.text; font.weight: panorama.highlighted ? Font.DemiBold : Font.Normal; Layout.fillWidth: true }
        }
        text: "Panorama de todos"
        icon.name: "view-list-details"
        highlighted: raiz.panorama
        onClicked: raiz.verPanorama()
        QQC2.ToolTip.text: "Todos los repositorios en una tabla, para operar por lotes (Ctrl+0)"
        QQC2.ToolTip.visible: hovered
    }
    Kirigami.Separator { Layout.fillWidth: true }
    // 2026-11-10: lo que hay en el directorio base y no está en el registro (sin los dañados ni los ignorados)
    Kirigami.InlineMessage {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        visible: raiz.repos.sinRegistrar > 0
        type: Kirigami.MessageType.Information
        text: raiz.repos.sinRegistrar === 1 ? "1 repositorio del directorio base no está en el registro"
                                            : raiz.repos.sinRegistrar + " repositorios del directorio base no están en el registro"
        actions: [ Kirigami.Action { text: "Revisar…"; icon.name: "edit-find"; onTriggered: studio.acciones.ejecutar("archivo.descubrir") } ]
    }

    ListView {
        id: lista
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.repos.filtrado
        currentIndex: -1
        keyNavigationEnabled: true
        activeFocusOnTab: true
        QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
        // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
        readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
        Accessible.name: "Repositorios"
        section.property: "grupo"
        section.criteria: ViewSection.FullString
        section.delegate: QQC2.ItemDelegate {
            id: seccion
            required property string section
            readonly property bool plegado: raiz.plegados[section] === true
            width: ListView.view.anchoFila
            topPadding: Kirigami.Units.smallSpacing
            bottomPadding: Kirigami.Units.smallSpacing
            onClicked: raiz.plegar(section)
            Accessible.name: section + ", " + (raiz.contadores[section] || 0) + " repositorios, " + (plegado ? "plegado" : "desplegado")
            QQC2.ToolTip.text: plegado ? "Desplegar el grupo" : "Plegar el grupo"
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay * 2
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                Kirigami.Icon { source: seccion.plegado ? "arrow-right" : "arrow-down"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth; color: Kirigami.Theme.disabledTextColor; isMask: true }
                QQC2.Label { text: seccion.section; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true; color: Kirigami.Theme.disabledTextColor }
                QQC2.Label { text: raiz.contadores[seccion.section] || ""; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor }
            }
        }
        Keys.onReturnPressed: if (currentItem) raiz.elegido(currentItem.nombre)
        onCurrentIndexChanged: if (currentItem && activeFocus) raiz.elegido(currentItem.nombre)
        delegate: QQC2.ItemDelegate {
            id: fila
            required property int index
            required property string nombre
            required property bool habilitado
            required property string grupo
            readonly property var f: raiz.repos.modelo.fila(raiz.repos.filtrado.filaOrigen(index))
            readonly property bool plegada: raiz.plegados[grupo] === true && nombre !== raiz.repos.actual
            visible: !plegada
            height: plegada ? 0 : implicitHeight
            width: ListView.view.anchoFila
            highlighted: !raiz.panorama && nombre === raiz.repos.actual
            hoverEnabled: true
            leftInset: Kirigami.Units.smallSpacing / 2
            rightInset: Kirigami.Units.smallSpacing / 2
            topInset: 1
            bottomInset: 1
            leftPadding: Kirigami.Units.largeSpacing
            background: FondoSeleccion { elegida: fila.highlighted; sobre: fila.hovered; pulsada: fila.pressed; foco: fila.visualFocus }
            opacity: habilitado ? 1 : 0.55
            onClicked: { lista.currentIndex = index; raiz.elegido(nombre) }
            TapHandler {
                acceptedButtons: Qt.RightButton
                onTapped: { lista.currentIndex = fila.index; raiz.elegido(fila.nombre); menuRepo.popup() }
            }
            readonly property var vencidas: f.wip_vencidas || []
            readonly property string textoWip: vencidas.length === 0 ? ""
                : vencidas[0].rama + " · " + vencidas[0].dias + " días" + (vencidas.length > 1 ? " (+" + (vencidas.length - 1) + ")" : "")
            Accessible.name: nombre + ", " + (f.estado || "") + (f.rama ? ", rama " + f.rama : "")
                             + (vencidas.length ? ", " + vencidas.length + (vencidas.length === 1 ? " rama wip vencida" : " ramas wip vencidas") : "")
            QQC2.ToolTip.text: (f.ruta || "") + "\n" + (f.estado || "") + (f.ultimo ? "\n" + f.ultimo : "")
                               + vencidas.map(w => "\n" + w.rama + ": " + w.dias + " días (N 11.9: 7 como mucho)").join("")
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay * 2
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                // 2026-11-19: la carpeta del repositorio, monocroma, con un punto del color de su estado (antes, el emblema de
                // Dolphin a todo color: naranja, rojo, verde, azul, rosa); «al día» e «inactivo» sin punto: lo normal no grita
                Item {
                    implicitWidth: Kirigami.Units.iconSizes.smallMedium
                    implicitHeight: implicitWidth
                    Layout.alignment: Qt.AlignVCenter
                    Kirigami.Icon { anchors.fill: parent; source: "folder-git"; isMask: true; color: fila.habilitado ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor; opacity: 0.85 }
                    Rectangle {
                        readonly property string nivel: fila.f.nivel || ""
                        visible: fila.habilitado && nivel !== "" && nivel !== "positivo" && nivel !== "inactivo"
                        anchors.right: parent.right
                        anchors.bottom: parent.bottom
                        anchors.margins: -Kirigami.Units.smallSpacing / 2
                        width: Kirigami.Units.smallSpacing * 2.5
                        height: width
                        radius: width / 2
                        color: nivel === "negativo" ? Kirigami.Theme.negativeTextColor : nivel === "activo" ? Kirigami.Theme.activeTextColor : Kirigami.Theme.neutralTextColor
                        border.width: 2
                        border.color: Kirigami.Theme.backgroundColor
                    }
                }
                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true
                    RowLayout {
                        spacing: Kirigami.Units.smallSpacing
                        Layout.fillWidth: true
                        QQC2.Label { text: fila.nombre.split("/").pop(); elide: Text.ElideMiddle; Layout.fillWidth: true; font.weight: fila.highlighted ? Font.DemiBold : Font.Normal }
                        // el punto de «hay cambios»: un carácter del tipo de letra, en el color neutro del tema
                        QQC2.Label {
                            visible: fila.habilitado && ((fila.f.modificados || 0) > 0 || fila.f.clave === "cambios")
                            text: "●"
                            color: Kirigami.Theme.neutralTextColor
                            font: Kirigami.Theme.smallFont
                            Accessible.name: "con cambios sin confirmar"
                        }
                    }
                    QQC2.Label {
                        text: fila.habilitado ? (fila.f.rama || "") + (fila.f.modificados ? " · " + fila.f.modificados + " cambios" : "") : "desactivado"
                        color: Kirigami.Theme.disabledTextColor
                        font: Kirigami.Theme.smallFont; elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    RowLayout {
                        visible: fila.textoWip !== ""
                        spacing: Kirigami.Units.smallSpacing
                        Layout.fillWidth: true
                        Kirigami.Icon {
                            source: "vcs-branch"; isMask: true
                            color: Kirigami.Theme.negativeTextColor
                            implicitWidth: Kirigami.Units.iconSizes.small * 0.75; implicitHeight: implicitWidth
                        }
                        QQC2.Label {
                            text: fila.textoWip
                            color: Kirigami.Theme.negativeTextColor
                            font: Kirigami.Theme.smallFont; elide: Text.ElideMiddle; Layout.fillWidth: true
                        }
                    }
                }
                QQC2.Label { visible: (fila.f.adelante || 0) > 0; text: "↑" + fila.f.adelante; color: Kirigami.Theme.neutralTextColor; font.family: Kirigami.Theme.fixedWidthFont.family; Accessible.name: fila.f.adelante + " por enviar" }
                QQC2.Label { visible: (fila.f.atras || 0) > 0; text: "↓" + fila.f.atras; color: Kirigami.Theme.activeTextColor; font.family: Kirigami.Theme.fixedWidthFont.family; Accessible.name: fila.f.atras + " por traer" }
            }
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 2
            visible: lista.count === 0
            text: raiz.repos.total === 0 ? "No hay repositorios" : "Ninguno coincide"
            explanation: raiz.repos.total === 0 ? "Busque los del directorio base (Ctrl+Alt+N), añada uno (Ctrl+N) o clone desde GitHub (Ctrl+Mayús+N)" : ""
            icon.name: "folder-git"
        }
    }
    QQC2.ToolBar {
        Layout.fillWidth: true
        position: QQC2.ToolBar.Footer
        RowLayout {
            anchors.fill: parent
            QQC2.ToolButton { icon.name: "list-add"; text: "Añadir repositorio"; display: QQC2.AbstractButton.IconOnly; QQC2.ToolTip.text: text + " (Ctrl+N)"; QQC2.ToolTip.visible: hovered; onClicked: studio.acciones.ejecutar("archivo.anadir") }
            QQC2.ToolButton { icon.name: "download"; text: "Clonar desde GitHub"; display: QQC2.AbstractButton.IconOnly; QQC2.ToolTip.text: text + " (Ctrl+Mayús+N)"; QQC2.ToolTip.visible: hovered; onClicked: studio.acciones.ejecutar("archivo.clonar") }
            Item { Layout.fillWidth: true }
            QQC2.Label { text: raiz.repos.total + " en el registro"; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
        }
    }
    MenuAcciones {
        id: menuRepo
        acciones: studio.acciones
        conAtajos: false
        elementos: [
            { tipo: "accion", nombre: "repo.obtener" }, { tipo: "accion", nombre: "repo.enviar" }, { tipo: "accion", nombre: "repo.sincronizar" },
            { tipo: "separador" },
            { tipo: "accion", nombre: "archivo.dolphin" }, { tipo: "accion", nombre: "archivo.terminal" },
            { tipo: "separador" },
            { tipo: "accion", nombre: "repo.configurar" }, { tipo: "accion", nombre: "repo.agrupar" }, { tipo: "accion", nombre: "repo.habilitar" }, { tipo: "accion", nombre: "repo.quitar" }
        ]
    }
}
