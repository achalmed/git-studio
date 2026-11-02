"""git_app/controladores/ajustes.py — «Configurar Git Studio…»: las preferencias (QSettings) como propiedades que las
páginas de FormCard leen y escriben. Las mismas claves que 1.x, así que las preferencias se conservan; «tema» e «icon
size» ya no se usan (el tema es el del escritorio) y quedan sin tocar en el archivo.
"""

from __future__ import annotations

from gui_comun.qt import QObject, Property, Signal, Slot


class Ajustes(QObject):
    cambiado = Signal()
    guardado = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.s = settings

    def _get(self, nombre):
        return getattr(self.s, nombre)()

    usuarioGitHub = Property(str, lambda self: self.s.github_user(), lambda self, v: self.s.set_github_user(v.strip()), notify=cambiado)
    protocolo = Property(str, lambda self: self.s.clone_protocol(), lambda self, v: self.s.set_clone_protocol(v), notify=cambiado)
    profundidad = Property(str, lambda self: self.s.clone_depth(), lambda self, v: self.s.set_clone_depth(v.strip() or "1"), notify=cambiado)
    destinoClonado = Property(str, lambda self: self.s.clone_dest_dir(), lambda self, v: self.s.set_clone_dest_dir(v), notify=cambiado)
    diasActividad = Property(int, lambda self: self.s.activity_days(), lambda self, v: self.s.set_activity_days(int(v)), notify=cambiado)
    formato = Property(str, lambda self: self.s.export_format(), lambda self, v: self.s.set_export_format(v), notify=cambiado)
    carpetaInformes = Property(str, lambda self: self.s.reports_dir(), lambda self, v: self.s.set_reports_dir(v.strip()), notify=cambiado)
    fetchAlAnalizar = Property(bool, lambda self: self.s.fetch_on_status(), lambda self, v: self.s.set_fetch_on_status(bool(v)), notify=cambiado)

    @Slot()
    def guardar(self) -> None:
        self.s._s.sync()
        self.cambiado.emit()
        self.guardado.emit()
