<p align="center">
  <img src="assets/icons/alias-kitchen.png" alt="Alias Kitchen" width="160">
</p>

<h1 align="center">Alias Kitchen</h1>

Interface **Flet** compacta, bonita e fluida para cozinha de ROMs Android — as mesmas funções principais do Maluma Kitchen, com execução em segundo plano (sem travar a interface).

**Versão atual: V26.1** · Mantainer: **SaneHyuke**

## Funções

- **Projeto** — criar/limpar/excluir projetos, importar e extrair ROM
- **Workspace** — partições, `super.img` (inspecionar/extrair/repack) e explorador
- **Modificar** — debloat (+ categorias/backup), CSC Samsung, `build.prop`, patcher APK/JAR
- **Compilar** — ZIP flashável, TAR Odin, imagem de partição, boot (unpack/repack/patch fstab), AVB/vbmeta
- **Ferramentas** — device tree (AOSP/TWRP/blobs), scripts e plugins
- **Configurações** — binários (verificar/baixar um ou todos), idioma e ambiente
- **Sobre** — informações da versão

## Como executar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

Plataformas: Linux x64 · Windows x64 · Android ARM64 (core).

## Baixar os módulos/binários

As ferramentas externas (avbtool, magiskboot, mkfs.erofs etc.) são baixadas
pelo manifesto `binaries/manifest.json` — dentro do app em
**Configurações → Binários → Baixar todos os módulos**, ou pela linha de comando:

```bash
.venv/bin/python scripts/fetch_binaries.py            # plataforma atual
.venv/bin/python scripts/fetch_binaries.py --only avbtool,magiskboot
.venv/bin/python scripts/fetch_binaries.py --check    # só status
```

Os binários baixados não são versionados (ver `.gitignore`); eles vêm
embutidos nos pacotes gerados pelos **Workflows/Releases** do GitHub.

## Releases (GitHub Actions)

Workflows em `.github/workflows/` (build portável Windows/Linux/macOS,
`.deb` Linux, CI e release):

- **Manual:** Actions → **Release** → *Run workflow* com a tag (ex.: `v26.1`)
- **Automática:** push de tag `v*` dispara o **Build Portable**, que publica a Release

Artefatos: `ALIAS-KITCHEN-windows-x64-portable.zip`, `.deb`,
`ALIAS-KITCHEN-linux-x64-portable.tar.gz`, executável `ALIAS-KITCHEN-linux-x64`.

## Estrutura

- `main.py` — entrada do app (Flet)
- `ui_flet/` — interface (app, views, compat Flet 1.x)
- `core/` — motor (extração, partições, super, boot, AVB, patching, builder...)
- `scripts/` — `fetch_binaries.py`, pacote `.deb`, instalador Linux
- `binaries/manifest.json` · `locales/` · `assets/` · `plugins/`

## Licença

GPL-3.0 (ver `LICENSE`). Baseado no core do Maluma Kitchen IceCream.
