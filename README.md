# Glifo

**Glifo** es un lenguaje de programación en **español** (archivos `.glf`, compatible con `.lum`) creado para **IXTELAVAR S.A.S.** dentro de la rama **Zavrex Tonal**, como lenguaje de scripts con vocación de integrarse al ecosistema de **Tlaxtrelom Engine**.

> Estado: **experimental (v0.6.0, bootstrap)**. Tiene intérprete real, REPL, pruebas, verificador estático básico y un núcleo escrito en Glifo (`src/glifo/nucleo.glf`). El runtime actual está en Python como etapa de bootstrap (como hacen muchos lenguajes en su nacimiento).

## Por qué “Glifo”

- Es una palabra española, corta y fácil de teclear.
- Conecta con la identidad mesoamericana/mexicana.
- Representa la idea central: el código como escritura.

## Qué trae

- Sintaxis en español, con soporte de **acentos y ñ** (`función/funcion`, `según/segun`, etc.)
- Intérprete propio (lexer + parser + AST + evaluador)
- Tipado opcional + verificación estática (`glifo verificar`)
- Alias de tipos (`tipo Entero = entero`)
- Errores con ubicación `archivo:línea:columna`
- Funciones, lambdas (`fn(x) => x * 2`), closures, recursión
- Estructuras + métodos, enums
- `Bien/Error`, `segun/coincide`, operador `?`, `seguro`
- Listas/mapas, slices, comprehensions, pipe (`|>`)
- `intentar/atrapar/finalmente`, `asincrono/esperar/lanzar` (básico)
- Módulos `.glf`/`.lum`
- REPL, pruebas, AST/tokens
- Extensión para VS Code / VSCodium / forks

## Ejemplo

```glifo
función saludar(nombre: texto) -> texto {
    devuelve "¡Hola, {nombre}!"
}

estructura Proyecto {
    nombre: texto
    version: texto
    activo: logico = verdadero

    función etiqueta() -> texto {
        devuelve "{yo.nombre} v{yo.version}"
    }
}

función principal() {
    variable p = Proyecto(nombre="Glifo", version="0.6.0")
    escribir(saludar("IXTELAVAR"))
    escribir(p.etiqueta())

    variable pares = [n para n en 1..=10 si n % 2 == 0]
    escribir("Pares: {pares}")
}
```

## Uso

Requiere **Python 3** (bootstrap).

```bash
./glifo ejecutar ejemplos/hola.glf
./glifo verificar ejemplos/tipos.glf
./glifo probar ejemplos/prueba.lum
./glifo repl
```

Comandos:

```bash
glifo ejecutar <archivo.glf>    # Ejecuta (.glf o .lum)
glifo verificar <archivo.glf>   # Verificación estática (nombres + tipos)
glifo probar <archivo.glf>      # Ejecuta prueba_* / prueba "..."
glifo repl                      # Consola interactiva
glifo ast <archivo.glf>         # AST
glifo tokens <archivo.glf>      # Tokens
glifo compilar <archivo.glf>    # Empaqueta ejecutable Python (bootstrap)
```

## Auto-hospedaje (bootstrap)

Glifo ya incluye código escrito en Glifo:

- `src/glifo/nucleo.glf`: núcleo experimental (lexer/parser/evaluador de expresiones) escrito en Glifo.
- `bootstrap/`: scripts de arranque.

Ejecutar el núcleo self-hosted:

```bash
./glifo ejecutar src/glifo/nucleo.glf
```

Esto demuestra la dirección del proyecto: el runtime bootstrap en Python permite ejecutar Glifo, y el compilador/núcleo va migrándose a Glifo.

## Extensión para VS Code / VSCodium / forks

La extensión está en `vscode-glifo/` (compatible con VS Code y forks que acepten VSIX).

Incluye:
- resaltado de sintaxis `.glf` (y `.lum`)
- snippets
- comandos **Glifo: Ejecutar archivo** y **Glifo: Verificar archivo**

Instalación rápida (VSIX):

```bash
cd vscode-glifo
npx @vscode/vsce package
# Extensions -> Install from VSIX...
```

Configura `glifo.commandPath` si tu comando no es `glifo` (ej. `python3 /ruta/glifo.py`).

## Estructura

- `glifo.py` — runtime bootstrap (intérprete/verificador/CLI)
- `glifo` — launcher
- `src/glifo/` — código de Glifo escrito en Glifo (auto-hospedaje)
- `ejemplos/` — ejemplos `.glf` y `.lum`
- `std/` — módulos estándar
- `vscode-glifo/` — extensión VS Code/VSCodium/forks
- `files/` — material de identidad de IXTELAVAR

## Roadmap

- [ ] Reescritura completa del compilador en Glifo (self-host total)
- [ ] LSP/diagnósticos en tiempo real
- [ ] Genéricos reales y tipos más fuertes
- [ ] Pattern matching exhaustivo
- [ ] Paquetes/gestor de dependencias
- [ ] Backend nativo/WASM (objetivo: integrar con Tlaxtrelom Engine/Rust)

## Licencia

MIT (ver `LICENSE`).
