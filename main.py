from __future__ import annotations

import os
import sys

# Garante que o diretório do app esteja no path (execução direta)
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.config import ensure_app_dirs


def _prepare_frozen_runtime():
    """Executável congelado (PyInstaller): garante o runtime do Flet.

    O Flet 1.x abre a janela desktop pelo pacote ``flet_desktop``. Sem ele
    embutido, o Flet tenta rodar ``pip install flet-desktop`` em tempo de
    execução — impossível dentro de um binário congelado — e o app fecha
    com ``ModuleNotFoundError``.
    """
    if not getattr(sys, "frozen", False):
        return
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass and meipass not in sys.path:
        sys.path.append(meipass)
    try:
        import flet_desktop  # noqa: F401
    except ImportError as exc:
        print(
            "Alias Kitchen: o runtime 'flet-desktop' não foi embutido no executável.\n"
            "Baixe uma build atualizada na release ou execute a partir do código:\n"
            "  .venv/bin/python main.py\n",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    # O PyInstaller coleta libstdc++.so.6 como dependência do 7z empacotado, e
    # o bootloader põe o diretório do app no LD_LIBRARY_PATH. O cliente Flet
    # (subprocesso) herda esse caminho e carrega a cópia ANTIGA em vez da do
    # sistema — em distros novos o Mesa/EGL pede GLIBCXX mais recente, falha e
    # a janela não abre ("No provider of eglGetPlatformDisplayEXT"). Remover a
    # cópia sombra: subprocessos (cliente Flet, 7z, ferramentas) usam a lib do
    # sistema, que é sempre a correta para portabilidade.
    if sys.platform.startswith("linux") and meipass:
        shadow = os.path.join(meipass, "libstdc++.so.6")
        try:
            os.unlink(shadow)
        except OSError:
            pass  # já ausente ou instalação sem permissão de escrita


def main():
    _prepare_frozen_runtime()
    ensure_app_dirs()

    try:
        import flet as ft
    except ModuleNotFoundError as exc:
        print(
            "Alias Kitchen: o módulo 'flet' não foi encontrado neste Python.\n\n"
            "Instale as dependências:\n"
            "  python3 -m venv .venv\n"
            "  .venv/bin/pip install -r requirements.txt\n\n"
            "Depois execute:\n"
            "  .venv/bin/python main.py\n",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    from ui_flet.app import AliasApp
    from ui_flet.views import (
        project_view,
        workspace_view,
        modify_view,
        compile_view,
        tools_view,
        settings_view,
        about_view,
    )

    def app_main(page: ft.Page):
        app = AliasApp(page)
        app.register_views({
            "project": lambda: project_view.build(app),
            "workspace": lambda: workspace_view.build(app),
            "modify": lambda: modify_view.build(app),
            "compile": lambda: compile_view.build(app),
            "tools": lambda: tools_view.build(app),
            "settings": lambda: settings_view.build(app),
            "about": lambda: about_view.build(app),
        })
        app.show("project")

    # Compat com versões diferentes do Flet
    target = app_main
    if hasattr(ft, "app"):
        ft.app(target=target)
    elif hasattr(ft, "run"):
        ft.run(target)
    else:
        # fallback muito antigo
        ft.app(target=target)


if __name__ == "__main__":
    main()
