from __future__ import annotations

from pathlib import Path
import flet as ft
from ui_flet import theme as T
from ui_flet.compat import dropdown_option, tabs_control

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

    # ---------- Debloat ----------
    sys_root = ft.TextField(label="Raiz do sistema (ex: workspace/system)", dense=True, expand=True,
                            value=str(proj / "workspace" / "system") if proj else "", border_color=T.BORDER)
    pkgs_field = ft.TextField(label="Pacotes (um por linha)", multiline=True, min_lines=4, max_lines=8, dense=True, border_color=T.BORDER)
    scan_out = ft.Text("Nenhum scan.", size=12, color=T.MUTED, selectable=True)
    category_dd = ft.Dropdown(label="Categoria", dense=True, expand=True, options=[], border_color=T.BORDER)

    def load_categories(_=None):
        try:
            cats = s.debloater.categories()
            category_dd.options = [dropdown_option(c) for c in cats]
            if cats and not category_dd.value:
                category_dd.value = cats[0]
            scan_out.value = f"{len(cats)} categoria(s) de debloat disponíveis."
            app.page.update()
        except Exception as e:
            scan_out.value = f"Erro ao carregar categorias: {e}"
            app.page.update()

    def add_category_packages(_):
        cat = category_dd.value
        if not cat:
            app.toast("Selecione uma categoria.", error=True); return
        try:
            entries = s.debloater.entries(cat)
            existing = [x.strip() for x in (pkgs_field.value or "").splitlines() if x.strip()]
            merged = list(dict.fromkeys(existing + list(entries)))
            pkgs_field.value = "\n".join(merged)
            scan_out.value = f"{len(entries)} pacote(s) adicionados da categoria '{cat}'."
            app.page.update()
        except Exception as e:
            app.toast(str(e), error=True)

    def scan_debloat(_):
        root = (sys_root.value or "").strip()
        if not root:
            app.toast("Informe a raiz do sistema.", error=True); return
        def work():
            items = s.debloater.scan_installed(root)
            return items
        def done(items):
            lines = []
            for it in items[:200]:
                name = it.get("package") or it.get("name") or "?"
                cat = it.get("category", "")
                lines.append(f"{name}" + (f"  [{cat}]" if cat else ""))
            scan_out.value = f"{len(items)} pacote(s) encontrados.\n" + "\n".join(lines[:120])
            app.page.update()
        app.run_bg("Scan debloat", work, on_done=done)

    def remove_debloat(_):
        root = (sys_root.value or "").strip()
        pkgs = [x.strip() for x in (pkgs_field.value or "").splitlines() if x.strip()]
        if not root or not pkgs:
            app.toast("Informe raiz e pacotes.", error=True); return
        def yes():
            def work():
                backup = str((proj / "backup" / "debloat") if proj else Path(root).parent / "debloat_backup")
                return s.debloater.remove_packages(root, pkgs, backup)
            def done(r):
                app.toast(f"Remoção concluída. Removidos: {len(r.get('removed', []))}")
                scan_out.value = str(r)
                app.page.update()
            app.run_bg("Remover pacotes", work, on_done=done)
        app.confirm("Remover pacotes", f"Remover {len(pkgs)} pacote(s)? Backup será criado.", yes)

    def restore_backup(_):
        root = (sys_root.value or "").strip()
        if not root:
            app.toast("Informe a raiz do sistema.", error=True); return
        backup = Path(root).parent / "debloat_backup"
        if not backup.exists():
            app.toast("Backup de debloat não encontrado.", error=True); return
        def yes():
            def work():
                import shutil
                count = sum(1 for p in backup.rglob("*") if p.is_file())
                shutil.copytree(backup, root, dirs_exist_ok=True)
                return count
            def done(count):
                app.toast(f"Backup restaurado ({count} arquivo(s)).")
                scan_out.value = f"Backup restaurado: {count} arquivo(s)."
                app.page.update()
            app.run_bg("Restaurar backup", work, on_done=done)
        app.confirm("Restaurar backup", f"Restaurar backup de '{backup}' para '{root}'?", yes)

    debloat_card = _card("Debloat", Icons.DELETE_SWEEP_ROUNDED, ft.Column([
        ft.Row([sys_root], spacing=8),
        ft.Row([category_dd, ft.OutlinedButton("Carregar categorias", on_click=load_categories), ft.OutlinedButton("Adicionar categoria", on_click=add_category_packages)], spacing=8, wrap=True),
        ft.Row([
            ft.OutlinedButton("Escanear", icon=Icons.SEARCH_ROUNDED, on_click=scan_debloat),
            ft.FilledButton("Remover selecionados", icon=Icons.DELETE_ROUNDED, on_click=remove_debloat),
            ft.TextButton("Restaurar backup", on_click=restore_backup),
        ], spacing=8, wrap=True),
        pkgs_field,
        scan_out,
    ], spacing=8))

    try:
        load_categories()
    except Exception:
        pass

    # ---------- CSC ----------
    csc_path = ft.TextField(label="Arquivo cscfeature.xml / decoded", dense=True, expand=True,
                            value=str(proj / "workspace") if proj else "", border_color=T.BORDER)
    csc_preset = ft.Dropdown(label="Preset", dense=True, expand=True, options=[], border_color=T.BORDER)
    csc_out = ft.Text("Nenhuma ação CSC.", size=12, color=T.MUTED, selectable=True)

    def load_presets(_=None):
        try:
            presets = s.samsung_csc.list_presets()
            csc_preset.options = [dropdown_option(k) for k in presets.keys()]
            if presets and not csc_preset.value:
                csc_preset.value = list(presets.keys())[0]
            csc_out.value = f"{len(presets)} preset(s) disponíveis."
        except Exception as e:
            csc_out.value = f"Erro ao carregar presets: {e}"
        app.page.update()

    def apply_preset(_):
        path = (csc_path.value or "").strip()
        preset = csc_preset.value
        if not path or not preset:
            app.toast("Informe o arquivo CSC e o preset.", error=True); return
        def work():
            return s.samsung_csc.apply_preset(path, preset, True)
        def done(r):
            csc_out.value = f"Preset aplicado: {preset}\n{r}"
            app.toast("Preset CSC aplicado.")
            app.page.update()
        app.run_bg("Aplicar preset CSC", work, on_done=done)

    csc_card = _card("Samsung CSC", Icons.SETTINGS_SUGGEST_ROUNDED, ft.Column([
        ft.Row([csc_path], spacing=8),
        ft.Row([csc_preset, ft.OutlinedButton("Carregar presets", on_click=load_presets)], spacing=8),
        ft.Row([ft.FilledButton("Aplicar preset", icon=Icons.CHECK_ROUNDED, on_click=apply_preset)], spacing=8),
        csc_out,
    ], spacing=8))
    try:
        load_presets()
    except Exception:
        pass

    # ---------- Props ----------
    prop_path = ft.TextField(label="Arquivo build.prop", dense=True, expand=True,
                             value=str(proj / "workspace" / "system" / "build.prop") if proj else "", border_color=T.BORDER)
    prop_key = ft.TextField(label="Chave (ex: ro.product.model)", dense=True, expand=True, border_color=T.BORDER)
    prop_value = ft.TextField(label="Valor", dense=True, expand=True, border_color=T.BORDER)
    prop_out = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def load_prop(_):
        path = (prop_path.value or "").strip()
        if not path or not Path(path).exists():
            app.toast("build.prop não encontrado.", error=True); return
        try:
            text = Path(path).read_text(errors="ignore")
            lines = [l for l in text.splitlines() if l.strip() and not l.strip().startswith('#')][:60]
            prop_out.value = "Prévia:\n" + "\n".join(lines)
            app.page.update()
        except Exception as e:
            app.toast(str(e), error=True)

    def save_prop(_):
        path = (prop_path.value or "").strip()
        key = (prop_key.value or "").strip()
        val = prop_value.value or ""
        if not path or not key:
            app.toast("Informe arquivo e chave.", error=True); return
        def work():
            pth = Path(path)
            pth.parent.mkdir(parents=True, exist_ok=True)
            lines = pth.read_text(errors="ignore").splitlines() if pth.exists() else []
            found = False
            new_lines = []
            for line in lines:
                if line.startswith(key + "="):
                    new_lines.append(f"{key}={val}")
                    found = True
                else:
                    new_lines.append(line)
            if not found:
                new_lines.append(f"{key}={val}")
            pth.write_text("\n".join(new_lines) + "\n")
            return pth
        def done(_r):
            app.toast("Propriedade salva.")
            load_prop(None)
        app.run_bg("Salvar prop", work, on_done=done)

    props_card = _card("build.prop", Icons.TUNE_ROUNDED, ft.Column([
        prop_path,
        ft.Row([prop_key, prop_value], spacing=8),
        ft.Row([
            ft.OutlinedButton("Carregar", icon=Icons.VISIBILITY_ROUNDED, on_click=load_prop),
            ft.FilledButton("Salvar/Aplicar", icon=Icons.SAVE_ROUNDED, on_click=save_prop),
        ], spacing=8),
        prop_out,
    ], spacing=8))

    # ---------- Patcher ----------
    apk_in = ft.TextField(label="APK/JAR entrada", dense=True, expand=True, value=str(proj / "workspace") if proj else "", border_color=T.BORDER)
    apk_out = ft.TextField(label="Saída", dense=True, expand=True, value=str(proj / "output") if proj else "", border_color=T.BORDER)
    patch_out = ft.Text("", size=12, color=T.MUTED, selectable=True)

    def do_zipalign(_):
        src = (apk_in.value or "").strip(); dst = (apk_out.value or "").strip()
        if not src or not dst:
            app.toast("Informe entrada e saída.", error=True); return
        def work():
            # se dst for pasta, cria nome
            d = Path(dst)
            if d.is_dir() or str(dst).endswith(("/", "\\")):
                d.mkdir(parents=True, exist_ok=True)
                d = d / (Path(src).stem + "-zipaligned.apk")
            return s.patching.zipalign(src, d)
        def done(r): patch_out.value = str(r); app.toast("Zipalign concluído."); app.page.update()
        app.run_bg("Zipalign", work, on_done=done)

    def do_sign(_):
        src = (apk_in.value or "").strip(); dst = (apk_out.value or "").strip()
        if not src or not dst:
            app.toast("Informe entrada e saída.", error=True); return
        def work():
            d = Path(dst)
            if d.is_dir() or str(dst).endswith(("/", "\\")):
                d.mkdir(parents=True, exist_ok=True)
                d = d / (Path(src).stem + "-signed.apk")
            return s.patching.sign_apk(src, d)
        def done(r): patch_out.value = str(r); app.toast("Assinatura concluída."); app.page.update()
        app.run_bg("Assinar APK", work, on_done=done)

    def do_patch_services(_):
        src = (apk_in.value or "").strip()
        if not src:
            app.toast("Informe o services.jar.", error=True); return
        workdir = str(proj / "workspace" / "_patch_services") if proj else str(Path(src).parent / "_patch_services")
        def work():
            return s.patching.patch_services_jar(src, workdir)
        def done(r): patch_out.value = str(r); app.toast("Patch de services.jar concluído."); app.page.update()
        app.run_bg("Patch services.jar", work, on_done=done)

    patcher_card = _card("APK/JAR Patcher", Icons.BUILD_ROUNDED, ft.Column([
        apk_in,
        apk_out,
        ft.Row([
            ft.OutlinedButton("Zipalign", on_click=do_zipalign),
            ft.OutlinedButton("Assinar APK", on_click=do_sign),
            ft.FilledButton("Patch services.jar", on_click=do_patch_services),
        ], spacing=8, wrap=True),
        patch_out,
    ], spacing=8))

    return ft.Column([
        ft.Text("Modificar", size=22, weight=ft.FontWeight.W_800, color=T.TEXT),
        ft.Text("Debloat, CSC, propriedades e patching — com execução em segundo plano.", size=12, color=T.MUTED),
        tabs_control([
            ("Debloat", ft.Container(debloat_card, padding=ft.Padding.only(top=10))),
            ("CSC", ft.Container(csc_card, padding=ft.Padding.only(top=10))),
            ("build.prop", ft.Container(props_card, padding=ft.Padding.only(top=10))),
            ("Patcher", ft.Container(patcher_card, padding=ft.Padding.only(top=10))),
        ], selected_index=0),
    ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
