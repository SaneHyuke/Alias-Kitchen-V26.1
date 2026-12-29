#!/usr/bin/env python3
"""Baixa/instala os binários de uma plataforma a partir de binaries/manifest.json.

Uso:
    python3 scripts/fetch_binaries.py                      # plataforma atual
    python3 scripts/fetch_binaries.py --platform android_arm64
    python3 scripts/fetch_binaries.py --only avbtool,magiskboot
    python3 scripts/fetch_binaries.py --force              # rebaixa mesmo se existir
    python3 scripts/fetch_binaries.py --check              # só status (exit 1 se faltar algo)
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Allow running as `python3 scripts/fetch_binaries.py` from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.binary_manager import PLATFORMS, BinaryManager
from core.config import ensure_app_dirs


def _finish(manager: BinaryManager) -> None:
    """Complementos sem URL: shim signapk + symlinks para ferramentas do sistema."""
    shim = manager.install_signapk_shim()
    if shim is not None:
        print(f"installed (shim): {shim}")
    for link in manager.link_system_tools():
        print(f"linked (system): {link}")


def _missing_required(manager: BinaryManager, only: list[str] | None = None) -> list[str]:
    """Ferramentas com URL no manifesto que NÃO estão empacotadas em binaries/.

    ``install_from_manifest`` engole exceções de download (log.error e segue),
    então sem esta checagem o CI empacota pacotes incompletos em silêncio —
    foi o que aconteceu quando o upstream MIO-KITCHEN-SOURCE foi apagado
    (release saiu com 19/24 em vez de falhar). Cópia de sistema não conta:
    é exatamente o symlink errado que o pacote não deve conter.
    """
    missing: list[str] = []
    for status in manager.status_all():
        if only is not None and status.name not in only:
            continue
        if not manager.download_available(status.name):
            continue
        if not (status.exists and status.source == "bundled"):
            missing.append(status.name)
    return missing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download MALUMA-KITCHEN-ICECREAM external binaries from binaries/manifest.json")
    parser.add_argument("--platform", choices=list(PLATFORMS), default=None,
                        help="plataforma alvo (padrão: plataforma atual)")
    parser.add_argument("--only", default=None,
                        help="lista separada por vírgulas de ferramentas para baixar")
    parser.add_argument("--force", action="store_true", help="rebaixa ferramentas já presentes")
    parser.add_argument("--check", action="store_true", help="apenas mostra o status e sai (exit 1 se faltar ferramenta)")
    parser.add_argument("--strict", action="store_true",
                        help="exige SHA-256 em toda spec com URL; rejeita downloads sem checksum (salvo require_checksum=false)")
    args = parser.parse_args(argv)

    ensure_app_dirs()
    manager = BinaryManager(platform_key=args.platform)
    manifest = manager.manifest_path()
    if not manifest.exists():
        print(f"manifest não encontrado: {manifest}", file=sys.stderr)
        return 1

    print(f"Platform: {manager.platform_key}")
    print(f"Manifest: {manifest}")

    if not args.check:
        only = [s.strip() for s in args.only.split(",") if s.strip()] if args.only else None

        def _progress(name, done, total):
            print(
                f"  {name}: {done // (1024 * 1024)}" + (f"/{total // (1024 * 1024)} MB" if total else " MB"),
                end="\r", flush=True,
            )

        installed = manager.install_from_manifest(
            manifest, only=only, force=args.force, strict_checksum=args.strict,
            on_progress=_progress,
        )
        print()
        for path in installed:
            print(f"installed: {path}")

        # Downloads podem falhar sem derrubar o script (a exceção é engolida
        # em install_from_manifest): repetir as que faltaram e, se ainda assim
        # algo com URL não estiver empacotado, abortar — build incompleto é
        # pior que build quebrado.
        missing = _missing_required(manager, only)
        for wave in range(1, 4):
            if not missing:
                break
            print(f"\nfaltando ({', '.join(missing)}) — tentativa {wave}/3…", file=sys.stderr)
            time.sleep(5 * wave)
            manager.install_from_manifest(
                manifest, only=missing, force=args.force, strict_checksum=args.strict,
                on_progress=_progress,
            )
            print()
            missing = _missing_required(manager, only)
        if missing:
            print(
                f"ERRO: download(s) incompleto(s) — {', '.join(missing)}",
                file=sys.stderr,
            )
            return 1

        _finish(manager)

    print("\nStatus:")
    ok = 0
    for status in manager.status_all():
        mark = "OK" if status.exists else "--"
        if status.exists:
            ok += 1
        extra = ""
        if not status.exists and manager.download_available(status.name):
            extra = " (download disponível)"
        print(f"  [{mark}] {status.name:20s} {status.source:8s} {status.path}{extra}")
    total = len(manager.status_all())
    print(f"\n{ok}/{total} tools available")
    if args.check and ok < total:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
