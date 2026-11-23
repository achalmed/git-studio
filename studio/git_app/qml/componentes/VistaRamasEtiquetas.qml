// VistaRamasEtiquetas — ramas locales (con su remoto y cuántos commits van por delante o por detrás), remotas y
// etiquetas, como el panel izquierdo de Sublime Merge o GitKraken. Doble clic cambia a la rama (o crea la local que
// sigue a una remota); el menú y los botones de la fila: fusionar en la actual, crear una rama desde ella, borrar
// (eliminación, confirmada), etiquetar, borrar la etiqueta.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz

    property var espacio
    property var ventana
    signal nuevaRama(string desde)
    signal nuevaEtiqueta(string ref)
    spacing: 0

    function borrar(nombre, tipo) {
        if (tipo === "etiqueta") {
            ventana.confirmar({ titulo: "Borrar la etiqueta " + nombre, operacion: "eliminacion", operacionTexto: "Eliminación",
                                consecuencias: "La etiqueta «" + nombre + "» se borra de este repositorio (no del remoto, si ya la envió). El commit al que señala no cambia.",
                                textoAceptar: "Borrar la etiqueta", icono: "edit-delete", destructiva: true }, () => espacio.borrarEtiqueta(nombre))
            return
        }
        ventana.confirmar({ titulo: "Borrar la rama " + nombre, operacion: "eliminacion", operacionTexto: "Eliminación",
                            consecuencias: "La rama local «" + nombre + "» se borra. Si tiene commits que no están en otra rama, git se negará (y lo dirá); entonces puede fusionarla antes. El remoto no se toca.",
                            textoAceptar: "Borrar la rama", icono: "edit-delete", destructiva: true }, () => espacio.borrarRama(nombre, false))
    }
    function fusionar(nombre) {
        ventana.confirmar({ titulo: "Fusionar " + nombre + " en " + (espacio.estado.rama || ""), operacion: "escritura", operacionTexto: "Escritura",
                            consecuencias: "Se fusiona «" + nombre + "» en la rama actual «" + (espacio.estado.rama || "") + "» (git merge --no-edit). Si hay conflictos, la fusión queda a medias hasta resolverlos o abortarla.",
                            textoAceptar: "Fusionar", icono: "vcs-merge" }, () => espacio.fusionar(nombre))
    }

    QQC2.ToolBar {
        Layout.fillWidth: true
        RowLayout {
            anchors.fill: parent
            QQC2.ToolButton { text: "Nueva rama…"; icon.name: "vcs-branch"; display: QQC2.AbstractButton.TextBesideIcon; onClicked: raiz.nuevaRama("") }
            QQC2.ToolButton { text: "Nueva etiqueta…"; icon.name: "tag"; display: QQC2.AbstractButton.TextBesideIcon; onClicked: raiz.nuevaEtiqueta("") }
            Item { Layout.fillWidth: true }
            Kirigami.SearchField { id: buscar; Layout.preferredWidth: Kirigami.Units.gridUnit * 12; placeholderText: "Buscar rama o etiqueta"; Accessible.name: "Buscar rama o etiqueta" }
        }
    }

    ListView {
        id: lista
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: raiz.espacio.ramas
        keyNavigationEnabled: true
        activeFocusOnTab: true
        QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra }
        // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
        readonly property real anchoFila: width - (barra.visible && barra.size < 1 ? barra.width : 0)
        Accessible.name: "Ramas y etiquetas"
        section.property: "tipo"
        section.delegate: Kirigami.ListSectionHeader {
            required property string section
            width: ListView.view.anchoFila
            text: section === "local" ? "Ramas locales" : section === "remota" ? "Ramas remotas" : "Etiquetas"
        }
        delegate: QQC2.ItemDelegate {
            id: fila
            hoverEnabled: true
            background: FondoSeleccion { elegida: fila.highlighted; sobre: fila.hovered; pulsada: fila.pressed; foco: fila.visualFocus }
            required property string nombre
            required property string tipo
            required property bool actual
            required property string upstream
            required property int adelante
            required property int atras
            required property bool sinRemoto
            required property string objeto
            required property string asunto
            required property string hace
            required property int dias
            required property bool vencida
            width: ListView.view.anchoFila
            visible: buscar.text === "" || nombre.toLowerCase().includes(buscar.text.toLowerCase())
            height: visible ? implicitHeight : 0
            onDoubleClicked: if (tipo !== "etiqueta" && !actual) raiz.espacio.cambiarRama(nombre, tipo)
            TapHandler { acceptedButtons: Qt.RightButton; onTapped: { menu.nombre = fila.nombre; menu.tipo = fila.tipo; menu.actual = fila.actual; menu.popup() } }
            Accessible.name: (tipo === "etiqueta" ? "Etiqueta " : "Rama ") + nombre + (actual ? ", actual" : "") + (vencida ? ", wip de " + dias + " días, vencida" : "")
            QQC2.ToolTip.text: tipo === "etiqueta" ? asunto : (actual ? "Rama actual" : "Doble clic: cambiar a esta rama") + (asunto ? " · " + asunto : "")
                               + (vencida ? "\nRama wip de " + dias + " días: N 11.9 pide 7 como mucho; fusiónela en main o retírela" : "")
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                Kirigami.Icon { source: fila.tipo === "etiqueta" ? "tag" : (fila.tipo === "remota" ? "folder-cloud" : "vcs-branch"); implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
                QQC2.Label { text: fila.nombre; font.bold: fila.actual; elide: Text.ElideMiddle; Layout.fillWidth: true; color: Kirigami.Theme.textColor }
                // 2026-11-18: una rama wip/… de más de 7 días (N 11.9), en negativo; una al día, sus días en tenue
                // la rama wip de más de 7 días: su edad como etiqueta negativa (antes, la fila entera en rojo)
                EtiquetaNivel { visible: fila.dias >= 0 && fila.vencida; text: fila.dias + " días"; nivel: "negativo" }
                QQC2.Label { visible: fila.dias >= 0 && !fila.vencida; text: fila.dias + (fila.dias === 1 ? " día" : " días"); color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
                QQC2.Label { visible: fila.upstream !== ""; text: "→ " + fila.upstream + (fila.sinRemoto ? " (ya no existe)" : ""); color: fila.sinRemoto ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; elide: Text.ElideMiddle; Layout.maximumWidth: Kirigami.Units.gridUnit * 10 }
                QQC2.Label { visible: fila.adelante > 0; text: "↑" + fila.adelante; color: Kirigami.Theme.neutralTextColor; font.family: Kirigami.Theme.fixedWidthFont.family; Accessible.name: fila.adelante + " por enviar" }
                QQC2.Label { visible: fila.atras > 0; text: "↓" + fila.atras; color: Kirigami.Theme.activeTextColor; font.family: Kirigami.Theme.fixedWidthFont.family; Accessible.name: fila.atras + " por traer" }
                QQC2.Label { text: fila.objeto + " · " + fila.hace; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
                Kirigami.Icon { visible: fila.actual; source: "checkmark"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
                QQC2.ToolButton {
                    visible: !fila.actual && fila.tipo !== "etiqueta"
                    icon.name: "vcs-merge"; text: "Fusionar en la actual"; display: QQC2.AbstractButton.IconOnly
                    QQC2.ToolTip.text: text; QQC2.ToolTip.visible: hovered; Accessible.name: text + ": " + fila.nombre
                    onClicked: raiz.fusionar(fila.nombre)
                }
                QQC2.ToolButton {
                    icon.name: "overflow-menu"; text: "Más"; display: QQC2.AbstractButton.IconOnly
                    Accessible.name: "Más órdenes para " + fila.nombre
                    onClicked: { menu.nombre = fila.nombre; menu.tipo = fila.tipo; menu.actual = fila.actual; menu.popup() }
                }
            }
        }
        Kirigami.PlaceholderMessage { anchors.centerIn: parent; visible: lista.count === 0; text: "Sin ramas"; icon.name: "vcs-branch" }
    }

    QQC2.Menu {
        id: menu
        property string nombre: ""
        property string tipo: ""
        property bool actual: false
        QQC2.MenuItem { visible: menu.tipo !== "etiqueta"; text: menu.tipo === "remota" ? "Crear la rama local que la sigue" : "Cambiar a esta rama"; icon.name: "vcs-branch"; enabled: !menu.actual; onTriggered: raiz.espacio.cambiarRama(menu.nombre, menu.tipo) }
        QQC2.MenuItem { visible: menu.tipo !== "etiqueta"; text: "Fusionar en la rama actual…"; icon.name: "vcs-merge"; enabled: !menu.actual; onTriggered: raiz.fusionar(menu.nombre) }
        QQC2.MenuItem { text: "Crear una rama desde aquí…"; icon.name: "vcs-branch"; onTriggered: raiz.nuevaRama(menu.nombre) }
        QQC2.MenuItem { visible: menu.tipo !== "etiqueta"; text: "Etiquetar…"; icon.name: "tag"; onTriggered: raiz.nuevaEtiqueta(menu.nombre) }
        QQC2.MenuSeparator {}
        QQC2.MenuItem { visible: menu.tipo !== "remota"; text: menu.tipo === "etiqueta" ? "Borrar la etiqueta…" : "Borrar la rama…"; icon.name: "edit-delete"; enabled: !menu.actual; onTriggered: raiz.borrar(menu.nombre, menu.tipo) }
    }
}
