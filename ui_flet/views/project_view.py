from __future__ import annotations

import os
from pathlib import Path
import flet as ft
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control

Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)


def _card(title: str, icon, content: ft.Control, actions: list[ft.Control] | None = None) -> ft.Control:
    header = ft.Row([
        ft.Icon(icon, size=18, color=T.ACCENT),
        ft.Text(title, size=14, weight=ft.FontWeight.W_700, color=T.TEXT),
        ft.Container(expand=True),
        *(actions or []),
    ], spacing=8)
    return ft.Container(
        bgcolor=T.SURFACE,
        border=ft.Border.all(1, T.BORDER),
        border_radius=T.RADIUS,
        padding=16,
        shadow=ft.BoxShadow(blur_radius=18, color="#00000030", offset=ft.Offset(0, 6)),
        content=ft.Column([header, ft.Container(height=4), content], spacing=6, tight=True),
    )


def build(app) -> ft.Control:
    s = app.state
    p = s.current_project

    # --- new project ---
    name_field = ft.TextField(label="Nome do projeto", dense=True, expand=True, border_color=T.BORDER)
    source_field = ft.TextField(label="Fonte (arquivo/pasta) — opcional", dense=True, expand=True, border_color=T.BORDER)

    async def pick_source(_):
        fp = ft.FilePicker()
        app.page.services.append(fp)
        app.page.update()
        try:
            files = await fp.pick_files(allow_multiple=False, dialog_title="Selecionar ROM/arquivo")
            if files:
                source_field.value = files[0].path
                app.page.update()
        except Exception:
            # fallback event-based
            def on_result(e):
                if getattr(e, 'files', None):
                    source_field.value = e.files[0].path
                    app.page.update()
            fp2 = ft.FilePicker(on_result=on_result)
            app.page.overlay.append(fp2)
            app.page.update()
            await fp2.pick_files(allow_multiple=False, dialog_title="Selecionar ROM/arquivo")

    async def pick_source_dir(_):
        fp = ft.FilePicker()
        app.page.services.append(fp)
        app.page.update()
        try:
            path = await fp.get_directory_path(dialog_title="Selecionar pasta de origem")
            if path:
                source_field.value = path
                app.page.update()
        except Exception:
            def on_result(e):
                if getattr(e, 'path', None):
                    source_field.value = e.path
                    app.page.update()
            fp2 = ft.FilePicker(on_result=on_result)
            app.page.overlay.append(fp2)
            app.page.update()
            await fp2.get_directory_path(dialog_title="Selecionar pasta de origem")

    def do_create(_):
        name = (name_field.value or "").strip()
        if not name:
            app.toast("Informe o nome do projeto.", error=True)
            return
        src = (source_field.value or "").strip() or None
        def work():
            return s.create_project(name, src)
        def done(proj):
            name_field.value = ""
            source_field.value = ""
            app._refresh_project_dropdown()
            app.toast(f"Projeto '{proj.name}' criado.")
            app.show("project")
        app.run_bg("Criar projeto", work, on_done=done)

    create_card = _card("Novo projeto", Icons.ADD_BOX_ROUNDED, ft.Column([
        ft.Row([name_field], spacing=8),
        ft.Row([
            source_field,
            ft.IconButton(icon=Icons.FILE_OPEN_ROUNDED, tooltip="Escolher arquivo", on_click=pick_source),
            ft.IconButton(icon=Icons.FOLDER_OPEN_ROUNDED, tooltip="Escolher pasta", on_click=pick_source_dir),
        ], spacing=6),
        ft.Row([
            ft.FilledButton("Criar projeto", icon=Icons.ADD_ROUNDED, on_click=do_create),
        ], alignment=ft.MainAxisAlignment.END),
    ], spacing=8))

    # --- current project info / actions ---
    if p is None:
        info_body = ft.Column([
            ft.Text("Nenhum projeto selecionado.", color=T.MUTED),
            ft.Text("Crie um projeto novo ou selecione um existente no topo.", color=T.MUTED, size=12),
        ], spacing=4)
    else:
        info_rows = [
            ("Nome", p.name),
            ("Pasta", str(p.dir)),
            ("Input", str(p.input_dir)),
            ("Output", str(p.output_dir)),
            ("Workspace", str(p.work_dir)),
        ]
        info_grid = ft.Column([
            ft.Row([
                ft.Text(k, size=12, color=T.MUTED, width=90),
                ft.Text(v, size=12, color=T.TEXT, selectable=True, expand=True),
            ], spacing=8) for k, v in info_rows
        ], spacing=4)

        def do_delete(_):
            def yes():
                name = p.name
                app.run_bg("Excluir projeto", lambda: s.delete_project(name), on_done=lambda _r: (app._refresh_project_dropdown(), app.show("project")))
            app.confirm("Excluir projeto", f"Excluir '{p.name}'? Isso remove a pasta do projeto.", yes)

        def do_clean(_):
            def yes():
                name = p.name
                app.run_bg("Limpar projeto", lambda: s.clean_project(name, keep_input=True), on_done=lambda _r: (app._refresh_project_dropdown(), app.show("project"), app.toast("Projeto limpo (input mantido).")))
            app.confirm("Limpar projeto", f"Limpar workspace/output de '{p.name}'? O input será mantido.", yes)

        def open_folder(_):
            path = str(p.dir)
            try:
                if os.name == "nt":
                    os.startfile(path)  # type: ignore
                else:
                    import subprocess
                    subprocess.Popen(["xdg-open", path])
            except Exception as e:
                app.toast(f"Não foi possível abrir: {e}", error=True)

        info_body = ft.Column([
            info_grid,
            ft.Row([
                ft.OutlinedButton("Abrir pasta", icon=Icons.FOLDER_OPEN_ROUNDED, on_click=open_folder),
                ft.OutlinedButton("Limpar", icon=Icons.CLEANING_SERVICES_ROUNDED, on_click=do_clean),
                ft.OutlinedButton("Excluir", icon=Icons.DELETE_OUTLINE_ROUNDED, on_click=do_delete),
            ], spacing=8, wrap=True),
        ], spacing=10)

    project_card = _card("Projeto atual", Icons.FOLDER_SPECIAL_ROUNDED, info_body)

    # --- extract ROM / import ---
    extract_status = ft.Text("Nenhuma fonte detectada.", size=12, color=T.MUTED)
    keep_super = ft.Checkbox(label="Manter super.img", value=False)
    keep_samsung = ft.Checkbox(label="Manter tar Samsung", value=False)
    verify_md5 = ft.Checkbox(label="Verificar MD5", value=True)
    unpack_only = ft.Checkbox(label="Somente unpack (sem extrair tudo)", value=False)

    def detect(_):
        if not s.current_project:
            app.toast("Selecione um projeto.", error=True)
            return
        def work():
            inp = Path(s.current_project.input_dir)
            files = [x for x in inp.rglob('*') if x.is_file()] if inp.exists() else []
            names = [f.name for f in files[:20]]
            # tenta detectar o tipo do maior arquivo compatível
            detected = ""
            candidates = []
            for ext in (".zip", ".tar.md5", ".tar", ".ozip", ".bin", ".img", ".7z"):
                candidates.extend(inp.rglob(f"*{ext}"))
            candidates = [c for c in candidates if c.is_file()]
            if candidates:
                src = sorted(candidates, key=lambda x: x.stat().st_size, reverse=True)[0]
                try:
                    detected = s.extractor.detect_type(src)
                except Exception:
                    detected = ""
                return len(files), names, src.name, detected
            return len(files), names, "", ""
        def done(res):
            n, names, src_name, detected = res
            msg = f"{n} arquivo(s) no input."
            if src_name:
                msg += f" | Fonte: {src_name}"
            if detected:
                msg += f" | Tipo: {detected}"
            if names:
                msg += " | Ex: " + ", ".join(names[:5])
            extract_status.value = msg
            app.page.update()
        app.run_bg("Detectar input", work, on_done=done)

    def do_extract(_):
        if not s.current_project:
            app.toast("Selecione um projeto.", error=True)
            return
        def work():
            # Opções salvas para referência (o extrator atual usa detecção automática)
            s.extract_options = {
                "keep_super": bool(keep_super.value),
                "keep_samsung_tar": bool(keep_samsung.value),
                "verify_md5": bool(verify_md5.value),
                "unpack_only": bool(unpack_only.value),
            }
            inp = Path(s.current_project.input_dir)
            candidates = []
            if inp.exists():
                for ext in (".zip", ".tar.md5", ".tar", ".ozip", ".bin", ".img", ".7z"):
                    candidates.extend(inp.rglob(f"*{ext}"))
            candidates = [c for c in candidates if c.is_file()]
            if not candidates:
                raise RuntimeError("Nenhum arquivo de ROM encontrado em input/. Importe um arquivo primeiro.")
            source = sorted(candidates, key=lambda x: x.stat().st_size, reverse=True)[0]
            s.log(f"Fonte detectada: {source.name}")
            # extract(source, out_dir) - mesma assinatura do core
            return s.extractor.extract(str(source), str(s.current_project.dir))
        def done(result):
            app.toast("Extração concluída.")
            app.show("project")
        app.run_bg("Extrair ROM", work, on_done=done)

    async def import_input(_):
        if not s.current_project:
            app.toast("Selecione um projeto.", error=True)
            return
        fp = ft.FilePicker()
        app.page.services.append(fp)
        app.page.update()
        try:
            files = await fp.pick_files(allow_multiple=False, dialog_title="Importar ROM para o projeto")
            if not files:
                return
            src = files[0].path
        except Exception:
            return
        def work():
            import shutil
            dst_dir = Path(s.current_project.input_dir)
            dst_dir.mkdir(parents=True, exist_ok=True)
            dst = dst_dir / Path(src).name
            if str(Path(src).resolve()) != str(dst.resolve()):
                shutil.copy2(src, dst)
            return dst
        def done(dst):
            app.toast(f"Importado: {dst.name}")
            detect(None)
        app.run_bg("Importar arquivo", work, on_done=done)

    extract_card = _card("Extrair ROM / Importar input", Icons.UNARCHIVE_ROUNDED, ft.Column([
        ft.Text("Importe a ROM para o projeto e extraia. A extração roda em segundo plano (sem travar a UI).", size=12, color=T.MUTED),
        ft.Row([
            ft.FilledButton("Importar arquivo", icon=Icons.UPLOAD_FILE_ROUNDED, on_click=import_input),
            ft.OutlinedButton("Detectar input", icon=Icons.SEARCH_ROUNDED, on_click=detect),
            ft.FilledTonalButton("Extrair ROM", icon=Icons.PLAY_ARROW_ROUNDED, on_click=do_extract),
        ], spacing=8, wrap=True),
        ft.Row([keep_super, keep_samsung, verify_md5, unpack_only], wrap=True, spacing=10),
        extract_status,
    ], spacing=8))

    # layout compact (2 columns on wide, stacked otherwise)
    return ft.Column([
        ft.Text("Projeto", size=22, weight=ft.FontWeight.W_800, color=T.TEXT),
        ft.Text("Gerencie projetos e extraia a ROM base. Tudo em um lugar, sem travamentos.", size=12, color=T.MUTED),
        ft.ResponsiveRow([
            ft.Container(create_card, col={"md": 6, "xs": 12}),
            ft.Container(project_card, col={"md": 6, "xs": 12}),
        ], spacing=12, run_spacing=12),
        extract_card,
    ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
