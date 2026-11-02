"""git_app/controladores/informes.py — «Informe de sincronización…» y «Estadísticas de actividad»: la vista
alternativa del centro. Genera el informe de estado (Markdown o CSV, `report_service`) con la actividad reciente,
lista los generados (historial en QSettings), los abre y los borra; la actividad por repo en N días se consulta sola.
"""

from __future__ import annotations

import os
import subprocess

from gui_comun.modelos import ModeloLista
from gui_comun.qt import QObject, Property, Signal, Slot

from git_app.services import report_service, status_service


class Informes(QObject):
    cambiado = Signal()
    aviso = Signal(str, str)
    generado = Signal(str)

    def __init__(self, settings, repositorios, history, consola, tareas, parent=None):
        super().__init__(parent)
        self.settings, self.repos, self.history, self.consola, self.tareas = settings, repositorios, history, consola, tareas
        self._lista = ModeloLista(("cuando", "ruta", "nombre", "existe"), parent=self)
        self._actividad = ModeloLista(("repo", "commits"), parent=self)
        self._dias_actividad = 0
        self.recargar()

    lista = Property(QObject, lambda self: self._lista, constant=True)
    actividad = Property(QObject, lambda self: self._actividad, constant=True)

    def recargar(self) -> None:
        self.lista.poner([{"cuando": r["when"], "ruta": r["path"], "nombre": os.path.basename(r["path"]), "existe": os.path.isfile(r["path"])}
                          for r in self.history.reports()])
        self.cambiado.emit()

    @Property(str, notify=cambiado)
    def formato(self) -> str:
        return self.settings.export_format()

    @Property(int, notify=cambiado)
    def dias(self) -> int:
        return self.settings.activity_days()

    @Property(str, notify=cambiado)
    def carpeta(self) -> str:
        return self.settings.reports_dir()

    @Property(bool, notify=cambiado)
    def fetch(self) -> bool:
        return self.settings.fetch_on_status()

    @Property(int, notify=cambiado)
    def diasActividad(self) -> int:
        return self._dias_actividad

    @Slot(str, result=str)
    def rutaSugerida(self, formato: str) -> str:
        carpeta = self.settings.reports_dir() or os.path.expanduser("~")
        return os.path.join(carpeta, report_service.suggest_filename(formato))

    @Slot(str, str, int, bool)
    def generar(self, ruta: str, formato: str, dias: int, fetch: bool) -> None:
        ruta = ruta.strip()
        if not ruta:
            self.aviso.emit("Indica dónde guardar el informe.", "aviso")
            return
        if not ruta.endswith((".md", ".csv")):
            ruta += "." + formato
        self.settings.set_export_format(formato)
        self.settings.set_activity_days(dias)
        config = self.repos.config_service.load()
        try:
            os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
        except OSError as exc:
            self.aviso.emit(f"No se pudo crear la carpeta del informe: {exc}", "error")
            return

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            estados = status_service.collect_all(config, fetch=fetch, progress_cb=progress_cb, cancel_cb=cancel_cb, message_cb=message_cb)
            actividad = status_service.recent_activity(config, dias, cancel_cb=cancel_cb)
            report_service.write_report(ruta, estados, actividad, dias)
            return estados

        def listo(estados):
            self.history.add_report("reports", ruta)
            self.history.add_operation("reports", f"informe generado: {ruta}")
            self.consola.registrar("ok", f"Informe guardado en {ruta}")
            self.recargar()
            self.generado.emit(ruta)
            self.repos.reanalizar([s.name for s in estados])

        self.tareas.funcion("Generando informe…", trabajo, al_terminar=listo,
                            al_fallar=lambda e: self.aviso.emit(f"No se pudo generar el informe: {e}", "error"))

    @Slot(str)
    def abrir(self, ruta: str) -> None:
        if not os.path.isfile(ruta):
            self.aviso.emit(f"El archivo ya no existe: {ruta}", "aviso")
            self.recargar()
            return
        subprocess.Popen(["xdg-open", ruta])

    @Slot(str, str, result=str)
    def borrar(self, ruta: str, cuando: str) -> str:
        try:
            os.remove(ruta)
        except FileNotFoundError:
            pass
        except OSError as exc:
            return str(exc)
        self.history.remove_report(ruta, cuando)
        self.recargar()
        return ""

    @Slot(int)
    def consultarActividad(self, dias: int) -> None:
        config = self.repos.config_service.load()

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            return status_service.recent_activity(config, dias, progress_cb=progress_cb, cancel_cb=cancel_cb)

        def listo(filas):
            self._dias_actividad = dias
            self.actividad.poner([{"repo": n, "commits": c} for n, c in sorted(filas, key=lambda x: -x[1])])
            self.cambiado.emit()

        self.tareas.funcion(f"Actividad de {dias} días…", trabajo, silenciosa=True, al_terminar=listo)
