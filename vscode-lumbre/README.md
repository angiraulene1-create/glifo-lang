# Lumbre para VS Code / VSCodium (y forks)

Extensión para editar y ejecutar archivos **Lumbre** (`.lum`) en VS Code, VSCodium y otros forks compatibles con extensiones de VS Code.

## Qué incluye

- Resaltado de sintaxis para `.lum`
- Comentarios, brackets y auto-cierre
- Snippets (función, si, para, estructura, prueba, etc.)
- Comandos:
  - `Lumbre: Ejecutar archivo`
  - `Lumbre: Verificar archivo`

## Requisitos

Tener Lumbre instalado/disponible en tu sistema. Por defecto la extensión ejecuta el comando:

```bash
lumbre ejecutar <archivo.lum>
```

Si usas el repo local, configura la ruta en ajustes:

- `lumbre.commandPath`: `python3 /ruta/a/lumbre.py` o `./lumbre`

## Uso

1. Abre un archivo `.lum`
2. Ejecuta desde la paleta de comandos (`Ctrl+Shift+P`):
   - `Lumbre: Ejecutar archivo`
   - `Lumbre: Verificar archivo`

Los comandos se ejecutan en la terminal integrada.

## Compatibilidad (forks)

Esta extensión usa la API estándar de VS Code y debería funcionar en forks compatibles, incluyendo:

- VS Code
- VSCodium
- Code - OSS
- Otros forks que soporten extensiones `.vsix`/VS Code Marketplace compatible

## Desarrollo local

```bash
cd vscode-lumbre
npm install -g @vscode/vsce   # opcional, para empaquetar
vsce package                  # genera .vsix
```

Luego instala el `.vsix` desde “Extensions: Install from VSIX...”.
