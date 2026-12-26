from __future__ import annotations

from pathlib import Path

import flet as ft

from core.avb import avb_flags
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control

Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)


def _card(title, icon, content, subtitle: str | None = None):
    header_controls = [
        ft.Icon(icon, size=18, color=T.ACCENT),
        ft.Text(title, size=14, weight=ft.FontWeight.W_700, color=T.TEXT),
    ]
    if subtitle:
        header_controls.append(ft.Text(subtitle, size=11, color=T.MUTED, expand=True))
    return ft.Container(
        bgcolor=T.SURFACE,
        border=ft.Border.all(1, T.BORDER),
        border_radius=T.RADIUS,
        padding=16,
        shadow=ft.BoxShadow(blur_radius=18, color="#00000030", offset=ft.Offset(0, 6)),
        content=ft.Column([
            ft.Row(header_controls, spacing=8),
            content,
        ], spacing=10, tight=True),
    )


def build(app) -> ft.Control:
    s = app.state
    p = s.current_project
    work_dir = Path(p.work_dir) if p else None
    output_dir = Path(p.output_dir) if p else None

    def out_path(name: str) -> str:
        return str(output_dir / name) if output_dir else ""

    def work_path(*parts: str) -> str:
        return str(work_dir.joinpath(*parts)) if work_dir else ""

    # ---------------- pickers (Flet 1.x: async + service) ----------------
    def browse_button(target: ft.TextField, mode: str, dialog_title: str,
                      save_name: str | None = None, save_ext: str | None = None):
        async def _pick(_):
            fp = ft.FilePicker()
            app.page.services.append(fp)
            app.page.update()
            try:
                if mode == "file":
                    files = await fp.pick_files(
                        allow_multiple=False,
                        dialog_title=dialog_title,
                        allowed_extensions=["img"],
                    )
                    if files:
                        target.value = files[0].path
                elif mode == "dir":
                    path = await fp.get_directory_path(dialog_title=dialog_title)
                    if path:
                        target.value = path
                elif mode == "save":
                    current = (target.value or "").strip()
                    file_name = Path(current).name if current else save_name
                    ext = (Path(current).suffix.lstrip(".") if current else "") or save_ext
                    path = await fp.save_file(
                        dialog_title=dialog_title,
                        file_name=file_name,
                        allowed_extensions=[ext] if ext else None,
                    )
                    if path:
                        target.value = path
                app.page.update()
            except Exception as exc:
                app.toast(f"Erro ao selecionar: {exc}", error=True)
        return ft.FilledTonalButton("…", width=44, on_click=_pick, tooltip=dialog_title)

    def path_field(hint: str, value: str = "", expand=True, width=None):
        return ft.TextField(
            hint_text=hint,
            value=value,
            dense=True,
            expand=expand,
            width=width,
            border_color=T.BORDER,
            focused_border_color=T.ACCENT,
        )

    def full_row(button):
        return ft.Row([button], spacing=0)

    # ---------------- validações amigáveis (antes de executar) ----------------
    def _fail(message: str, status=None) -> bool:
        if status is not None:
            status.value = message
        app.toast(message, error=True)
        try:
            app.page.update()
        except Exception:
            pass
        return False

    def _require_file(path: str, label: str, status=None) -> bool:
        if not path:
            return _fail(f"Informe {label}.", status)
        if not Path(path).is_file():
            return _fail(f"Arquivo não encontrado ({label}): {path}", status)
        return True

    def _require_dir(path: str, label: str, status=None) -> bool:
        if not path:
            return _fail(f"Informe {label}.", status)
        if not Path(path).is_dir():
            return _fail(f"Pasta não encontrada ({label}): {path}", status)
        return True

    def _require_tools(names, status=None) -> bool:
        if isinstance(names, str):
            names = [names]
        missing = []
        for name in names:
            try:
                ok = bool(s.binaries.resolve(name).exists)
            except Exception:
                ok = False
            if not ok:
                missing.append(name)
        if missing:
            return _fail(
                f"Ferramenta(s) não encontrada(s): {', '.join(missing)}. "
                "Baixe em Configurações > Binários e tente de novo.",
                status,
            )
        return True

    def _require_listed_files(paths, label: str, status=None) -> bool:
        missing = [x for x in paths if not Path(x).is_file()]
        if missing:
            return _fail(
                f"{len(missing)} {label} não encontrado(s), ex.: {missing[0]}",
                status,
            )
        return True

    # ================= Build: ZIP flashável =================
    zip_images = ft.TextField(
        label="Imagens para incluir (uma por linha)",
        multiline=True, min_lines=4, max_lines=7, dense=True, border_color=T.BORDER,
    )
    zip_out = path_field("Saída .zip", out_path("AliasKitchen-flashable.zip"))
    zip_browse = browse_button(zip_out, "save", "Salvar ZIP flashável", "AliasKitchen-flashable.zip", "zip")
    zip_status = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def collect_images():
        if not p:
            raise RuntimeError("Selecione um projeto.")
        images: list[str] = []
        for folder in (Path(p.work_dir), Path(p.output_dir)):
            if folder.exists():
                images.extend(str(x) for x in sorted(folder.rglob("*.img"))[:64])
        return list(dict.fromkeys(images))

    def fill_zip_images(_):
        def done(images):
            zip_images.value = "\n".join(images)
            if images:
                zip_status.value = f"{len(images)} imagem(ns) encontradas."
            else:
                zip_status.value = "Nenhuma imagem (.img) em work/ e output/. Importe/extraia uma ROM ou escolha os arquivos com …"
                app.toast("Nenhuma imagem (.img) encontrada no projeto.")
            app.page.update()
        app.run_bg("Atualizar imagens", collect_images, on_done=done)

    def do_build_zip(_):
        images = [x.strip() for x in (zip_images.value or "").splitlines() if x.strip()]
        out = (zip_out.value or "").strip()
        if not images:
            app.toast("Informe ao menos uma imagem.", error=True); return
        if not out:
            app.toast("Informe a saída .zip.", error=True); return
        if not _require_listed_files(images, "imagem(ns)", zip_status):
            return
        def done(r):
            zip_status.value = f"ZIP criado: {r.get('output', out)}"
            app.toast("ZIP flashável criado.")
            app.page.update()
        app.run_bg("Gerar ZIP", lambda: s.builder.build_flashable_zip(out, images), on_done=done)

    zip_card = _card("ZIP Flashável", Icons.FOLDER_ZIP_ROUNDED, ft.Column([
        zip_images,
        full_row(ft.OutlinedButton("Atualizar", icon=Icons.REFRESH_ROUNDED, expand=True, on_click=fill_zip_images)),
        ft.Row([zip_out, zip_browse], spacing=8),
        full_row(ft.FilledButton("Gerar ZIP flashável", icon=Icons.PLAY_ARROW_ROUNDED, expand=True, on_click=do_build_zip)),
        ft.Text("As imagens são copiadas para images/ dentro do ZIP, com updater-script gerado automaticamente.", size=11, color=T.MUTED),
        zip_status,
    ], spacing=8))

    # ================= Build: TAR Odin =================
    tar_files = ft.TextField(
        label="Imagens para incluir (uma por linha)",
        multiline=True, min_lines=4, max_lines=7, dense=True, border_color=T.BORDER,
    )
    tar_out = path_field("Saída .tar", out_path("AliasKitchen.tar"))
    tar_browse = browse_button(tar_out, "save", "Salvar TAR Odin", "AliasKitchen.tar", "tar")
    tar_status = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def fill_tar_files(_):
        def done(images):
            tar_files.value = "\n".join(images)
            tar_status.value = f"{len(images)} arquivo(s) encontrados." if images else "Nenhuma imagem (.img) encontrada no projeto."
            app.page.update()
        app.run_bg("Atualizar arquivos", collect_images, on_done=done)

    def do_build_tar(_):
        files = [x.strip() for x in (tar_files.value or "").splitlines() if x.strip()]
        out = (tar_out.value or "").strip()
        if not files:
            app.toast("Informe ao menos um arquivo.", error=True); return
        if not out:
            app.toast("Informe a saída .tar.", error=True); return
        if not _require_listed_files(files, "arquivo(s)", tar_status):
            return
        def done(r):
            tar_status.value = f"TAR criado: {r.get('output', out)}"
            app.toast("TAR Odin criado.")
            app.page.update()
        app.run_bg("Gerar TAR", lambda: s.builder.build_tar(out, files), on_done=done)

    tar_card = _card("TAR Odin", Icons.INVENTORY_2_ROUNDED, ft.Column([
        tar_files,
        full_row(ft.OutlinedButton("Atualizar", icon=Icons.REFRESH_ROUNDED, expand=True, on_click=fill_tar_files)),
        ft.Row([tar_out, tar_browse], spacing=8),
        full_row(ft.FilledButton("Gerar TAR Odin", icon=Icons.PLAY_ARROW_ROUNDED, expand=True, on_click=do_build_tar)),
        tar_status,
    ], spacing=8))

    # ================= Build: Imagem de partição =================
    image_source = path_field("Pasta fonte da partição", work_path("system"))
    image_source_btn = browse_button(image_source, "dir", "Selecionar pasta da partição")
    image_fs = ft.Dropdown(
        label="FS", width=140, dense=True, value="erofs",
        options=[dropdown_option(x) for x in ("erofs", "ext4", "f2fs")],
        border_color=T.BORDER,
    )
    image_label = path_field("Label (ex.: system)", "system")
    image_out = path_field("Imagem de saída (.img)", out_path("system.new.img"))
    image_out_btn = browse_button(image_out, "save", "Salvar imagem da partição", "system.new.img", "img")
    image_status = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def do_build_image(_):
        src = (image_source.value or "").strip()
        out = (image_out.value or "").strip()
        fs = image_fs.value or "erofs"
        label = (image_label.value or "").strip()
        if not src or not out:
            app.toast("Informe a pasta fonte e a imagem de saída.", error=True); return
        if not _require_dir(src, "Pasta fonte da partição", image_status):
            return
        tools_by_fs = {
            "erofs": ["mkfs.erofs"],
            "ext4": ["make_ext4fs"],
            "f2fs": ["mkfs.f2fs", "sload.f2fs"],
        }
        if not _require_tools(tools_by_fs.get(fs, ["mkfs.erofs"]), image_status):
            return
        def done(r):
            image_status.value = f"Imagem criada: {r.get('output', out)}"
            app.toast("Imagem de partição criada.")
            app.page.update()
        app.run_bg("Gerar imagem", lambda: s.builder.build_partition_image(src, out, fs=fs, label=label), on_done=done)

    image_card = _card("Imagem de partição", Icons.IMAGE_ROUNDED, ft.Column([
        ft.Row([image_source, image_source_btn], spacing=8),
        ft.Row([image_fs, image_label], spacing=8),
        ft.Row([image_out, image_out_btn], spacing=8),
        full_row(ft.FilledButton("Gerar imagem de partição", icon=Icons.BUILD_ROUNDED, expand=True, on_click=do_build_image)),
        image_status,
    ], spacing=8))

    build_page = ft.Container(
        padding=ft.Padding.only(top=10),
        content=tabs_control([
            ("Pacote", zip_card),
            ("TAR Odin", tar_card),
            ("Imagem", image_card),
        ], selected_index=0),
    )

    # ================= Boot =================
    boot_image = path_field("Imagem do boot (.img)", work_path("boot.img"))
    boot_unpack_dir = path_field("Pasta unpack", work_path("boot_unpacked"))
    boot_output = path_field("Imagem de saída (.img)", out_path("new-boot.img"))
    boot_status = ft.Text("Status: pronto", size=12, color=T.MUTED, selectable=True)

    fstab_list = ft.ListView(spacing=2, height=110, padding=6)
    boot_result = ft.TextField(
        label="Resultado do patch",
        multiline=True, min_lines=3, max_lines=6, dense=True,
        read_only=True, border_color=T.BORDER,
    )

    def refresh_fstab_list(_=None):
        raw_dir = (boot_unpack_dir.value or "").strip()
        fstab_list.controls.clear()
        if not raw_dir:
            fstab_list.controls.append(ft.Text("Informe a pasta unpack e clique em Atualizar.", size=12, color=T.MUTED))
            app.page.update()
            return
        folder = Path(raw_dir)
        if not folder.exists():
            fstab_list.controls.append(ft.Text(f"Pasta não encontrada: {folder}", size=12, color=T.DANGER))
            app.page.update()
            return

        def work():
            return sorted(s.boot.find_fstab_files(str(folder)))

        def done(files):
            fstab_list.controls.clear()
            if not files:
                fstab_list.controls.append(ft.Text("Nenhum fstab encontrado.", size=12, color=T.MUTED))
            for fp in files:
                def select(_e, path=fp):
                    boot_status.value = f"fstab selecionado: {Path(path).name}"
                    app.page.update()
                fstab_list.controls.append(ft.ListTile(
                    leading=ft.Icon(Icons.DESCRIPTION_ROUNDED, size=16, color=T.ACCENT),
                    title=ft.Text(fp, size=12, color=T.TEXT, selectable=True),
                    dense=True,
                    on_click=select,
                ))
            boot_status.value = f"{len(files)} fstab(s) encontrado(s)."
            app.page.update()

        app.run_bg("Buscar fstab", work, on_done=done)

    def boot_unpack_action(_):
        img = (boot_image.value or "").strip()
        out = (boot_unpack_dir.value or "").strip()
        if not img or not out:
            app.toast("Informe a imagem do boot e a pasta unpack.", error=True); return
        if not _require_file(img, "Imagem do boot", boot_status):
            return
        if not _require_tools("magiskboot", boot_status):
            return
        def done(r):
            boot_status.value = f"Status: desempacotado → {r.get('output', out)}"
            app.toast("Boot desempacotado.")
            app.page.update()
            refresh_fstab_list()
        app.run_bg("Desempacotar boot", lambda: s.boot.unpack(img, out), on_done=done)

    def boot_repack_action(_):
        src = (boot_unpack_dir.value or "").strip()
        out = (boot_output.value or "").strip()
        if not src or not out:
            app.toast("Informe a pasta unpack e a imagem de saída.", error=True); return
        if not _require_dir(src, "Pasta unpack", boot_status):
            return
        if not _require_tools("magiskboot", boot_status):
            return
        def done(r):
            boot_status.value = f"Status: reempacotado → {r.get('output', out)}"
            app.toast("Boot reempacotado.")
            app.page.update()
        app.run_bg("Reempacotar boot", lambda: s.boot.repack(src, out), on_done=done)

    def boot_patch_action(_):
        unpack = (boot_unpack_dir.value or "").strip()
        if not unpack:
            app.toast("Informe a pasta unpack.", error=True); return
        if not _require_dir(unpack, "Pasta unpack", boot_status):
            return
        def work():
            fstabs = s.boot.find_fstab_files(unpack)
            if not fstabs:
                raise RuntimeError("Nenhum fstab encontrado na pasta unpack.")
            return [s.boot.patch_fstab_remove_verity(path) for path in fstabs]
        def done(results):
            boot_status.value = f"Status: AVB/dm-verity removido de {len(results)} fstab(s)."
            boot_result.value = "\n".join(
                f"{item.get('file')}: {item.get('changed_lines')} linha(s)" for item in results
            )
            app.toast("Patch de fstab concluído.")
            app.page.update()
            refresh_fstab_list()
        def failed(err):
            boot_status.value = f"Status: {err}"
            app.toast(str(err), error=True)
            app.page.update()
        app.run_bg("Patch fstab", work, on_done=done, on_error=failed)

    boot_card = _card("Operações de boot", Icons.RESTART_ALT_ROUNDED, ft.Column([
        ft.Row([
            boot_image,
            browse_button(boot_image, "file", "Selecionar imagem do boot"),
            boot_unpack_dir,
            browse_button(boot_unpack_dir, "dir", "Selecionar pasta unpack"),
            boot_output,
            browse_button(boot_output, "save", "Salvar imagem do boot", "new-boot.img", "img"),
        ], spacing=8),
        ft.Row([
            ft.FilledButton("Desempacotar", icon=Icons.UNARCHIVE_ROUNDED, on_click=boot_unpack_action),
            ft.FilledTonalButton("Reempacotar", icon=Icons.ARCHIVE_ROUNDED, on_click=boot_repack_action),
            ft.OutlinedButton("Remover AVB/dm-verity (fstab)", icon=Icons.HEALING_ROUNDED, on_click=boot_patch_action),
        ], spacing=8, wrap=True),
        boot_status,
    ], spacing=8))

    fstab_card = _card("fstab", Icons.DESCRIPTION_ROUNDED, ft.Column([
        ft.Container(
            content=fstab_list,
            height=110,
            border=ft.Border.all(1, T.BORDER),
            border_radius=T.RADIUS_SM,
            bgcolor="#11181B",
        ),
        full_row(ft.OutlinedButton("Atualizar", icon=Icons.SEARCH_ROUNDED, expand=True, on_click=refresh_fstab_list)),
        boot_result,
    ], spacing=8), subtitle="Remove AVB/dm-verity de todos os fstab encontrados")

    boot_page = ft.Container(
        padding=ft.Padding.only(top=10),
        content=ft.Column([boot_card, fstab_card], spacing=12),
    )

    # ================= AVB2 / vbmeta =================
    avb_image = path_field("Imagem AVB (.img)", work_path("boot.img"), expand=2)
    avb_partition = path_field("Partição", "boot", expand=False, width=110)
    avb_rollback = path_field("Rollback", "0", expand=False, width=96)

    avb_key = ft.Dropdown(
        label="Chave",
        dense=True,
        expand=True,
        value="",
        options=[dropdown_option("", "(testkey padrão)")],
        border_color=T.BORDER,
        focused_border_color=T.ACCENT,
    )
    try:
        keys = s.avb.available_keys()
    except Exception:
        keys = []
    avb_key.options = [dropdown_option("", "(testkey padrão)")] + [
        dropdown_option(str(k), k.name) for k in keys
    ]
    avb_key.value = ""

    flag_verification = ft.Checkbox(label="flag1 · verificação", value=True)
    flag_hashtree = ft.Checkbox(label="flag2 · hashtree", value=False)
    avb_out = path_field("Saída vbmeta (.img)", out_path("vbmeta.img"))
    avb_result = ft.TextField(
        label="Resultado",
        multiline=True, min_lines=3, max_lines=7, dense=True,
        read_only=True, border_color=T.BORDER,
    )
    avb_gauge_state = ft.Text("--", size=12, weight=ft.FontWeight.W_700, color=T.MUTED)
    avb_gauge_detail = ft.Text("", size=12, color=T.MUTED, selectable=True)
    gauge_dot = ft.Icon(Icons.CHECK_CIRCLE_ROUNDED, size=14, color=T.MUTED)

    def avb_key_path() -> Path | None:
        return Path(avb_key.value) if avb_key.value else None

    def update_avb_gauge(_=None):
        try:
            tool_ok = bool(s.binaries.resolve("avbtool").exists)
        except Exception:
            tool_ok = False
        flags = avb_flags(bool(flag_verification.value), bool(flag_hashtree.value))
        algo = s.avb.algorithm_for_key(avb_key_path())
        avb_gauge_state.value = "OK" if tool_ok else "--"
        avb_gauge_state.color = T.SUCCESS if tool_ok else T.MUTED
        gauge_dot.color = T.SUCCESS if tool_ok else T.MUTED
        gauge_dot.name = Icons.CHECK_CIRCLE_ROUNDED if tool_ok else Icons.ERROR_ROUNDED
        avb_gauge_detail.value = f"{algo} // FLAGS={flags}"
        try:
            app.page.update()
        except Exception:
            pass

    avb_key.on_select = update_avb_gauge
    flag_verification.on_change = update_avb_gauge
    flag_hashtree.on_change = update_avb_gauge

    def avb_target_image() -> str:
        return (avb_image.value or "").strip() or (boot_image.value or "").strip()

    def avb_kwargs():
        key = avb_key_path()
        try:
            rollback = int((avb_rollback.value or "0").strip() or 0)
        except ValueError:
            app.toast("Rollback inválido.", error=True)
            return None
        return {
            "key": key,
            "algorithm": s.avb.algorithm_for_key(key),
            "rollback_index": rollback,
            "disable_verification": bool(flag_verification.value),
            "disable_hashtree": bool(flag_hashtree.value),
        }

    def avb_info_action(_):
        image = avb_target_image()
        if not image:
            app.toast("Informe a imagem AVB.", error=True); return
        if not _require_file(image, "Imagem AVB", avb_result):
            return
        if not _require_tools("avbtool", avb_result):
            return
        def done(result):
            lines = [f"{k}: {v}" for k, v in (result.get("fields") or {}).items()]
            if result.get("descriptors"):
                lines.append("")
                lines.append("Descriptors:")
                lines.extend(f"  {d}" for d in result["descriptors"])
            avb_result.value = "\n".join(lines) or str(result.get("raw", ""))
            app.toast("Informações AVB carregadas.")
            app.page.update()
        def failed(err):
            avb_result.value = str(err)
            app.page.update()
        app.run_bg("AVB info", lambda: s.avb.info_image(image), on_done=done, on_error=failed)

    def avb_make_action(_):
        output = (avb_out.value or "").strip()
        if not output:
            app.toast("Informe a saída do vbmeta.", error=True); return
        kwargs = avb_kwargs()
        if kwargs is None:
            return
        if not _require_tools("avbtool", avb_result):
            return
        image = avb_target_image()
        if image and not _require_file(image, "Imagem AVB", avb_result):
            return
        descriptors = [image] if image else []
        def done(result):
            avb_result.value = f"{result.get('output', output)}\nflags={result.get('flags')}"
            app.toast("vbmeta.img gerado.")
            app.page.update()
        app.run_bg(
            "Gerar vbmeta",
            lambda: s.avb.make_vbmeta(output, descriptor_images=descriptors, **kwargs),
            on_done=done,
        )

    def avb_footer_action(hashtree: bool):
        def _run(_):
            image = avb_target_image()
            partition = (avb_partition.value or "").strip()
            if not image or not partition:
                app.toast("Informe a imagem e o nome da partição.", error=True); return
            if not _require_file(image, "Imagem AVB", avb_result):
                return
            if not _require_tools("avbtool", avb_result):
                return
            kwargs = avb_kwargs()
            if kwargs is None:
                return
            fn = s.avb.add_hashtree_footer if hashtree else s.avb.add_hash_footer
            label = "Hashtree footer" if hashtree else "Hash footer"
            def done(result):
                avb_result.value = str(result.get("image", image))
                app.toast(f"{label} aplicado.")
                app.page.update()
            app.run_bg(label, lambda: fn(image, partition, **kwargs), on_done=done)
        return _run

    avb_gauge = ft.Container(
        bgcolor=T.SURFACE_2,
        border=ft.Border.all(1, T.BORDER),
        border_radius=T.RADIUS_SM,
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
        content=ft.Row([
            ft.Text("AVB2 STATUS", size=11, weight=ft.FontWeight.W_700, color="#C084FC"),
            gauge_dot,
            avb_gauge_state,
            avb_gauge_detail,
        ], spacing=8, wrap=True),
    )

    avb_card = _card("AVB2 / vbmeta", Icons.VERIFIED_USER_ROUNDED, ft.Column([
        ft.Row([
            avb_image,
            browse_button(avb_image, "file", "Selecionar imagem AVB"),
            avb_partition,
            avb_key,
            avb_rollback,
        ], spacing=8),
        ft.Row([flag_verification, flag_hashtree], spacing=16, wrap=True),
        ft.Row([
            avb_out,
            browse_button(avb_out, "save", "Salvar vbmeta", "vbmeta.img", "img"),
        ], spacing=8),
        ft.Row([
            ft.OutlinedButton("Info", icon=Icons.SEARCH_ROUNDED, on_click=avb_info_action),
            ft.FilledButton("Gerar vbmeta.img", icon=Icons.KEY_ROUNDED, on_click=avb_make_action),
            ft.FilledTonalButton("# Hash footer", on_click=avb_footer_action(False)),
            ft.FilledTonalButton("Hashtree footer", icon=Icons.ACCOUNT_TREE_ROUNDED, on_click=avb_footer_action(True)),
        ], spacing=8, wrap=True),
        avb_gauge,
        avb_result,
        ft.Text("Os footers modificam a imagem no lugar — faça backup. vbmeta com as duas flags = 3.", size=11, color=T.MUTED),
    ], spacing=8))

    avb_page = ft.Container(padding=ft.Padding.only(top=10), content=avb_card)

    update_avb_gauge()
    refresh_fstab_list()

    return ft.Column([
        ft.Text("Compilar", size=22, weight=ft.FontWeight.W_800, color=T.TEXT),
        ft.Text("Gere ZIP/TAR/imagens, boot e AVB — sem congelar a interface.", size=12, color=T.MUTED),
        tabs_control([
            ("Build", build_page),
            ("Boot", boot_page),
            ("AVB", avb_page),
        ], selected_index=0),
    ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
