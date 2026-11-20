// VistaPanorama — todos los repositorios del registro en una tabla (lo que antes era toda la ventana): para ver de un
// vistazo cuáles necesitan atención y operar por lotes sobre la selección (obtener, enviar, sincronizar: cada una con su
// previsualización). Doble clic abre el repositorio.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz

    property var repos
    property var acciones
    signal abrir(string nombre)
    readonly property alias tabla: tabla
    spacing: 0

    QQC2.ToolBar {
        Layout.fillWidth: true
        RowLayout {
            anchors.fill: parent
            Kirigami.Heading { level: 3; text: "Panorama"; Layout.leftMargin: Kirigami.Units.smallSpacing }
            QQC2.Label { text: raiz.repos.seleccion.length ? raiz.repos.seleccion.length + " seleccionados" : "Sin selección: las órdenes van sobre todos los habilitados"; color: Kirigami.Theme.disabledTextColor; Layout.fillWidth: true; elide: Text.ElideRight }
            BotonAccion { accion: raiz.acciones.accion("repo.analizar"); conTexto: true }
            BotonAccion { accion: raiz.acciones.accion("repo.obtener"); conTexto: true }
            BotonAccion { accion: raiz.acciones.accion("repo.enviar"); conTexto: true }
            BotonAccion { accion: raiz.acciones.accion("repo.sincronizar"); conTexto: true }
        }
    }
    TablaDatos {
        id: tabla
        Layout.fillWidth: true
        Layout.fillHeight: true
        modelo: raiz.repos.filtrado
        claveAjustes: "panorama"
        nivelesBorde: ["negativo", "neutro"]     // lo que pide atención, también con su borde
        mensajeVacio: raiz.repos.total === 0 ? "No hay repositorios en repos-config.yml: añada uno (Ctrl+N) o clone desde GitHub (Ctrl+Mayús+N)"
                                             : "Ningún repositorio coincide con el filtro"
        iconoVacio: "folder-git"
        columnas: [
            { ancho: 0, minimo: 9, conIcono: true },
            { ancho: 6, secundaria: true },
            { ancho: 11, semantica: true },       // 2026-11-19: el estado en su color, sin el emblema a todo color
            { ancho: 5.5 },
            { ancho: 1.8, alinear: "centro", mono: true },
            { ancho: 1.8, alinear: "centro", mono: true },
            { ancho: 12, secundaria: true, estrecho: true },
            { ancho: 5, secundaria: true, estrecho: true },
            { ancho: 14, secundaria: true, visible: false },
            { ancho: 14, secundaria: true, visible: false }
        ]
        onOrdenar: (columna, descendente) => raiz.repos.filtrado.ordenar(columna, descendente)
        onSeleccionCambiada: raiz.repos.fijarSeleccion(tabla.filasSeleccionadas())
        onFilaActualCambiada: fila => raiz.repos.fijarActual(fila)
        onActivada: fila => { const f = raiz.repos.modelo.fila(raiz.repos.filtrado.filaOrigen(fila)); if (f.nombre) raiz.abrir(f.nombre) }
        menuContextual: MenuAcciones {
            acciones: raiz.acciones
            conAtajos: false
            elementos: [
                { tipo: "accion", nombre: "repo.obtener" }, { tipo: "accion", nombre: "repo.enviar" }, { tipo: "accion", nombre: "repo.sincronizar" },
                { tipo: "separador" },
                { tipo: "accion", nombre: "archivo.dolphin" }, { tipo: "accion", nombre: "archivo.terminal" },
                { tipo: "separador" },
                { tipo: "accion", nombre: "repo.remotos" }, { tipo: "accion", nombre: "repo.configurar" }, { tipo: "accion", nombre: "repo.habilitar" }, { tipo: "accion", nombre: "repo.quitar" }
            ]
        }
    }
}
