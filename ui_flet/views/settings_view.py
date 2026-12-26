from __future__ import annotations

import sys
from pathlib import Path
import flet as ft
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control
from core.config import APP_NAME, DATA_DIR, ROOT_DIR, BINARIES_DIR, get_platform_key

Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)



def _card(title, icon, content):
    return ft.Container(
        bgcolor=T.SURFACE,
        border=ft.Border.all(1, T.BORDER),
        border_radius=T.RADIUS,
        padding=16,
        shadow=ft.BoxShadow(blur_radius=18, color="#00000030", offset=ft.Offset(0, 6)),
        content=ft.Column([
            ft.Row([ft.Icon(icon, size=18, color=T.ACCENT), ft.Text(title, size=14, weight=ft.FontWeight.W_700, color=T.TEXT)], spacing=8),
            content
        ], spacing=8, tight=True)
    )


def build(app) -> ft.Control:
    s = app.state

    # -------- Binaries --------
    binaries_col = ft.Column([], spacing=4)
    bin_summary = ft.Text("Clique em verificar para listar os binários.", size=12, color=T.MUTED)

    def check_binaries(_=None):
        def work():
            statuses = s.binaries.status_all()
            return statuses
        def done(statuses):
            binaries_col.controls.clear()
            ok = 0
            for st in statuses:
                exists = bool(getattr(st, "exists", False))
                name = getattr(st, "name", str(st))
                path = getattr(st, "path", "")
                if exists: ok += 1
                binaries_col.controls.append(ft.Row([
                    ft.Icon(Icons.CHECK_CIRCLE_ROUNDED if exists else Icons.CANCEL_ROUNDED, size=14, color=T.SUCCESS if exists else T.DANGER),
                    ft.Text(str(name), size=12, width=180),
                    ft.Text(str(path), size=11, color=T.MUTED, expand=True, selectable=True),
                ], spacing=8))
            bin_summary.value = f"{ok}/{len(statuses)} binário(s) disponíveis."
            app.page.update()
        app.run_bg("Verificar binários", work, on_done=done)

    tool_dd = ft.Dropdown(label="Ferramenta para baixar", dense=True, expand=True, options=[], border_color=T.BORDER)
    download_msg = ft.Text("", size=12, color=T.MUTED)

    def load_downloadable(_=None):
        try:
            specs = s.binaries.manifest_specs()
            names = sorted(specs.keys())
            tool_dd.options = [dropdown_option(n) for n in names]
            if names and not tool_dd.value:
                tool_dd.value = names[0]
            download_msg.value = f"{len(names)} ferramenta(s) no manifesto."
            app.page.update()
        except Exception as e:
            download_msg.value = f"Manifesto indisponível: {e}"
            app.page.update()

    def download_tool(_):
        name = tool_dd.value
        if not name:
            app.toast("Selecione uma ferramenta.", error=True); return
        def work():
            specs = s.binaries.manifest_specs()
            spec = specs.get(name)
            if not spec:
                raise RuntimeError(f"Spec não encontrada para {name}")
            return s.binaries.download_tool(name, spec)
        def done(path):
            download_msg.value = f"Baixado: {path}"
            app.toast(f"Ferramenta baixada: {name}")
            check_binaries()
        app.run_bg(f"Baixar {name}", work, on_done=done)

    def download_all_modules(_):
        def work():
            return s.binaries.install_from_manifest(s.binaries.manifest_path())
        def done(paths):
            download_msg.value = f"Download concluído: {len(paths)} item(ns) instalado(s)."
            app.toast("Todos os módulos foram baixados.")
            check_binaries()
        def failed(err):
            download_msg.value = f"Falha no download: {err}"
            app.page.update()
        app.run_bg("Baixar todos os módulos", work, on_done=done, on_error=failed)

    binaries_card = _card("Binários", Icons.BUILD_CIRCLE_ROUNDED, ft.Column([
        ft.Row([ft.FilledTonalButton("Verificar binários", icon=Icons.REFRESH_ROUNDED, on_click=check_binaries)], spacing=8, wrap=True),
        ft.Row([tool_dd, ft.OutlinedButton("Baixar", icon=Icons.DOWNLOAD_ROUNDED, on_click=download_tool)], spacing=8),
        ft.Row([ft.FilledButton("Baixar todos os módulos", icon=Icons.DOWNLOAD_ROUNDED, expand=True, on_click=download_all_modules)], spacing=8),
        ft.Text("O download usa o manifesto em binaries/manifest.json (mesmo esquema do Maluma/Workflows).", size=11, color=T.MUTED),
        download_msg,
        bin_summary,
        ft.Container(content=binaries_col, padding=ft.Padding.only(top=4)),
    ], spacing=8))

    try:
        load_downloadable()
    except Exception:
        pass

    # -------- Environment --------
    try:
        storage = s.storage_note()
    except Exception:
        storage = ""
    env_rows = [
        ("App", f"{APP_NAME} V26.1"),
        ("Plataforma", get_platform_key()),
        ("Python", sys.version.split()[0]),
        ("ROOT", str(ROOT_DIR)),
        ("DATA", str(DATA_DIR)),
        ("Binários", str(BINARIES_DIR)),
        ("Armazenamento", str(storage)),
    ]
    env_card = _card("Ambiente", Icons.INFO_OUTLINE_ROUNDED, ft.Column([
        ft.Row([ft.Text(k, size=12, color=T.MUTED, width=110), ft.Text(v, size=12, color=T.TEXT, selectable=True, expand=True)], spacing=8)
        for k, v in env_rows
    ], spacing=6))

    # -------- Locale --------
    locale_dd = ft.Dropdown(
        label="Idioma",
        width=220,
        dense=True,
        value=s.i18n.locale,
        options=[dropdown_option("pt_BR"), dropdown_option("en_US"), dropdown_option("es_ES")],
    )
    locale_msg = ft.Text("", size=12, color=T.MUTED)

    def apply_locale(_):
        loc = locale_dd.value or "pt_BR"
        s.set_locale(loc)
        locale_msg.value = f"Idioma definido: {loc} (algumas telas podem atualizar ao navegar)."
        app.toast(f"Idioma: {loc}")
        app.page.update()

    locale_card = _card("Idioma", Icons.LANGUAGE_ROUNDED, ft.Column([
        ft.Row([locale_dd, ft.FilledTonalButton("Aplicar", on_click=apply_locale)], spacing=8),
        locale_msg,
    ], spacing=8))

    # -------- Appearance note --------
    appearance_card = _card("Aparência", Icons.PALETTE_ROUNDED, ft.Column([
        ft.Text("Alias Kitchen usa um tema escuro compacto com destaque menta, pensado para fluidez.", size=12, color=T.MUTED),
        ft.Text("Dica: use a janela em tamanho confortável — o layout é responsivo e compacto.", size=12, color=T.MUTED),
    ], spacing=4))

    return ft.Column([
        ft.Text("Configurações", size=22, weight=ft.FontWeight.W_800, color=T.TEXT),
        ft.Text("Ambiente, binários e preferências.", size=12, color=T.MUTED),
        ft.ResponsiveRow([
            ft.Container(env_card, col={"md": 6, "xs": 12}),
            ft.Container(locale_card, col={"md": 6, "xs": 12}),
        ], spacing=12, run_spacing=12),
        appearance_card,
        binaries_card,
    ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
