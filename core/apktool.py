"""Instalação local e execução do Apktool para projetos APK."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .binary_manager import BinaryManager

APKTOOL_VERSION = "3.1.2"
SUPPORTED_VERSIONS = (APKTOOL_VERSION, "3.1.0")


def _java() -> str:
    java = shutil.which("java")
    if not java:
        raise RuntimeError("Java não encontrado. Instale um JRE e disponibilize java no PATH.")
    return java


def _version(jar: Path) -> str:
    result = subprocess.run(
        [_java(), "-jar", str(jar), "--version"],
        capture_output=True, text=True, timeout=30, check=False,
    )
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Falha ao executar o JAR.").strip())
    return result.stdout.strip()


def install_apktool(source: str | Path, binaries: BinaryManager) -> Path:
    """Valida o JAR escolhido e o instala na pasta de binários da plataforma."""
    source = Path(source).expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".jar":
        raise ValueError("Selecione um arquivo JAR válido.")
    binaries.bin_dir.mkdir(parents=True, exist_ok=True)
    # Valida uma cópia temporária antes de substituir a instalação existente.
    with tempfile.TemporaryDirectory(dir=binaries.bin_dir) as tmp:
        candidate = Path(tmp) / "apktool.jar"
        shutil.copyfile(source, candidate)
        version = _version(candidate)
        if version not in SUPPORTED_VERSIONS:
            raise ValueError(f"Versão incompatível: {version!r}. Suportadas: {', '.join(SUPPORTED_VERSIONS)}.")
        dest = binaries.bin_dir / binaries.tool_filename("apktool")
        os.replace(candidate, dest)
    return dest


def run_apktool(operation: str, source: str | Path, output: str | Path,
                binaries: BinaryManager) -> str:
    """Decodifica ou compila sem sobrescrever um destino existente."""
    status = binaries.resolve("apktool")
    if not status.exists or not status.path:
        raise RuntimeError("Instale o JAR do Apktool antes de continuar.")
    version = _version(status.path)
    if version not in SUPPORTED_VERSIONS:
        raise RuntimeError(f"Apktool incompatível: {version!r}. Suportadas: {', '.join(SUPPORTED_VERSIONS)}.")
    src = Path(source).expanduser().resolve()
    dest = Path(output).expanduser().resolve()
    if not str(source).strip() or not str(output).strip():
        raise ValueError("Informe a origem e o destino.")
    if dest.exists():
        raise ValueError("O destino já existe. Escolha um novo caminho.")
    if operation == "decode":
        if not src.is_file() or src.suffix.lower() != ".apk":
            raise ValueError("A origem deve ser um APK existente.")
        command = ["d", str(src), "-o", str(dest)]
    elif operation == "build":
        if not src.is_dir() or not (src / "apktool.yml").is_file():
            raise ValueError("A pasta de origem deve conter apktool.yml.")
        if dest.suffix.lower() != ".apk":
            raise ValueError("O destino da compilação deve ter extensão .apk.")
        command = ["b", str(src), "-o", str(dest)]
    else:
        raise ValueError("Operação desconhecida.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [_java(), "-jar", str(status.path), *command],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False,
    )
    if result.returncode:
        raise RuntimeError(result.stdout.strip() or f"Apktool terminou com código {result.returncode}.")
    return result.stdout.strip() or f"Concluído: {dest}"
