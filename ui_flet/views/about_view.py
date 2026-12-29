from __future__ import annotations

import flet as ft
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control
from core.config import APP_NAME

Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)


def build(app) -> ft.Control:
    version = "V26.1"

    badge = ft.Container(
        bgcolor="#1A2E28",
        border=ft.Border.all(1, "#2F6A56"),
        border_radius=30,
        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        content=ft.Row([
            ft.Icon(Icons.VERIFIED_ROUNDED, color=T.ACCENT, size=18),
            ft.Text(version, size=18, weight=ft.FontWeight.W_800, color=T.ACCENT),
        ], spacing=8, tight=True),
    )

    hero = ft.Container(
        bgcolor=T.SURFACE,
        border=ft.Border.all(1, T.BORDER),
        border_radius=16,
        padding=24,
        content=ft.Column([
            ft.Row([
                ft.Container(
                    width=64, height=64, border_radius=18, bgcolor="#16302A",
                    alignment=ft.Alignment(0, 0),
                    content=ft.Icon(Icons.AUTO_AWESOME_MOSAIC_ROUNDED, color=T.ACCENT, size=34),
                ),
                ft.Column([
                    ft.Text(APP_NAME, size=30, weight=ft.FontWeight.W_800, color=T.TEXT),
                    ft.Text("ROM Kitchen compacta, bonita e fluida.", size=13, color=T.MUTED),
                ], spacing=4, expand=True),
                ft.FilledTonalButton(
                    "Ver tela de carregamento",
                    icon=Icons.REFRESH_ROUNDED,
                    on_click=lambda e: app.show_boot_splash(),
                ),
                badge,
            ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Divider(color=T.BORDER),
            ft.Text(
                "O Alias Kitchen reúne as funções essenciais do Maluma Kitchen em uma interface "
                "mais compacta, moderna e responsiva. As operações pesadas rodam em segundo plano "
                "para manter a interface sem travamentos.",
                size=13, color=T.TEXT,
            ),
        ], spacing=14),
    )

    def info_card(title, icon, items):
        return ft.Container(
            bgcolor=T.SURFACE, border=ft.Border.all(1, T.BORDER), border_radius=T.RADIUS, padding=16,
            content=ft.Column([
                ft.Row([ft.Icon(icon, size=18, color=T.ACCENT), ft.Text(title, size=14, weight=ft.FontWeight.W_700)], spacing=8),
                *[ft.Row([
                    ft.Text(k, size=12, color=T.MUTED, width=140),
                    ft.Text(v, size=12, color=T.TEXT, selectable=True, expand=True),
                ], spacing=8) for k, v in items]
            ], spacing=8),
        )

    features = [
        "Projetos (criar, limpar, importar, extrair ROM)",
        "Workspace (partições, super.img, explorador)",
        "Modificar (debloat, CSC, build.prop, patcher APK/JAR)",
        "Compilar (ZIP/TAR/imagem, boot, AVB)",
        "Ferramentas (device tree, scripts, plugins)",
        "Configurações (binários, idioma, ambiente)",
    ]

    features_card = ft.Container(
        bgcolor=T.SURFACE, border=ft.Border.all(1, T.BORDER), border_radius=T.RADIUS, padding=16,
        content=ft.Column([
            ft.Row([ft.Icon(Icons.STAR_ROUNDED, size=18, color=T.ACCENT), ft.Text("Funções", size=14, weight=ft.FontWeight.W_700)], spacing=8),
            *[ft.Row([ft.Icon(Icons.CHECK_ROUNDED, size=14, color=T.SUCCESS), ft.Text(f, size=12, color=T.TEXT)], spacing=8) for f in features],
        ], spacing=8),
    )

    version_card = info_card("Versão", Icons.INFO_ROUNDED, [
        ("Produto", APP_NAME),
        ("Versão", version),
        ("Canal", "Alias"),
        ("Interface", "Flet (desktop)"),
        ("Motor", "Core compatível com Maluma Kitchen"),
    ])

    credits_card = info_card("Créditos", Icons.FAVORITE_ROUNDED, [
        ("Base", "Maluma Kitchen (funções/core)"),
        ("Alias Kitchen", "Interface compacta e responsiva"),
        ("Maintainer", "SaneHyuke"),
        ("Licença", "GPL-3.0 (herdada do core/base)"),
    ])

    footer = ft.Container(
        padding=ft.Padding.only(top=8, bottom=4),
        content=ft.Row([
            ft.Text("Maintainer:", size=12, color=T.MUTED),
            ft.Text("SaneHyuke", size=12, color=T.ACCENT, weight=ft.FontWeight.W_700),
        ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
    )

    return ft.Column([
        ft.Text("Sobre", size=22, weight=ft.FontWeight.W_800, color=T.TEXT),
        ft.Text("Informações da versão e do projeto.", size=12, color=T.MUTED),
        hero,
        ft.ResponsiveRow([
            ft.Container(version_card, col={"md": 6, "xs": 12}),
            ft.Container(credits_card, col={"md": 6, "xs": 12}),
        ], spacing=12, run_spacing=12),
        features_card,
        footer,
    ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
