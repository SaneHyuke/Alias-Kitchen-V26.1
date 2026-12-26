from __future__ import annotations

import os
from pathlib import Path
import flet as ft
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control

Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)



def _card(title, icon, content, actions=None):
    return ft.Container(
        bgcolor=T.SURFACE,
        border=ft.Border.all(1, T.BORDER),
        border_radius=T.RADIUS,
        padding=16,
        shadow=ft.BoxShadow(blur_radius=18, color="#00000030", offset=ft.Offset(0, 6)),
        content=ft.Column([
            ft.Row([ft.Icon(icon, size=18, color=T.ACCENT), ft.Text(title, size=14, weight=ft.FontWeight.W_700, color=T.TEXT), ft.Container(expand=True), *(actions or [])], spacing=8),
            content
        ], spacing=8, tight=True)
    )


def build(app) -> ft.Control:
    s = app.state
    p = s.current_project
    proj_dir = Path(p.dir) if p else None

    # ---------- Partition ----------
    part_image = ft.TextField(label="Imagem (.img)", dense=True, expand=True, border_color=T.BORDER,
                              value=str(proj_dir / "workspace") if proj_dir else "")
    part_out = ft.TextField(label="Pasta de saída", dense=True, expand=True, border_color=T.BORDER,
                            value=str(proj_dir / "workspace" / "extracted") if proj_dir else "")
    part_fs = ft.Dropdown(label="FS", width=140, dense=True, value="erofs",
                          options=[dropdown_option(x) for x in ("erofs", "ext4", "f2fs")])
    part_src_dir = ft.TextField(label="Pasta fonte (repack)", dense=True, expand=True, border_color=T.BORDER,
                                value=str(proj_dir / "workspace" / "extracted") if proj_dir else "")
    part_out_img = ft.TextField(label="Imagem de saída (repack)", dense=True, expand=True, border_color=T.BORDER,
                                value=str(proj_dir / "output" / "repacked.img") if proj_dir else "")
    part_result = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def pick_file(target: ft.TextField):
        async def _pick(_):
            fp = ft.FilePicker()
            app.page.services.append(fp)
            app.page.update()
            try:
                files = await fp.pick_files(allow_multiple=False)
                if files:
                    target.value = files[0].path
                    app.page.update()
            except Exception:
                pass
        return _pick

    def pick_dir(target: ft.TextField):
        async def _pick(_):
            fp = ft.FilePicker()
            app.page.services.append(fp)
            app.page.update()
            try:
                path = await fp.get_directory_path()
                if path:
                    target.value = path
                    app.page.update()
            except Exception:
                pass
        return _pick

    def do_extract_partition(_):
        img = (part_image.value or "").strip()
        out = (part_out.value or "").strip()
        if not img or not out:
            app.toast("Informe imagem e pasta de saída.", error=True); return
        def work():
            return s.partitions.extract_partition(img, out)
        def done(r):
            part_result.value = f"Extraído: {r}"
            app.toast("Partição extraída.")
            app.page.update()
        app.run_bg("Extrair partição", work, on_done=done)

    def do_repack_partition(_):
        src = (part_src_dir.value or "").strip()
        out_img = (part_out_img.value or "").strip()
        fs = part_fs.value or "erofs"
        if not src or not out_img:
            app.toast("Informe pasta fonte e imagem de saída.", error=True); return
        def work():
            return s.partitions.repack_partition(src, out_img, fs)
        def done(r):
            part_result.value = f"Reempacotado: {r}"
            app.toast("Partição reempacotada.")
            app.page.update()
        app.run_bg("Repack partição", work, on_done=done)

    partition_card = _card("Partição (imagem)", Icons.STORAGE_ROUNDED, ft.Column([
        ft.Row([part_image, ft.IconButton(icon=Icons.FILE_OPEN_ROUNDED, on_click=pick_file(part_image))], spacing=4),
        ft.Row([part_out, ft.IconButton(icon=Icons.FOLDER_OPEN_ROUNDED, on_click=pick_dir(part_out))], spacing=4),
        ft.Row([
            ft.FilledTonalButton("Extrair", icon=Icons.UNARCHIVE_ROUNDED, on_click=do_extract_partition),
        ], spacing=8),
        ft.Divider(color=T.BORDER, height=10),
        ft.Row([part_src_dir, ft.IconButton(icon=Icons.FOLDER_OPEN_ROUNDED, on_click=pick_dir(part_src_dir))], spacing=4),
        ft.Row([part_out_img, part_fs], spacing=8),
        ft.Row([ft.FilledButton("Repack", icon=Icons.ARCHIVE_ROUNDED, on_click=do_repack_partition)], spacing=8),
        part_result,
    ], spacing=8))

    # ---------- Super ----------
    super_img = ft.TextField(label="super.img", dense=True, expand=True, border_color=T.BORDER,
                             value=str(proj_dir / "workspace" / "super.img") if proj_dir else "")
    super_out = ft.TextField(label="Pasta extração", dense=True, expand=True, border_color=T.BORDER,
                             value=str(proj_dir / "workspace" / "super") if proj_dir else "")
    super_out_img = ft.TextField(label="Saída super.img (repack)", dense=True, expand=True, border_color=T.BORDER,
                                 value=str(proj_dir / "output" / "super.new.img") if proj_dir else "")
    super_size = ft.TextField(label="Device size (bytes)", dense=True, width=220, border_color=T.BORDER)
    super_group = ft.TextField(label="Grupo", dense=True, width=120, value="main", border_color=T.BORDER)
    super_info = ft.Text("Sem inspeção.", size=12, color=T.MUTED, selectable=True)
    super_parts = ft.Column([], spacing=4)

    def do_inspect_super(_):
        img = (super_img.value or "").strip()
        if not img:
            app.toast("Informe o caminho do super.img.", error=True); return
        def work():
            return s.super_manager.inspect(img)
        def done(info):
            size = info.get("size") or info.get("device_size") or 0
            super_size.value = str(size) if size else super_size.value
            parts = info.get("partitions", []) or []
            super_parts.controls.clear()
            lines = [f"Tamanho: {size} | Partições: {len(parts)}"]
            for part in parts:
                name = part.get("name", "?")
                psize = part.get("size", part.get("readonly", ""))
                lines.append(f"• {name} ({psize})")
            super_info.value = "\n".join(lines)
            app.toast("Super inspecionado.")
            app.page.update()
        app.run_bg("Inspecionar super", work, on_done=done)

    def do_extract_super(_):
        img = (super_img.value or "").strip()
        out = (super_out.value or "").strip()
        if not img or not out:
            app.toast("Informe super.img e pasta de saída.", error=True); return
        def work():
            return s.extractor.extract(img, out)
        def done(_r):
            # listar imgs extraídas
            folder = Path(out)
            imgs = sorted(folder.rglob("*.img")) if folder.exists() else []
            super_info.value = f"Extraídas {len(imgs)} imagem(ns) para {out}"
            super_parts.controls.clear()
            for im in imgs:
                try: sz = im.stat().st_size
                except Exception: sz = 0
                super_parts.controls.append(ft.Checkbox(label=f"{im.name} ({sz} B)", value=True, data=str(im)))
            app.toast("Super extraído.")
            app.page.update()
        app.run_bg("Extrair super", work, on_done=done)

    def do_repack_super(_):
        out_img = (super_out_img.value or "").strip()
        if not out_img:
            app.toast("Informe a saída do super.img.", error=True); return
        try:
            size = int((super_size.value or "0").strip())
        except ValueError:
            size = 0
        if size <= 0:
            app.toast("Device size inválido.", error=True); return
        group = (super_group.value or "main").strip()
        parts = []
        for ctrl in super_parts.controls:
            if isinstance(ctrl, ft.Checkbox) and ctrl.value and ctrl.data:
                pth = str(ctrl.data)
                parts.append({"name": Path(pth).stem, "image": pth, "group": group, "readonly": True})
        # fallback: pegar imgs da pasta de extração
        if not parts:
            folder = Path((super_out.value or "").strip())
            if folder.exists():
                for im in sorted(folder.glob("*.img")):
                    parts.append({"name": im.stem, "image": str(im), "group": group, "readonly": True})
        if not parts:
            app.toast("Nenhuma partição selecionada para repack.", error=True); return
        def work():
            return s.super_manager.repack(out_img, device_size=size, groups={group: size}, partitions=parts)
        def done(_r):
            app.toast("Super reempacotado.")
            super_info.value = f"Super reempacotado: {out_img}"
            app.page.update()
        app.run_bg("Repack super", work, on_done=done)

    super_card = _card("Super (dinâmico)", Icons.LAYERS_ROUNDED, ft.Column([
        ft.Row([super_img, ft.IconButton(icon=Icons.FILE_OPEN_ROUNDED, on_click=pick_file(super_img))], spacing=4),
        ft.Row([super_out, ft.IconButton(icon=Icons.FOLDER_OPEN_ROUNDED, on_click=pick_dir(super_out))], spacing=4),
        ft.Row([
            ft.OutlinedButton("Inspecionar", icon=Icons.SEARCH_ROUNDED, on_click=do_inspect_super),
            ft.FilledTonalButton("Extrair", icon=Icons.UNARCHIVE_ROUNDED, on_click=do_extract_super),
        ], spacing=8, wrap=True),
        ft.Row([super_size, super_group, super_out_img], spacing=8, wrap=True),
        ft.Row([ft.FilledButton("Repack super", icon=Icons.ARCHIVE_ROUNDED, on_click=do_repack_super)], spacing=8),
        super_info,
        ft.Container(content=super_parts, padding=ft.Padding.only(left=4)),
    ], spacing=8))

    # ---------- Explorer ----------
    explorer_path = ft.TextField(label="Pasta", dense=True, expand=True, border_color=T.BORDER,
                                 value=str(proj_dir) if proj_dir else str(Path.home()))
    explorer_list = ft.ListView(expand=True, spacing=2, height=260)

    def load_explorer(_=None):
        path = Path((explorer_path.value or "").strip() or ".")
        explorer_list.controls.clear()
        if not path.exists():
            explorer_list.controls.append(ft.Text("Pasta não encontrada.", color=T.DANGER))
            app.page.update(); return
        try:
            items = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except Exception as e:
            explorer_list.controls.append(ft.Text(str(e), color=T.DANGER))
            app.page.update(); return
        # up
        if path.parent != path:
            explorer_list.controls.append(ft.ListTile(
                leading=ft.Icon(Icons.ARROW_UPWARD_ROUNDED, color=T.MUTED),
                title=ft.Text("..", color=T.MUTED),
                dense=True,
                on_click=lambda e, p=str(path.parent): (setattr(explorer_path, 'value', p), load_explorer()),
            ))
        for it in items[:300]:
            is_dir = it.is_dir()
            icon = Icons.FOLDER_ROUNDED if is_dir else Icons.DESCRIPTION_ROUNDED
            def make_open(pth=it, d=is_dir):
                def _o(e):
                    if d:
                        explorer_path.value = str(pth)
                        load_explorer()
                    else:
                        explorer_path.value = str(pth)
                        app.page.update()
                return _o
            explorer_list.controls.append(ft.ListTile(
                leading=ft.Icon(icon, color=T.ACCENT if is_dir else T.MUTED),
                title=ft.Text(it.name, size=12),
                subtitle=ft.Text(str(it.stat().st_size) + " B" if it.is_file() else "pasta", size=10, color=T.MUTED),
                dense=True,
                on_click=make_open(),
            ))
        app.page.update()

    def explorer_delete(_):
        target = Path((explorer_path.value or "").strip())
        if not target.exists() or (proj_dir and target == proj_dir):
            app.toast("Selecione um arquivo/pasta válido (não a raiz do projeto).", error=True); return
        def yes():
            def work():
                import shutil
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            def done(_r):
                explorer_path.value = str(target.parent)
                load_explorer()
                app.toast("Removido.")
            app.run_bg("Remover", work, on_done=done)
        app.confirm("Remover", f"Remover '{target.name}'?", yes)

    explorer_card = _card("Explorador do projeto", Icons.FOLDER_OPEN_ROUNDED, ft.Column([
        ft.Row([
            explorer_path,
            ft.IconButton(icon=Icons.REFRESH_ROUNDED, on_click=load_explorer, tooltip="Atualizar"),
            ft.IconButton(icon=Icons.DELETE_OUTLINE_ROUNDED, on_click=explorer_delete, tooltip="Remover selecionado"),
        ], spacing=4),
        ft.Container(content=explorer_list, border=ft.Border.all(1, T.BORDER), border_radius=8, bgcolor="#11181B"),
    ], spacing=8))

    # initial load
    try:
        load_explorer()
    except Exception:
        pass

    return ft.Column([
        ft.Text("Workspace", size=22, weight=ft.FontWeight.W_800, color=T.TEXT),
        ft.Text("Extraia/reempacote partições, gerencie super.img e navegue pelos arquivos.", size=12, color=T.MUTED),
        tabs_control([
            ("Partição", ft.Container(partition_card, padding=ft.Padding.only(top=10))),
            ("Super", ft.Container(super_card, padding=ft.Padding.only(top=10))),
            ("Explorador", ft.Container(explorer_card, padding=ft.Padding.only(top=10))),
        ], selected_index=0),
    ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
