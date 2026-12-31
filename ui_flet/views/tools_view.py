from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
import flet as ft
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control
from core.config import ROOT_DIR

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
    p = s.current_project
    proj = Path(p.dir) if p else None

    # ---------- Apktool ----------
    from core.apktool import APKTOOL_VERSION, install_apktool, run_apktool

    apk_source = ft.TextField(label="APK ou pasta decodificada", dense=True, border_color=T.BORDER)
    apk_output = ft.TextField(label="Novo caminho de saída", dense=True, border_color=T.BORDER)
    apk_status = ft.Text("Incluído o JAR 3.1.0. Um JAR local 3.1.2 pode ser instalado pelo seletor.", size=12, color=T.MUTED, selectable=True)

    async def import_apktool(_):
        picker = ft.FilePicker()
        app.page.services.append(picker)
        app.page.update()
        try:
            files = await picker.pick_files(allow_multiple=False, allowed_extensions=["jar"],
                                            dialog_title=f"Selecionar Apktool {APKTOOL_VERSION}")
            if not files or not files[0].path:
                return
            source = files[0].path
            def done(path):
                apk_status.value = f"Apktool instalado em {path}"
                app.toast("Apktool instalado.")
                app.page.update()
            app.run_bg("Instalar Apktool", lambda: install_apktool(source, s.binaries), on_done=done)
        except Exception as exc:
            app.toast(f"Erro ao selecionar JAR: {exc}", error=True)
        finally:
            if picker in app.page.services:
                app.page.services.remove(picker)
                app.page.update()

    def apk_operation(operation):
        def run(_):
            source = (apk_source.value or "").strip()
            output = (apk_output.value or "").strip()
            if not source or not output:
                app.toast("Informe a origem e a saída.", error=True)
                return
            def done(result):
                apk_status.value = result
                app.toast("Operação Apktool concluída.")
                app.page.update()
            def failed(error):
                apk_status.value = str(error)
                app.page.update()
            app.run_bg("Apktool", lambda: run_apktool(operation, source, output, s.binaries),
                       on_done=done, on_error=failed)
        return run

    apktool_card = _card("Apktool", Icons.CODE_ROUNDED, ft.Column([
        ft.OutlinedButton("Instalar JAR local", icon=Icons.FOLDER_OPEN_ROUNDED, on_click=import_apktool),
        ft.Text("Requer Java no PATH. Selecione um JAR de origem confiável.", size=11, color=T.MUTED),
        apk_source, apk_output,
        ft.Row([
            ft.FilledTonalButton("Decodificar APK", on_click=apk_operation("decode")),
            ft.OutlinedButton("Compilar APK", on_click=apk_operation("build")),
        ], spacing=8, wrap=True),
        apk_status,
    ], spacing=8))

    # ---------- Device Tree ----------
    dt_dump = ft.TextField(label="Pasta do dump/ROM extraída", dense=True, expand=True,
                           value=str(proj / "workspace") if proj else "", border_color=T.BORDER)
    dt_out = ft.TextField(label="Pasta de saída", dense=True, expand=True,
                          value=str(proj / "output" / "device_tree") if proj else "", border_color=T.BORDER)
    dt_codename = ft.TextField(label="Codename (opcional)", dense=True, width=200, border_color=T.BORDER)
    dt_status = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def gen_aosp(_):
        dump=(dt_dump.value or "").strip(); out=(dt_out.value or "").strip()
        if not dump or not out:
            app.toast("Informe dump e saída.", error=True); return
        def work():
            from core import device_tree as dt
            return dt.generate_device_tree(dump, out, codename=(dt_codename.value or "").strip() or None,
                                           log_cb=lambda m: s.log(m))
        def done(r):
            dt_status.value = f"Device tree gerada: {r}"
            app.toast("Device tree AOSP gerada.")
            app.page.update()
        app.run_bg("Gerar device tree", work, on_done=done)

    def gen_twrp(_):
        dump=(dt_dump.value or "").strip(); out=(dt_out.value or "").strip()
        if not dump or not out:
            app.toast("Informe dump e saída.", error=True); return
        def work():
            from core import device_tree as dt
            return dt.generate_twrp_device_tree(dump, out, codename=(dt_codename.value or "").strip() or None,
                                                log_cb=lambda m: s.log(m))
        def done(r):
            dt_status.value = f"TWRP device tree gerada: {r}"
            app.toast("TWRP device tree gerada.")
            app.page.update()
        app.run_bg("Gerar TWRP dt", work, on_done=done)

    def extract_blobs(_):
        dump=(dt_dump.value or "").strip(); out=(dt_out.value or "").strip()
        if not dump or not out:
            app.toast("Informe dump e saída.", error=True); return
        def work():
            from core import device_tree as dt
            return dt.extract_vendor_blobs(dump, out, log_cb=lambda m: s.log(m))
        def done(r):
            dt_status.value = f"Blobs extraídos: {r}"
            app.toast("Vendor blobs extraídos.")
            app.page.update()
        app.run_bg("Extrair blobs", work, on_done=done)

    dt_card = _card("Device Tree", Icons.ACCOUNT_TREE_ROUNDED, ft.Column([
        dt_dump, dt_out, dt_codename,
        ft.Row([
            ft.FilledTonalButton("Gerar AOSP DT", icon=Icons.AUTO_AWESOME_ROUNDED, on_click=gen_aosp),
            ft.OutlinedButton("Gerar TWRP DT", on_click=gen_twrp),
            ft.OutlinedButton("Extrair vendor blobs", on_click=extract_blobs),
        ], spacing=8, wrap=True),
        ft.Text("Dica: use o dump extraído no workspace. Operações podem demorar (rodam em background).", size=11, color=T.MUTED),
        dt_status,
    ], spacing=8))

    # ---------- Scripts ----------
    scripts_list = ft.Column([], spacing=4)
    script_out = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def load_scripts(_=None):
        scripts_list.controls.clear()
        scripts_dir = ROOT_DIR / "scripts"
        items = []
        if scripts_dir.exists():
            items = sorted([x for x in scripts_dir.iterdir() if x.is_file() and x.suffix in (".sh", ".py")])
        if not items:
            scripts_list.controls.append(ft.Text("Nenhum script encontrado em scripts/.", color=T.MUTED, size=12))
        for sc in items:
            def make_run(path=sc):
                def _run(e):
                    def work():
                        if path.suffix == ".py":
                            cmd = [sys.executable, str(path)]
                        else:
                            cmd = ["bash", str(path)]
                        proc = subprocess.run(cmd, cwd=str(ROOT_DIR), capture_output=True, text=True)
                        return (proc.returncode, (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else ""))
                    def done(res):
                        code, out = res
                        script_out.value = f"[exit {code}] {path.name}\n{out[-4000:]}"
                        app.toast(f"Script finalizado ({code}).")
                        app.page.update()
                    app.run_bg(f"Script {path.name}", work, on_done=done)
                return _run
            scripts_list.controls.append(ft.Row([
                ft.Icon(Icons.TERMINAL_ROUNDED, size=16, color=T.MUTED),
                ft.Text(sc.name, size=12, expand=True),
                ft.TextButton("Executar", on_click=make_run()),
            ], spacing=6))
        app.page.update()

    scripts_card = _card("Scripts", Icons.CODE_ROUNDED, ft.Column([
        ft.Row([ft.OutlinedButton("Atualizar", icon=Icons.REFRESH_ROUNDED, on_click=load_scripts)], spacing=8),
        ft.Container(content=scripts_list, border=ft.Border.all(1, T.BORDER), border_radius=8, padding=8, bgcolor="#11181B"),
        script_out,
    ], spacing=8))
    try:
        load_scripts()
    except Exception:
        pass

    # ---------- Plugins ----------
    plugins_list = ft.Column([], spacing=4)

    def load_plugins(_=None):
        plugins_list.controls.clear()
        try:
            metas = s.plugin_metas()
        except Exception as e:
            plugins_list.controls.append(ft.Text(f"Erro: {e}", color=T.DANGER, size=12))
            app.page.update(); return
        if not metas:
            plugins_list.controls.append(ft.Text("Nenhum plugin encontrado.", color=T.MUTED, size=12))
        for m in metas:
            name = getattr(m, 'name', None) or (m.get('name') if isinstance(m, dict) else str(m))
            desc = getattr(m, 'description', '') or (m.get('description','') if isinstance(m, dict) else '')
            plugins_list.controls.append(ft.Container(
                padding=8, border_radius=8, bgcolor=T.SURFACE_2,
                content=ft.Column([ft.Text(str(name), size=12, weight=ft.FontWeight.W_600), ft.Text(str(desc), size=11, color=T.MUTED)], spacing=2)
            ))
        app.page.update()

    plugins_card = _card("Plugins", Icons.EXTENSION_ROUNDED, ft.Column([
        ft.Row([ft.OutlinedButton("Recarregar", icon=Icons.REFRESH_ROUNDED, on_click=load_plugins)], spacing=8),
        plugins_list,
    ], spacing=8))
    try:
        load_plugins()
    except Exception:
        pass

    return ft.Column([
        ft.Text("Ferramentas", size=22, weight=ft.FontWeight.W_800, color=T.TEXT),
        ft.Text("Device tree, scripts e plugins no mesmo lugar.", size=12, color=T.MUTED),
        tabs_control([
            ("Apktool", ft.Container(apktool_card, padding=ft.Padding.only(top=10))),
            ("Device Tree", ft.Container(dt_card, padding=ft.Padding.only(top=10))),
            ("Scripts", ft.Container(scripts_card, padding=ft.Padding.only(top=10))),
            ("Plugins", ft.Container(plugins_card, padding=ft.Padding.only(top=10))),
        ], selected_index=0),
    ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
