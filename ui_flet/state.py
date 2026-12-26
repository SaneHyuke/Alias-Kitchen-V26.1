"""Estado compartilhado do Alias Kitchen (Flet).

Os managers do core/ são reutilizados sem mudanças. Operações pesadas devem
rodar via run_bg()/run_task para não travar a interface.
"""
from __future__ import annotations

import asyncio
import logging
import threading
from collections import deque
from pathlib import Path
from typing import Callable, Deque, Dict, List, Optional

from core import samsung_csc
from core.android_bridge import get_storage_status, request_android_storage_permission_note
from core.avb import AvbManager
from core.binary_manager import BinaryManager
from core.boot import BootManager
from core.builder import Builder
from core.debloater import Debloater
from core.device_profiles import DeviceProfileManager
from core.extractor import Extractor
from core.i18n import I18n
from core.logger import get_logger, setup_logger
from core.partition import PartitionManager
from core.patching import PatchingManager
from core.plugins import PluginManager
from core.project_manager import Project, ProjectManager
from core.super_manager import SuperManager


class AppState:
    def __init__(self, locale: str = "pt_BR"):
        self.i18n = I18n(locale)

        # Core managers
        self.project_manager = ProjectManager()
        self.binaries = BinaryManager()
        self.extractor = Extractor(self.binaries)
        self.partitions = PartitionManager(self.binaries)
        self.boot = BootManager(self.binaries)
        self.debloater = Debloater()
        self.samsung_csc = samsung_csc
        self.patching = PatchingManager(self.binaries)
        self.builder = Builder(self.binaries)
        self.super_manager = SuperManager(self.binaries)
        self.avb = AvbManager(self.binaries)
        self.device_profiles = DeviceProfileManager()
        self.plugins = PluginManager()

        # UI state
        self.projects: List[Project] = []
        self.current_project: Optional[Project] = None
        self.logs: Deque[str] = deque(maxlen=4000)
        self.progress: float = 0.0
        self.status_text: str = "Pronto."
        self.selected_partition: str = ""

        # Callbacks registrados pela UI
        self._on_log: Optional[Callable[[str], None]] = None
        self._on_status: Optional[Callable[[str], None]] = None
        self._on_progress: Optional[Callable[[float], None]] = None
        self._on_projects: Optional[Callable[[], None]] = None
        self._on_toast: Optional[Callable[[str], None]] = None

        self.logger = setup_logger(listener=self._log_sink)
        self.core_log = get_logger()

    # -------- wiring --------
    def bind(self, *, on_log=None, on_status=None, on_progress=None, on_projects=None, on_toast=None):
        self._on_log = on_log
        self._on_status = on_status
        self._on_progress = on_progress
        self._on_projects = on_projects
        self._on_toast = on_toast

    def _emit(self, cb, *args):
        if cb is None:
            return
        try:
            cb(*args)
        except Exception:
            # nunca deixar callback de UI quebrar o core
            pass

    # -------- i18n --------
    def t(self, key: str, **kwargs) -> str:
        return self.i18n.t(key, **kwargs)

    def set_locale(self, locale: str) -> None:
        if locale:
            self.i18n.load(locale)

    # -------- logging --------
    def _log_sink(self, line: str) -> None:
        self.logs.append(line)
        self._emit(self._on_log, line)

    def log(self, line: str, level: int = logging.INFO) -> None:
        self.logger.log(level, line)

    # -------- status/progress --------
    def set_status(self, message: str) -> None:
        self.status_text = message
        self._emit(self._on_status, message)
        self.log(message)

    def set_progress(self, value: float) -> None:
        try:
            self.progress = max(0.0, min(1.0, float(value)))
        except Exception:
            self.progress = 0.0
        self._emit(self._on_progress, self.progress)

    def toast(self, message: str) -> None:
        self._emit(self._on_toast, str(message))

    # -------- projects --------
    def refresh_projects(self) -> List[Project]:
        self.projects = self.project_manager.list_projects()
        names = [p.name for p in self.projects]
        if self.current_project and self.current_project.name in names:
            try:
                self.current_project = self.project_manager.load_project(self.current_project.name)
            except Exception:
                self.current_project = None
        elif names:
            try:
                self.current_project = self.project_manager.load_project(names[0])
            except Exception:
                self.current_project = None
        else:
            self.current_project = None
        self._emit(self._on_projects)
        return self.projects

    def load_project(self, name: str) -> Optional[Project]:
        try:
            self.current_project = self.project_manager.load_project(name)
            self.set_status(f"Projeto: {name}")
            self._emit(self._on_projects)
            return self.current_project
        except Exception as exc:
            self.toast(str(exc))
            self.log(str(exc), logging.ERROR)
            return None

    def create_project(self, name: str, source_file: Optional[str] = None) -> Project:
        project = self.project_manager.create_project(name, source_file)
        self.current_project = project
        self.refresh_projects()
        self.log(f"[OK] Projeto {project.name} criado")
        return project

    def delete_project(self, name: str) -> None:
        self.project_manager.delete_project(name)
        if self.current_project and self.current_project.name == name:
            self.current_project = None
        self.refresh_projects()
        self.log(f"[OK] Projeto {name} excluído")

    def clean_project(self, name: str, keep_input: bool = True) -> Project:
        project = self.project_manager.clean_project(name, keep_input=keep_input)
        self.current_project = project
        self.refresh_projects()
        self.log(f"[OK] Projeto {name} limpo")
        return project

    def project_path(self, *parts: str) -> str:
        if not self.current_project:
            return ""
        return str(self.current_project.dir.joinpath(*parts))

    # -------- env helpers --------
    def storage_status(self) -> Dict[str, object]:
        return get_storage_status()

    def storage_note(self) -> str:
        status = self.storage_status()
        if status.get("is_android"):
            return request_android_storage_permission_note()
        return "Armazenamento local do desktop."

    def binary_counts(self) -> tuple[int, int]:
        statuses = self.binaries.status_all()
        return sum(1 for s in statuses if s.exists), len(statuses)

    def plugin_metas(self):
        try:
            return self.plugins.discover()
        except Exception as exc:
            self.log(f"Falha ao descobrir plugins: {exc}", logging.WARNING)
            return []

    def input_exists(self) -> bool:
        return bool(self.current_project and Path(self.current_project.input_dir).exists())
