# Glifo para VS Code / VSCodium (y forks)

Extensión para editar y ejecutar archivos **Glifo** (`.glf`, compatible con `.lum`) en VS Code, VSCodium y forks compatibles.

## Incluye

- Resaltado de sintaxis para `.glf` y `.lum`
- Comentarios, brackets y auto-cierre
- Snippets (función, si, para, estructura, prueba, etc.)
- Comandos:
  - `Glifo: Ejecutar archivo`
  - `Glifo: Verificar archivo`

## Configuración

- `glifo.commandPath`: ruta al comando (por defecto `glifo`). Ejemplo: `python3 /ruta/glifo.py`

## Instalación (VSIX)

```bash
cd vscode-glifo
npx @vscode/vsce package
```

Luego instala el `.vsix` desde “Extensions: Install from VSIX...”.
