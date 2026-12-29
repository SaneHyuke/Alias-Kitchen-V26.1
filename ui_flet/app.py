from __future__ import annotations

import asyncio
import logging
import threading
import traceback
from typing import Callable, Optional

import flet as ft

# Compat: Flet renomeou icons/colors em versões diferentes
Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)
Colors = getattr(ft, "Colors", None) or getattr(ft, "colors", None)
_DropdownOption = getattr(ft, "dropdown", None)
_DropdownOption = getattr(_DropdownOption, "Option", None) if _DropdownOption else None
if _DropdownOption is None:
    _DropdownOption = getattr(ft, "DropdownOption", None) or (lambda *a, **k: ft.dropdown.Option(*a, **k))


from core.config import APP_NAME, VERSION, get_platform_key
from ui_flet.state import AppState
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control
from ui_flet.gta_loader import BootSplashOverlay, GtaOrbitalLoader


def _platform_label() -> str:
    k = get_platform_key()
    return {"linux_x64": "Linux x64", "windows": "Windows x64", "android_arm64": "Android ARM64"}.get(k, k)


class AliasApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.state = AppState()
        self._busy = False
        self._log_lines: list[str] = []
        self._views: dict[str, Callable[[], ft.Control]] = {}
        self._current = "project"

        self._setup_page()
        self._build_shell()
        self._bind_state()
        self.state.refresh_projects()
        self._refresh_project_dropdown()
        self._log_startup()
        self.show("project")
        self.show_boot_splash()

    # ---------------- page/setup ----------------
    def _setup_page(self):
        p = self.page
        p.title = f"{APP_NAME} V{VERSION}"
        p.theme_mode = ft.ThemeMode.DARK
        p.bgcolor = T.BG
        p.padding = 0
        p.spacing = 0
        try:
            p.window.min_width = 980
            p.window.min_height = 640
            p.window.width = 1280
            p.window.height = 800
        except Exception:
            pass
        p.fonts = {}
        p.theme = ft.Theme(
            color_scheme_seed=T.ACCENT,
            use_material3=True,
        )

    def _build_shell(self):
        # Header
        self.project_dd = ft.Dropdown(
            label="Projeto",
            width=260,
            dense=True,
            text_size=13,
            border_color=T.BORDER,
            focused_border_color=T.ACCENT,
            on_select=self._on_project_change,
        )
        self.status_text = ft.Text("Pronto.", size=12, color=T.MUTED, expand=True, no_wrap=True)
        self.progress = ft.ProgressBar(value=0, height=4, color=T.ACCENT, bgcolor=T.SURFACE_3, visible=False)
        self.busy_orbital = GtaOrbitalLoader(size=22, show_percent=False)
        self.busy_ring = ft.Container(visible=False, content=self.busy_orbital.control)
        self.env_chip = self._chip(_platform_label(), Icons.MEMORY_ROUNDED)

        header = ft.Container(
            bgcolor="#121A1E",
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            border=ft.Border.only(bottom=ft.BorderSide(1, T.BORDER)),
            content=ft.Row([
                ft.Container(
                    content=ft.Row([
                        ft.Container(
                            width=34, height=34, border_radius=10, bgcolor="#16312A",
                            alignment=ft.Alignment(0,0),
                            content=ft.Icon(Icons.AUTO_AWESOME_MOSAIC_ROUNDED, color=T.ACCENT, size=20),
                        ),
                        ft.Column([
                            ft.Row([
                                ft.Text("Alias Kitchen", size=17, weight=ft.FontWeight.W_800, color=T.TEXT),
                                ft.Container(
                                    content=ft.Text(f"V{VERSION}", size=10, color=T.ACCENT, weight=ft.FontWeight.W_700),
                                    bgcolor="#17362D",
                                    border=ft.Border.all(1, "#255244"),
                                    padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                    border_radius=20,
                                ),
                            ], spacing=8, tight=True),
                            ft.Text("ROM kitchen compacta e fluida", size=10, color=T.MUTED),
                        ], spacing=1, tight=True),
                    ], spacing=10, tight=True),
                    on_click=lambda e: self.show("about"),
                    tooltip="Sobre o Alias Kitchen",
                ),
                ft.Container(width=16),
                self.project_dd,
                ft.IconButton(icon=Icons.REFRESH_ROUNDED, icon_color=T.MUTED, tooltip="Atualizar projetos", on_click=lambda e: self._refresh_projects_ui()),
                ft.IconButton(icon=Icons.FOLDER_OPEN_ROUNDED, icon_color=T.MUTED, tooltip="Abrir pasta do projeto", on_click=lambda e: self._open_project_folder()),
                ft.Container(expand=True),
                self.busy_ring,
                self.status_text,
                self.env_chip,
            ], alignment=ft.MainAxisAlignment.START, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )

        # Nav rail
        self.nav_items: dict[str, ft.Control] = {}
        nav_defs = [
            ("project", "Projeto", Icons.FOLDER_SPECIAL_ROUNDED),
            ("workspace", "Workspace", Icons.WORKSPACES_ROUNDED),
            ("modify", "Modificar", Icons.TUNE_ROUNDED),
            ("compile", "Compilar", Icons.BUILD_CIRCLE_ROUNDED),
            ("tools", "Ferramentas", Icons.HANDYMAN_ROUNDED),
            ("settings", "Config", Icons.SETTINGS_ROUNDED),
            ("about", "Sobre", Icons.INFO_ROUNDED),
        ]
        nav_column = ft.Column(spacing=4, expand=True, scroll=ft.ScrollMode.AUTO)
        for key, label, icon in nav_defs:
            btn = self._nav_button(key, label, icon)
            self.nav_items[key] = btn
            nav_column.controls.append(btn)

        rail = ft.Container(
            width=92,
            bgcolor=T.SURFACE,
            border=ft.Border.only(right=ft.BorderSide(1, T.BORDER)),
            padding=ft.Padding.symmetric(horizontal=8, vertical=10),
            content=nav_column,
        )

        # Content + log
        self.content_host = ft.Container(expand=True, padding=18, bgcolor=T.BG, content=ft.Column([], expand=True))
        self.log_list = ft.ListView(expand=True, spacing=2, auto_scroll=True, padding=8)
        self.log_panel = ft.Container(
            height=150,
            bgcolor="#0C1113",
            border=ft.Border.only(top=ft.BorderSide(1, T.BORDER)),
            content=ft.Column([
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                    content=ft.Row([
                        ft.Icon(Icons.TERMINAL_ROUNDED, size=14, color=T.MUTED),
                        ft.Text("Log", size=12, color=T.MUTED, weight=ft.FontWeight.W_600),
                        ft.Container(expand=True),
                        ft.Text("Maintainer: SaneHyuke", size=10, color=T.MUTED),
                        ft.TextButton("Limpar", on_click=lambda e: self._clear_log(), style=ft.ButtonStyle(color=T.MUTED)),
                    ], spacing=6),
                ),
                ft.Container(expand=True, content=self.log_list),
            ], spacing=0, expand=True),
        )

        center = ft.Column([
            self.progress,
            self.content_host,
            self.log_panel,
        ], spacing=0, expand=True)

        body = ft.Row([rail, center], spacing=0, expand=True)
        self.bg_loader_orbital = GtaOrbitalLoader(size=42, show_percent=False)
        self.bg_loader_title = ft.Text("Processando...", size=12, weight=ft.FontWeight.W_600, color=T.TEXT, no_wrap=True)
        self.bg_loader_sub = ft.Text("Processando em segundo plano", size=11, color=T.ACCENT, font_family="monospace")
        self.bg_loader_hud = ft.Container(
            right=18,
            bottom=168,
            visible=False,
            bgcolor=T.SURFACE,
            border=ft.Border.all(1, T.BORDER),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            shadow=ft.BoxShadow(blur_radius=18, color="#00000055", offset=ft.Offset(0, 6)),
            content=ft.Row([
                self.bg_loader_orbital.control,
                ft.Column([self.bg_loader_title, self.bg_loader_sub], spacing=2, tight=True),
            ], spacing=12, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )
        self.boot_splash = BootSplashOverlay(self.page, VERSION)
        main_shell = ft.Column([header, body], spacing=0, expand=True)
        self.page.add(ft.Stack([main_shell, self.bg_loader_hud, self.boot_splash.root], expand=True))

    def _chip(self, text: str, icon: str) -> ft.Control:
        return ft.Container(
            bgcolor=T.SURFACE_2,
            border=ft.Border.all(1, T.BORDER),
            border_radius=20,
            padding=ft.Padding.symmetric(horizontal=10, vertical=5),
            content=ft.Row([ft.Icon(icon, size=13, color=T.ACCENT), ft.Text(text, size=11, color=T.MUTED)], spacing=6, tight=True),
        )

    def _nav_button(self, key: str, label: str, icon: str) -> ft.Control:
        selected = key == self._current
        return ft.Container(
            data=key,
            border_radius=12,
            bgcolor="#1A2B2A" if selected else "transparent",
            border=ft.Border.all(1, "#2A4A43" if selected else "transparent"),
            padding=ft.Padding.symmetric(horizontal=6, vertical=10),
            ink=True,
            on_click=lambda e, k=key: self.show(k),
            content=ft.Column([
                ft.Icon(icon, size=20, color=T.ACCENT if selected else T.MUTED),
                ft.Text(label, size=10, color=T.ACCENT if selected else T.MUTED, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.W_700 if selected else ft.FontWeight.W_400),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, tight=True),
        )

    def _refresh_nav(self):
        for key, btn in self.nav_items.items():
            selected = key == self._current
            btn.bgcolor = "#1A2B2A" if selected else "transparent"
            btn.border = ft.Border.all(1, "#2A4A43" if selected else "transparent")
            col = btn.content
            col.controls[0].color = T.ACCENT if selected else T.MUTED
            col.controls[1].color = T.ACCENT if selected else T.MUTED
            col.controls[1].weight = ft.FontWeight.W_700 if selected else ft.FontWeight.W_400

    # ---------------- state binding ----------------
    def _bind_state(self):
        self.state.bind(
            on_log=self._on_log,
            on_status=self._on_status,
            on_progress=self._on_progress,
            on_projects=self._refresh_project_dropdown,
            on_toast=self.toast,
        )

    def _on_log(self, line: str):
        def apply():
            self._log_lines.append(line)
            # mantém compacto
            if len(self._log_lines) > 1500:
                self._log_lines = self._log_lines[-1000:]
                self.log_list.controls.clear()
                for l in self._log_lines:
                    self.log_list.controls.append(self._log_text(l))
            else:
                self.log_list.controls.append(self._log_text(line))
            try:
                self.page.update()
            except Exception:
                pass
        self._dispatch(apply)

    def _log_text(self, line: str) -> ft.Control:
        color = T.MUTED
        low = line.lower()
        if "erro" in low or "error" in low or "fail" in low:
            color = T.DANGER
        elif "[ok]" in low or "conclu" in low or "success" in low:
            color = T.SUCCESS
        elif "aviso" in low or "warn" in low:
            color = T.WARN
        return ft.Text(line, size=11, color=color, font_family="monospace", selectable=True)

    def _on_status(self, msg: str):
        def apply():
            self.status_text.value = msg
            try:
                self.page.update()
            except Exception:
                pass
        self._dispatch(apply)

    def _on_progress(self, value: float):
        def apply():
            self.progress.value = value
            self.progress.visible = 0 < value < 1
            try:
                self.page.update()
            except Exception:
                pass
        self._dispatch(apply)

    def _safe_call(self, fn: Callable):
        try:
            fn()
        except Exception:
            pass

    def _dispatch(self, fn: Callable):
        # Despacha atualização de UI de forma segura (Flet 1.x: run_task agenda no loop da página)
        async def _wrap():
            fn()
        try:
            run_task = getattr(self.page, "run_task", None)
            if callable(run_task):
                run_task(_wrap)
                return
        except Exception:
            pass
        # Fallback: loop do asyncio
        loop = getattr(self.page, "loop", None) or getattr(self.page, "_loop", None)
        if loop is not None:
            try:
                if loop.is_running():
                    loop.call_soon_threadsafe(self._safe_call, fn)
                    return
            except Exception:
                pass
        self._safe_call(fn)

    # ---------------- helpers ----------------
    def toast(self, message: str, error: bool = False):
        def apply():
            sb = ft.SnackBar(
                content=ft.Text(str(message), color=T.TEXT),
                bgcolor="#3A1E1E" if error else T.SURFACE_2,
            )
            try:
                self.page.overlay.append(sb)
                sb.open = True
                self.page.update()
            except Exception:
                try:
                    self.page.open(sb)
                except Exception:
                    pass
        self._dispatch(apply)

    def confirm(self, title: str, message: str, on_yes: Callable):
        def close_no(e):
            dlg.open = False
            self.page.update()
        def close_yes(e):
            dlg.open = False
            self.page.update()
            on_yes()
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(title),
            content=ft.Text(message),
            actions=[
                ft.TextButton("Cancelar", on_click=close_no),
                ft.FilledButton("Confirmar", on_click=close_yes),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        try:
            self.page.overlay.append(dlg)
            dlg.open = True
            self.page.update()
        except Exception:
            try:
                self.page.open(dlg)
            except Exception:
                pass

    def show_boot_splash(self):
        self.boot_splash.start()

    def set_busy(self, busy: bool, message: Optional[str] = None):
        self._busy = busy
        self.busy_ring.visible = busy
        self.bg_loader_hud.visible = busy
        self.progress.visible = busy
        if busy:
            self.progress.value = None  # indeterminate
            self.bg_loader_title.value = (message or "Processando...").rstrip(".")
            self.busy_orbital.start(self.page)
            self.bg_loader_orbital.start(self.page)
        else:
            self.progress.value = 0
            self.busy_orbital.stop()
            self.bg_loader_orbital.stop()
        if message:
            self.status_text.value = message
        self.page.update()

    def run_bg(self, name: str, fn: Callable, on_done: Optional[Callable] = None, on_error: Optional[Callable[[str], None]] = None):
        """Run blocking work in a background thread. Never freezes UI."""
        def worker():
            self._dispatch(lambda: self.set_busy(True, f"{name}..."))
            try:
                result = fn()
                def ok():
                    self.set_busy(False, f"{name}: concluído.")
                    if on_done:
                        on_done(result)
                    else:
                        self.page.update()
                self._dispatch(ok)
            except Exception as e:
                err = f"{e}"
                self.state.log(f"[ERRO] {name}: {err}", logging.ERROR)
                # Erros esperados (arquivo/ferramenta ausente, entrada inválida)
                # não precisam de traceback; inesperados mantêm o detalhe.
                if not isinstance(e, (OSError, ValueError, RuntimeError)):
                    self.state.log(traceback.format_exc(limit=3), logging.ERROR)
                def bad():
                    self.set_busy(False, f"{name}: erro.")
                    if on_error:
                        on_error(err)
                    else:
                        self.toast(f"{name}: {err}", error=True)
                self._dispatch(bad)
        threading.Thread(target=worker, daemon=True, name=f"alias-{name}").start()

    # ---------------- projects ----------------
    def _refresh_project_dropdown(self):
        def apply():
            names = [p.name for p in self.state.projects]
            self.project_dd.options = [_DropdownOption(n) for n in names]
            cur = self.state.current_project.name if self.state.current_project else (names[0] if names else None)
            self.project_dd.value = cur
            try:
                self.page.update()
            except Exception:
                pass
        self._dispatch(apply)

    def _refresh_projects_ui(self):
        self.state.refresh_projects()
        self._refresh_project_dropdown()
        self.toast("Projetos atualizados.")

    def _open_project_folder(self):
        p = self.state.current_project
        if not p:
            self.toast("Nenhum projeto selecionado.", error=True)
            return
        path = str(p.dir)
        try:
            import os, subprocess
            if os.name == "nt":
                os.startfile(path)  # type: ignore
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            self.toast(f"Não foi possível abrir a pasta: {e}", error=True)

    def _on_project_change(self, e):
        name = self.project_dd.value
        if name:
            self.state.load_project(name)
            self.toast(f"Projeto ativo: {name}")
            # refresh current view so it sees project
            self.show(self._current)

    # ---------------- navigation ----------------
    def register_views(self, views: dict[str, Callable[[], ft.Control]]):
        self._views = views

    def show(self, key: str):
        self._current = key
        self._refresh_nav()
        builder = self._views.get(key)
        if builder is None:
            self.content_host.content = ft.Text(f"View '{key}' não encontrada.", color=T.DANGER)
        else:
            try:
                self.content_host.content = builder()
            except Exception as e:
                self.content_host.content = ft.Container(
                    padding=20,
                    content=ft.Column([
                        ft.Text("Erro ao abrir a página", color=T.DANGER, size=16, weight=ft.FontWeight.BOLD),
                        ft.Text(str(e), color=T.MUTED),
                    ])
                )
        self.page.update()

    # ---------------- log ----------------
    def _clear_log(self):
        self._log_lines.clear()
        self.log_list.controls.clear()
        self.page.update()

    def _log_startup(self):
        self.state.log(f"{APP_NAME} V{VERSION} iniciado")
        self.state.log(f"Plataforma: {_platform_label()}")
        self.state.log(f"Projetos encontrados: {len(self.state.projects)}")
        try:
            ok, total = self.state.binary_counts()
            self.state.log(f"Binários disponíveis: {ok}/{total}")
        except Exception:
            pass
        if self.state.current_project:
            self.state.log(f"Projeto ativo: {self.state.current_project.name}")
