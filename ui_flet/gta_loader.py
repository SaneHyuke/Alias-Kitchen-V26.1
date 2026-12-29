"""Carregamento orbital estilo GTA 6 para a interface Flet do Alias Kitchen."""
from __future__ import annotations

import asyncio
import math
from typing import Callable, Optional

import flet as ft

from ui_flet import theme as T

Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)


class GtaOrbitalLoader:
    """Anel duplo com esfera luminosa orbitando ("bolinha girando")."""

    def __init__(self, size: int = 84, show_percent: bool = False):
        self.size = size
        self.show_percent = show_percent
        self._running = False
        self._angle = 0.0
        self._page: Optional[ft.Page] = None

        dot_size = max(5, round(size * 0.12))
        ring_stroke = 2.0 if size <= 28 else 3.5

        self.percent_text = ft.Text(
            "0%",
            size=max(10, round(size * 0.16)),
            weight=ft.FontWeight.W_700,
            color=T.TEXT,
            font_family="monospace",
            visible=show_percent,
        )

        # Esfera luminosa posicionada no topo da órbita giratória
        self._dot = ft.Container(
            width=dot_size,
            height=dot_size,
            border_radius=dot_size,
            bgcolor=T.TEXT,
            shadow=ft.BoxShadow(blur_radius=10, spread_radius=1, color=T.ACCENT),
        )

        self.orbit_layer = ft.Container(
            width=size,
            height=size,
            alignment=ft.Alignment(0, -1),
            padding=ft.Padding.only(top=max(0, round(ring_stroke / 2) - 1)),
            rotate=ft.Rotate(angle=0.0, alignment=ft.Alignment(0, 0)),
            content=self._dot,
        )

        inner_size = max(12, round(size * 0.68))
        layers: list[ft.Control] = [
            ft.Container(
                width=size,
                height=size,
                border_radius=size,
                border=ft.Border.all(ring_stroke, "#1E2C32"),
            ),
            ft.ProgressRing(
                width=size,
                height=size,
                stroke_width=ring_stroke,
                color=T.ACCENT,
            ),
        ]

        if size >= 36:
            layers.append(
                ft.Container(
                    width=size,
                    height=size,
                    alignment=ft.Alignment(0, 0),
                    content=ft.ProgressRing(
                        width=inner_size,
                        height=inner_size,
                        stroke_width=max(2.0, ring_stroke - 1.0),
                        color=T.ACCENT_2,
                    ),
                )
            )

        layers.append(self.orbit_layer)
        if show_percent:
            layers.append(
                ft.Container(
                    width=size,
                    height=size,
                    alignment=ft.Alignment(0, 0),
                    content=self.percent_text,
                )
            )

        self.control = ft.Stack(layers, width=size, height=size)

    def set_progress(self, value: float) -> None:
        pct = max(0, min(100, round(value * 100)))
        self.percent_text.value = f"{pct}%"

    def start(self, page: ft.Page) -> None:
        self._page = page
        if self._running:
            return
        self._running = True

        async def _spin():
            while self._running:
                self._angle = (self._angle + 0.24) % (2 * math.pi)
                self.orbit_layer.rotate = ft.Rotate(
                    angle=self._angle,
                    alignment=ft.Alignment(0, 0),
                )
                try:
                    self.orbit_layer.update()
                except Exception:
                    break
                await asyncio.sleep(0.033)

        try:
            run_task = getattr(page, "run_task", None)
            if callable(run_task):
                run_task(_spin)
        except Exception:
            self._running = False

    def stop(self) -> None:
        self._running = False


