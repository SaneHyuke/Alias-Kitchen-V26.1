from __future__ import annotations

import os
import sys

# Garante que o diretório do app esteja no path (execução direta)
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.config import ensure_app_dirs


def main():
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
