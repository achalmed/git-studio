// PanelRepositorios — los repositorios del registro, como la barra lateral de Fork: búsqueda, filtros por estado con
// su contador, cada repo con el emblema de su estado (los de Dolphin), su rama, lo que va por delante y por detrás y
// los cambios; agrupados por carpeta. Arriba, «Panorama»: todos en una tabla para operar por lotes.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz

    property var repos
    property bool panorama: false
    signal elegido(string nombre)
    signal verPanorama()
    readonly property alias buscador: buscar
    spacing: 0

    function enfocar() { buscar.forceActiveFocus(); buscar.selectAll() }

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
    Flow {
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.smallSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing
        Repeater {
            model: raiz.repos.filtros
            delegate: QQC2.ToolButton {
                required property var modelData
                text: modelData.texto + " " + modelData.contador
                icon.name: modelData.icono
                checkable: true
                checked: raiz.repos.filtro === modelData.nombre
                display: QQC2.AbstractButton.TextBesideIcon
                font: Kirigami.Theme.smallFont
                onClicked: raiz.repos.fijarFiltro(modelData.nombre)
                Accessible.name: modelData.texto + ", " + modelData.contador
            }
        }
    }
    QQC2.ItemDelegate {
        Layout.fillWidth: true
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
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        Accessible.name: "Repositorios"
        section.property: "grupo"
        section.criteria: ViewSection.FullString
        section.delegate: Kirigami.ListSectionHeader {
            required property string section
            width: ListView.view.width
            text: section
        }
        Keys.onReturnPressed: if (currentItem) raiz.elegido(currentItem.nombre)
        onCurrentIndexChanged: if (currentItem && activeFocus) raiz.elegido(currentItem.nombre)
        delegate: QQC2.ItemDelegate {
            id: fila
            required property int index
            required property string nombre
            required property bool habilitado
            readonly property var f: raiz.repos.modelo.fila(raiz.repos.filtrado.filaOrigen(index))
            width: ListView.view.width
            highlighted: !raiz.panorama && nombre === raiz.repos.actual
            opacity: habilitado ? 1 : 0.55
            onClicked: { lista.currentIndex = index; raiz.elegido(nombre) }
            Accessible.name: nombre + ", " + (f.estado || "") + (f.rama ? ", rama " + f.rama : "")
            QQC2.ToolTip.text: (f.ruta || "") + "\n" + (f.estado || "") + (f.ultimo ? "\n" + f.ultimo : "")
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay * 2
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                Kirigami.Icon { source: fila.f.icono || "folder-git"; implicitWidth: Kirigami.Units.iconSizes.smallMedium; implicitHeight: implicitWidth }
                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true
                    QQC2.Label { text: fila.nombre.split("/").pop(); elide: Text.ElideMiddle; Layout.fillWidth: true; font.bold: fila.highlighted }
                    QQC2.Label {
                        text: fila.habilitado ? (fila.f.rama || "") + (fila.f.modificados ? " · " + fila.f.modificados + " cambios" : "") : "desactivado"
                        color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; elide: Text.ElideRight; Layout.fillWidth: true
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
}
