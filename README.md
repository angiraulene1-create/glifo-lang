# Glifo

**Glifo** es un lenguaje de programación en **español** (archivos `.glf`, compatible con `.lum`) creado para **IXTELAVAR S.A.S.** dentro de la rama **Zavrex Tonal**, con vocación de integrarse al ecosistema de **Tlaxtrelom Engine**.

> Estado: **experimental (v0.6.0, bootstrap)**. Ya es usable para escribir y ejecutar programas reales en español, con verificador estático básico, REPL, pruebas y una base de auto-hospedaje.

## Instalación rápida

```bash
git clone https://github.com/angiraulene1-create/glifo-lang.git
cd glifo-lang
python3 glifo.py ejecutar ejemplos/hola.glf
```

Opcional (launcher):

```bash
chmod +x glifo
./glifo ejecutar ejemplos/hola.glf
```

## Hola mundo

```glifo
función principal() {
    escribir("¡Hola, Glifo!")
}
```

## Comandos

```bash
glifo ejecutar <archivo.glf>      # Ejecuta (.glf o .lum)
glifo verificar <archivo.glf>     # Verificación estática (nombres + tipos)
glifo probar <archivo.glf>        # Ejecuta pruebas
glifo repl                        # Consola interactiva
glifo nuevo <archivo.glf>         # Crea plantilla
glifo ast <archivo.glf>           # AST
glifo tokens <archivo.glf>        # Tokens
glifo compilar <archivo.glf>      # Empaqueta ejecutable Python (bootstrap)
```

## Documentación

- **Guía completa (cómo usarlo):** [`docs/GUIA.md`](docs/GUIA.md)
- **Referencia rápida:** [`docs/REFERENCIA_RAPIDA.md`](docs/REFERENCIA_RAPIDA.md)
- **Especificación:** [`ESPECIFICACION.md`](ESPECIFICACION.md)
- **Bootstrap/self-host:** [`bootstrap/README.md`](bootstrap/README.md)

## Qué incluye

- Sintaxis en español con **acentos/ñ** (`función/funcion`, etc.)
- Tipado opcional + verificador estático (`verificar`)
- Alias de tipos (`tipo Entero = entero`)
- Funciones, lambdas, closures, recursión
- Estructuras + métodos (`yo`), enums
- `Bien/Error`, `segun/coincide`, `?`, `seguro`, `intentar/atrapar`
- Listas/mapas/slices/comprehensions/pipe
- Módulos `.glf`/`.lum`
- REPL, pruebas, AST/tokens
- Extensión VS Code/VSCodium/forks (`vscode-glifo/`)

## Auto-hospedaje (bootstrap)

Glifo ya tiene código escrito en Glifo:

```bash
./glifo ejecutar src/glifo/glifo.glf
```

- `src/glifo/nucleo.glf`: núcleo (lexer/parser/evaluador de expresiones) en Glifo
- `src/glifo/glifo.glf`: entrada self-hosted

## Extensión VS Code / VSCodium / forks

Carpeta: `vscode-glifo/`

```bash
cd vscode-glifo
npx @vscode/vsce package
# Extensions -> Install from VSIX...
```

Ajuste recomendado: `glifo.commandPath` (ej. `python3 /ruta/glifo.py`).

## Estado y roadmap

Implementado ahora (bootstrap usable):
- intérprete real + stdlib básica
- verificador estático práctico
- pruebas + REPL + CLI
- extensión de editor
- núcleo self-hosted en Glifo

Siguiente nivel:
- compilador completo escrito en Glifo
- LSP y formateador
- genéricos reales y tipos más fuertes
- paquetes/gestor de dependencias
- backend nativo/WASM (integración con Tlaxtrelom Engine)

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
