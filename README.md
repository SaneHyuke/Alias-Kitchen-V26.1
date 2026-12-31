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

Plataformas: Linux x64 · Windows x64 · macOS · Android ARM64 (APK).

## Android (APK)

O Alias Kitchen roda natamente no Android (APK ARM64) via Flet:

- **Instalar:** baixe `ALIAS-KITCHEN-android-arm64.apk` na [Release](https://github.com/SaneHyuke/Alias-Kitchen-V26.1/releases/latest) e instale ("permitir apps desconhecidos" se preciso)
- **Permissão de arquivos:** ao abrir a cozinha pela primeira vez, conceda o acesso a "todos os arquivos" (o app pede `MANAGE_EXTERNAL_STORAGE`) para ler/escrever os zips de ROM
- **Ferramentas:** não vêm no APK (o tamanho fica pequeno); baixe os módulos dentro do app em **Configurações → Binários → Baixar todos os módulos** (manifesto, arquétipo ARM64)

Build local do APK (o CLI baixa o Flutter e complementa o SDK sozinho):

```bash
.venv/bin/flet build apk --yes --project ALIAS-KITCHEN \
  --org com.aliaskitchen --bundle-id com.aliaskitchen.kitchen \
  --product "ALIAS KITCHEN" --android-permissions "MANAGE_EXTERNAL_STORAGE" \
  --exclude binaries --exclude projects --exclude profiles
# -> build/app/outputs/flutter-apk/app-release.apk
```

> Nota: a versão Android não embute `flet-desktop`/`lz4` (dependências
> desktop em `pyproject.toml`); descompactação `.lz4` usa o binário `lz4`
> baixado pelo manifesto quando necessário.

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

### Apktool

O JAR oficial **3.1.0** está incluído em
`assets/tools/apktool-3.1.0.jar`. A versão 3.1.2 não estava disponível
nas [releases oficiais](https://github.com/iBotPeaches/Apktool/releases)
consultadas. Em **Ferramentas → Apktool**, use **Instalar JAR local** para
instalar a versão 3.1.2 quando estiver disponível. O módulo requer Java no
PATH e valida a versão antes da instalação.

SHA-256 do JAR incluído:
`3f842b204c9f4a6ace43bf6faa67edb7d2b2f816b62c64242332d87554864713`.

Informe a origem e um caminho de saída novo para decodificar um APK ou
compilar uma pasta que contenha `apktool.yml`. Para compilar, informe um
caminho de saída terminado em `.apk`.

## Releases (GitHub Actions)

Workflows em `.github/workflows/` (build portável Windows/Linux/macOS,
`.deb` Linux, **APK Android**, CI e release):

- **Manual:** Actions → **Release** → *Run workflow* com a tag (ex.: `v26.1`)
- **Automática:** push de tag `v*` dispara o **Build Portable** e o **Build Android**, que publicam a Release

Artefatos: `ALIAS-KITCHEN-windows-x64-portable.zip`, `.deb`,
`ALIAS-KITCHEN-linux-x64-portable.tar.gz`, executável `ALIAS-KITCHEN-linux-x64`
e `ALIAS-KITCHEN-android-arm64.apk`.

## Estrutura

- `main.py` — entrada do app (Flet)
- `ui_flet/` — interface (app, views, compat Flet 1.x)
- `core/` — motor (extração, partições, super, boot, AVB, patching, builder...)
- `scripts/` — `fetch_binaries.py`, pacote `.deb`, instalador Linux
- `binaries/manifest.json` · `locales/` · `assets/` · `plugins/`

## Licença

GPL-3.0 (ver `LICENSE`). Baseado no core do Maluma Kitchen IceCream.