class BootSplashOverlay:
    """Tela de carregamento inicial estilo GTA 6 para o Alias Kitchen."""

    def __init__(self, page: ft.Page, version: str, on_finish: Optional[Callable[[], None]] = None):
        self.page = page
        self.on_finish = on_finish
        self._active = False
        self._seq_id = 0

        self.main_loader = GtaOrbitalLoader(size=92, show_percent=True)
        self.corner_loader = GtaOrbitalLoader(size=22, show_percent=False)

        self.stage_text = ft.Text(
            "Inicializando motor core...",
            size=13,
            color=T.MUTED,
        )
        self.corner_text = ft.Text(
            "Carregando sessão · 15%",
            size=12,
            color=T.ACCENT_2,
            font_family="monospace",
        )
        self.progress_bar = ft.ProgressBar(
            value=0.15,
            width=300,
            height=4,
            color=T.ACCENT,
            bgcolor=T.SURFACE_2,
        )

        brand_icon = ft.Container(
            width=38,
            height=38,
            border_radius=10,
            bgcolor="#16312A",
            border=ft.Border.all(1, "#2F6A56"),
            alignment=ft.Alignment(0, 0),
            content=ft.Icon(Icons.AUTO_AWESOME_MOSAIC_ROUNDED, color=T.ACCENT, size=22),
        )

        top_bar = ft.Row(
            [
                ft.Row(
                    [
                        brand_icon,
                        ft.Column(
                            [
                                ft.Text("Alias Kitchen", size=17, weight=ft.FontWeight.W_800, color=T.TEXT),
                                ft.Text(f"V{version} · Interface Flet", size=11, color=T.MUTED),
                            ],
                            spacing=1,
                            tight=True,
                        ),
                    ],
                    spacing=10,
                    tight=True,
                ),
                ft.OutlinedButton(
                    "Pular carregamento",
                    on_click=lambda e: self.hide(),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        center_block = ft.Column(
            [
                self.main_loader.control,
                ft.Text(
                    "Preparando cozinha de ROMs",
                    size=24,
                    weight=ft.FontWeight.W_800,
                    color=T.TEXT,
                    text_align=ft.TextAlign.CENTER,
                ),
                self.stage_text,
                self.progress_bar,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=14,
            tight=True,
        )

        bottom_bar = ft.Container(
            border=ft.Border.only(top=ft.BorderSide(1, T.SURFACE_2)),
            padding=ft.Padding.only(top=12),
            content=ft.Row(
                [
                    ft.Text("Maintainer: SaneHyuke · Base Maluma Kitchen", size=12, color=T.MUTED),
                    ft.Row(
                        [self.corner_loader.control, self.corner_text],
                        spacing=8,
                        tight=True,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        self.root = ft.Container(
            expand=True,
            bgcolor=T.BG,
            padding=32,
            visible=False,
            content=ft.Column(
                [
                    top_bar,
                    ft.Container(expand=True, alignment=ft.Alignment(0, 0), content=center_block),
                    bottom_bar,
                ],
                expand=True,
            ),
        )

    def start(self) -> None:
        self._seq_id += 1
        seq = self._seq_id
        self._active = True
        self.root.visible = True
        self._set_stage(0.15, "Inicializando motor core...")
        self.main_loader.start(self.page)
        self.corner_loader.start(self.page)
        try:
            self.page.update()
        except Exception:
            pass

        async def _sequence():
            stages = [
                (0.55, 0.48, "Verificando binários SHA-256 (binaries/manifest.json)..."),
                (0.60, 0.82, "Carregando projetos do workspace..."),
                (0.50, 1.00, "Interface Flet pronta."),
                (0.40, None, ""),
            ]
            for delay, prog, label in stages:
                await asyncio.sleep(delay)
                if not self._active or self._seq_id != seq:
                    return
                if prog is None:
                    self.hide()
                    return
                self._set_stage(prog, label)
                try:
                    self.page.update()
                except Exception:
                    pass

        try:
            run_task = getattr(self.page, "run_task", None)
            if callable(run_task):
                run_task(_sequence)
        except Exception:
            self.hide()

    def _set_stage(self, value: float, label: str) -> None:
        pct = max(0, min(100, round(value * 100)))
        self.progress_bar.value = value
        self.stage_text.value = label
        self.main_loader.set_progress(value)
        self.corner_text.value = f"Carregando sessão · {pct}%"

    def hide(self) -> None:
        self._active = False
        self.main_loader.stop()
        self.corner_loader.stop()
        self.root.visible = False
        try:
            self.page.update()
        except Exception:
            pass
        if self.on_finish:
            try:
                self.on_finish()
            except Exception:
                pass
