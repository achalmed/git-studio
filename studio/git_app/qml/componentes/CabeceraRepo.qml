// CabeceraRepo — la cabecera del repositorio abierto (GitHub Desktop, Fork): su nombre, la rama actual (un menú para
// cambiar), el remoto que sigue, lo que va por delante y por detrás, y las órdenes con el remoto: Traer, Obtener, Enviar
// (con el número de commits) y Sincronizar; Actualizar (F5) delante; Positron, Dolphin y la terminal a la derecha.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ToolBar {
    id: raiz

    property var espacio
    property var acciones
    readonly property var e: espacio.estado
    position: QQC2.ToolBar.Header
    Accessible.name: "Repositorio " + espacio.nombre

    RowLayout {
        anchors.fill: parent
        spacing: Kirigami.Units.smallSpacing
        Kirigami.Icon { source: "folder-git"; isMask: true; color: Kirigami.Theme.textColor; opacity: 0.8; implicitWidth: Kirigami.Units.iconSizes.medium; implicitHeight: implicitWidth; Layout.leftMargin: Kirigami.Units.smallSpacing }
        ColumnLayout {
            spacing: 0
            Kirigami.Heading { level: 3; text: raiz.espacio.nombre; elide: Text.ElideMiddle; Layout.maximumWidth: Kirigami.Units.gridUnit * 18 }
            QQC2.Label { text: raiz.espacio.rutaCorta; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; elide: Text.ElideMiddle; Layout.maximumWidth: Kirigami.Units.gridUnit * 18 }
        }
        QQC2.ToolSeparator {}
        QQC2.ToolButton {
            id: botonRama
            icon.name: "vcs-branch"
            text: raiz.e.rama || "—"
            display: QQC2.AbstractButton.TextBesideIcon
            font.bold: true
            onClicked: menuRamas.popup(botonRama, 0, botonRama.height)
            QQC2.ToolTip.text: "Cambiar de rama"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Rama actual: " + text + ". Cambiar de rama"
        }
        QQC2.Label { visible: !!raiz.e.upstream; text: "→ " + (raiz.e.upstream || ""); color: Kirigami.Theme.disabledTextColor; elide: Text.ElideMiddle; Layout.maximumWidth: Kirigami.Units.gridUnit * 10 }
        EtiquetaNivel { visible: !raiz.e.upstream && !!raiz.e.rama; text: "sin remoto"; nivel: "neutro" }
        EtiquetaNivel { visible: raiz.e.fusion === true; text: "fusión en curso"; nivel: "negativo" }
        Item { Layout.fillWidth: true }
        // 2026-11-28: releer el repositorio y el estado de todos sin ir al remoto (la acción de F5)
        BotonAccion { accion: raiz.acciones.accion("repo.analizar"); conTexto: false }
        QQC2.ToolSeparator {}
        // 2026-11-19: las órdenes con el remoto, juntas en un pozo (gui-comun 4.2); Dolphin y la terminal, aparte
        GrupoOpciones {
            titulo: "Con el remoto"
            BotonAccion { accion: raiz.acciones.accion("repo.traer"); conTexto: true }
            BotonAccion { accion: raiz.acciones.accion("repo.obtener"); conTexto: true; text: "Obtener" + ((raiz.e.atras || 0) > 0 ? " ↓" + raiz.e.atras : "") }
            BotonAccion { accion: raiz.acciones.accion("repo.enviar"); conTexto: true; text: "Enviar" + ((raiz.e.adelante || 0) > 0 ? " ↑" + raiz.e.adelante : "") }
            BotonAccion { accion: raiz.acciones.accion("repo.sincronizar"); conTexto: true }
        }
        QQC2.ToolSeparator {}
        // 2026-11-28: el archivo elegido, en la ventana de Positron ya abierta
        BotonAccion { accion: raiz.acciones.accion("archivo.editor"); conTexto: false; visible: raiz.espacio.hayEditor }
        BotonAccion { accion: raiz.acciones.accion("archivo.dolphin"); conTexto: false }
        BotonAccion { accion: raiz.acciones.accion("archivo.terminal"); conTexto: false }
    }

    QQC2.Menu {
        id: menuRamas
        title: "Ramas"
        Instantiator {
            model: raiz.espacio.ramas
            delegate: QQC2.MenuItem {
                required property string nombre
                required property string tipo
                required property bool actual
                visible: tipo === "local"
                height: visible ? implicitHeight : 0
                text: nombre
                checkable: true
                checked: actual
                onTriggered: if (!actual) raiz.espacio.cambiarRama(nombre, tipo)
            }
            onObjectAdded: (i, o) => menuRamas.insertItem(i, o)
            onObjectRemoved: (i, o) => menuRamas.removeItem(o)
        }
        QQC2.MenuSeparator {}
        QQC2.MenuItem { text: "Nueva rama…"; icon.name: "vcs-branch"; onTriggered: raiz.acciones.ejecutar("rama.nueva") }
        QQC2.MenuItem { text: "Todas las ramas y etiquetas"; icon.name: "view-list-tree"; onTriggered: raiz.acciones.ejecutar("ver.ramas") }
    }
}
