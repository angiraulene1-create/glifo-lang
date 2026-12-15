# Lumbre

**Lumbre** es un lenguaje de programación en **español** (archivos `.lum`), inspirado por Go, Rust, C/C++, C#, Java, JavaScript/TypeScript, Python, Lua, Zig, PHP, SQL, HTML/CSS/JSON (estilo declarativo) y WGSL/GLSL.

> Estado: **experimental (v0.5.0)**. Tiene intérprete real, REPL, pruebas y verificador estático básico. No es todavía un toolchain nativo/WASM de producción.

## Qué trae

- Sintaxis y palabras clave en español (`si`, `mientras`, `para`, `funcion`, `estructura`, etc.)
- Intérprete propio (lexer + parser + AST + evaluador) en `lumbre.py`
- Tipado opcional + verificación estática (`lumbre verificar`) y alias de tipos (`tipo Entero = entero`)
- Errores con ubicación `archivo:línea:columna`
- Funciones, lambdas (`fn(x) => x * 2`), closures, recursión
- Estructuras + métodos, enums
- `resultado` tipo `Bien/Error`, `segun/coincide`, operador `?` (propagación), `seguro`
- Listas/mapas, slices, comprehensions, pipe (`|>`)
- `intentar/atrapar/finalmente`, `asincrono/esperar/lanzar` (básico)
- Módulos `.lum` locales (`importar ...`)
- REPL, `probar`, `ast`, `tokens`

## Instalación / ejecución rápida

Requiere **Python 3**.

```bash
# ejecutar
python3 lumbre.py ejecutar ejemplos/hola.lum

# o con el launcher
./lumbre ejecutar ejemplos/hola.lum
```

## Comandos CLI

```bash
lumbre ejecutar <archivo.lum> [args...]   # Ejecuta un programa
lumbre verificar <archivo.lum>            # Verificación estática (nombres + tipos)
lumbre probar <archivo.lum>               # Ejecuta prueba_* / prueba "..."
lumbre repl                               # Consola interactiva
lumbre ast <archivo.lum>                  # Muestra AST
lumbre tokens <archivo.lum>               # Muestra tokens
lumbre compilar <archivo.lum>             # Empaqueta a .py ejecutable (requiere lumbre.py)
```

## Ejemplo

```lumbre
funcion dividir(a: entero, b: entero) -> resultado<decimal, texto> {
    si b == 0 { devuelve Error("división por cero") }
    devuelve Bien(a / b)
}

funcion calcular(x: entero, y: entero) -> resultado<decimal, texto> {
    variable r = dividir(x, y)?   // propaga Error
    devuelve Bien(r + 10)
}

funcion principal() {
    segun calcular(20, 4) {
        caso Bien(v) => imprimir("ok: {v}")
        caso Error(e) => imprimir("error: {e}")
    }

    imprimir([x * x para x en 1..=6 si x % 2 == 0])
    imprimir(10 |> fn(x) => x * 2)
}
```

## Verificación de tipos (opcional)

```bash
./lumbre verificar ejemplos/tipos.lum      # OK
./lumbre verificar ejemplos/tipos_mal.lum  # detecta errores
```

El verificador detecta, entre otras cosas:
- variables/funciones no definidas
- asignaciones y retornos con tipos incompatibles
- reasignación de `constante`
- campos inválidos en structs

## Extensión para VS Code / VSCodium / forks

En `vscode-lumbre/` hay una extensión con:
- resaltado de sintaxis `.lum`
- snippets
- comandos **Lumbre: Ejecutar archivo** y **Lumbre: Verificar archivo**

### Instalar en desarrollo
- Abre la carpeta `vscode-lumbre/` en VS Code/VSCodium y presiona `F5` (Extension Development Host), o
- Empaqueta e instala el `.vsix`:

```bash
cd vscode-lumbre
npx @vscode/vsce package
# luego: Extensions -> Install from VSIX...
```

> Configura `lumbre.commandPath` si tu comando no es `lumbre` (por ejemplo `python3 /ruta/lumbre.py`).

## Estructura del proyecto

- `lumbre.py` — intérprete/verificador/CLI
- `lumbre` — launcher
- `ejemplos/` — programas `.lum`
- `std/` — módulos estándar de ejemplo
- `vscode-lumbre/` — extensión para VS Code/VSCodium/forks
- `ESPECIFICACION.md` — especificación del lenguaje

## Roadmap (próximos pasos)

- [ ] Genéricos reales (`lista<T>`, `resultado<T,E>`) e inferencia más profunda
- [ ] Pattern matching exhaustivo/destructuración completa
- [ ] Módulos/paquetes y stdlib más amplia
- [ ] Backend nativo/WASM
- [ ] Formateador/LSP

## Licencia

MIT (ver `LICENSE`).
