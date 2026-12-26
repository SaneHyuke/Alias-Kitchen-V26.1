from __future__ import annotations
import flet as ft

Icons = getattr(ft, "Icons", None) or getattr(ft, "icons", None)
Colors = getattr(ft, "Colors", None) or getattr(ft, "colors", None)

_ACCENT = "#7BE3B0"
_MUTED = "#9AA9AE"
_BORDER = "#2C3A40"


def dropdown_option(value: str, text: str | None = None):
    # Flet 1.x: DropdownOption(key=..., text=...)
    # Flet 0.x: dropdown.Option(value)
    if hasattr(ft, "DropdownOption"):
        try:
            return ft.DropdownOption(key=value, text=text or value)
        except TypeError:
            pass
    try:
        return ft.DropdownOption(value)
    except Exception:
        pass
    try:
        return ft.dropdown.Option(value)
    except Exception:
        return ft.DropdownOption(key=value, text=text or value)


def tabs_control(tab_items: list[tuple[str, ft.Control]], selected_index: int = 0, expand: bool = True):
    """Abas próprias (botões + conteúdo trocado por clique).

    O TabBarView do Flet 1.x colapsa quando fica dentro de uma Column com
    scroll (altura ilimitada): os rótulos aparecem, mas o conteúdo fica em
    branco. Este seletor simples funciona em qualquer layout, inclusive com
    abas dentro de abas.
    """
    if not tab_items:
        return ft.Container()

    pages = [content for _, content in tab_items]
    current = max(0, min(selected_index, len(pages) - 1))
    content_holder = ft.Container(content=pages[current])

    tab_boxes: list[ft.Container] = []
    tab_labels: list[ft.Text] = []

    def select(idx: int):
        nonlocal current
        current = idx
        for i, (box, label) in enumerate(zip(tab_boxes, tab_labels)):
            selected = i == idx
            box.border = ft.Border.only(
                bottom=ft.BorderSide(2, _ACCENT if selected else "#00000000")
            )
            label.color = _ACCENT if selected else _MUTED
            label.weight = ft.FontWeight.W_700 if selected else ft.FontWeight.W_400
            try:
                box.update()
            except Exception:
                pass
        content_holder.content = pages[idx]
        try:
            content_holder.update()
        except Exception:
            pass

    for i, (label, _) in enumerate(tab_items):
        selected = i == current
        text = ft.Text(
            label,
            size=13,
            color=_ACCENT if selected else _MUTED,
            weight=ft.FontWeight.W_700 if selected else ft.FontWeight.W_400,
        )
        box = ft.Container(
            data=i,
            ink=True,
            padding=ft.Padding.symmetric(horizontal=4, vertical=8),
            border=ft.Border.only(
                bottom=ft.BorderSide(2, _ACCENT if selected else "#00000000")
            ),
            on_click=lambda e, idx=i: select(idx),
            content=text,
        )
        tab_boxes.append(box)
        tab_labels.append(text)

    header = ft.Container(
        border=ft.Border.only(bottom=ft.BorderSide(1, _BORDER)),
        content=ft.Row(tab_boxes, spacing=18),
    )
    return ft.Column([header, content_holder], spacing=0)
