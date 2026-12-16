# Guía de Glifo

Glifo es un lenguaje de programación en **español** (archivos `.glf`, compatible con `.lum`) creado para **IXTELAVAR S.A.S.** (rama **Zavrex Tonal**), con vocación de ser lenguaje de scripts del ecosistema **Tlaxtrelom Engine**.

Esta guía explica cómo instalarlo, ejecutarlo y usar sus funciones principales.

---

## 1. Requisitos

- **Python 3.10+** (solo para la etapa bootstrap actual).
- Linux, macOS o Windows.
- Opcional: VS Code / VSCodium / fork compatible para la extensión.

> Glifo está en etapa de bootstrap: el runtime actual está implementado en Python (`glifo.py`), mientras el núcleo del lenguaje se migra a Glifo (`src/glifo/`).

---

## 2. Instalación rápida

Clona el repositorio:

```bash
git clone https://github.com/angiraulene1-create/glifo-lang.git
cd glifo-lang
```

Ejecuta con Python:

```bash
python3 glifo.py ejecutar ejemplos/hola.glf
```

O con el launcher:

```bash
chmod +x glifo
./glifo ejecutar ejemplos/hola.glf
```

### (Opcional) Instalar el comando `glifo`

Linux/macOS:

```bash
mkdir -p ~/.local/bin
ln -sf "$(pwd)/glifo" ~/.local/bin/glifo
```

Asegúrate de tener `~/.local/bin` en tu `PATH`.

---

## 3. Primer programa

Crea `hola.glf`:

```glifo
función principal() {
    escribir("¡Hola, Glifo!")
}
```

Ejecuta:

```bash
glifo ejecutar hola.glf
```

Salida:

```text
¡Hola, Glifo!
```

También puedes crear una plantilla:

```bash
glifo nuevo hola.glf
```

---

## 4. Comandos CLI

```bash
glifo ejecutar <archivo.glf>      # Ejecuta un programa (.glf o .lum)
glifo verificar <archivo.glf>     # Verificación estática (nombres + tipos)
glifo probar <archivo.glf>        # Ejecuta funciones prueba_* / prueba "..."
glifo repl                        # Consola interactiva
glifo nuevo <archivo.glf>         # Crea un archivo base
glifo ast <archivo.glf>           # Muestra el AST (depuración)
glifo tokens <archivo.glf>        # Muestra tokens (depuración)
glifo compilar <archivo.glf>      # Empaqueta a ejecutable Python (bootstrap)
glifo version                     # Versión
glifo ayuda                       # Ayuda
```

Notas:
- Puedes pasar argumentos al programa: `glifo ejecutar app.glf arg1 arg2`
- Si ejecutas `glifo archivo.glf`, también funciona.

---

## 5. Sintaxis básica

### Comentarios

```glifo
// comentario de línea

/* comentario
   de bloque */
```

### Variables y constantes

```glifo
variable nombre = "Ana"      // puede reasignarse (según uso)
mutable contador = 0          // mutable
constante PI_LOCAL = 3.14159 // no se puede reasignar
```

Tipos opcionales:

```glifo
variable edad: entero = 20
variable activo: logico = verdadero
variable precio: decimal = 9.99
variable nombre: texto = "Glifo"
```

### Tipos básicos

- `entero`
- `decimal`
- `texto`
- `logico` (`verdadero` / `falso`)
- `lista`
- `mapa`
- `nulo`
- `resultado` (`Bien` / `Error`)

### Acentos y ñ

Glifo acepta palabras clave con o sin acento:

- `función` / `funcion`
- `según` / `segun`
- `enumeración` / `enumeracion`
- `asíncrono` / `asincrono`

Esto evita errores por teclado.

---

## 6. Funciones

```glifo
función sumar(a: entero, b: entero) -> entero {
    devuelve a + b
}

función principal() {
    escribir(sumar(2, 3))
}
```

### Parámetros con valor por defecto

```glifo
función saludar(nombre: texto = "mundo") {
    escribir("Hola, {nombre}")
}
```

### Lambdas

```glifo
variable doble = fn(x) => x * 2
escribir(doble(5)) // 10
```

También funciona con `funcion(x) { ... }`.

---

## 7. Condicionales y bucles

### `si / osi / sino`

```glifo
si edad >= 18 {
    escribir("Mayor de edad")
} osi edad >= 13 {
    escribir("Adolescente")
} sino {
    escribir("Niñez")
}
```

### `mientras`

```glifo
mutable i = 0
mientras i < 3 {
    escribir(i)
    i = i + 1
}
```

### `para`

```glifo
para n en 1..5 {
    escribir(n) // 1,2,3,4
}

para n en 1..=5 {
    escribir(n) // 1,2,3,4,5
}
```

Recorrer listas:

```glifo
variable frutas = ["manzana", "uva"]
para fruta en frutas {
    escribir(fruta)
}
```

Recorrer mapas:

```glifo
variable persona = {"nombre": "Luna", "edad": 28}
para clave, valor en persona {
    escribir("{clave}: {valor}")
}
```

### `repetir`

```glifo
mutable n = 0
repetir {
    n = n + 1
    escribir(n)
} hasta n == 3

repetir 3 veces {
    escribir("hola")
}
```

---

## 8. Listas y mapas

### Listas

```glifo
variable nums = [1, 2, 3]
nums.agregar(4)
escribir(nums[0])      // 1
escribir(longitud(nums))
```

Slices:

```glifo
variable xs = [0, 1, 2, 3, 4]
escribir(xs[1:4])   // [1,2,3]
escribir(xs[:2])    // [0,1]
escribir(xs[::2])   // [0,2,4]
```

Comprensiones:

```glifo
variable pares = [x para x en 1..=10 si x % 2 == 0]
```

### Mapas

```glifo
variable m = {"a": 1, "b": 2}
escribir(m["a"])
escribir(claves(m))
escribir(valores(m))
```

---

## 9. Estructuras y métodos

```glifo
estructura Punto {
    x: decimal
    y: decimal

    función norma() -> decimal {
        devuelve raiz(yo.x * yo.x + yo.y * yo.y)
    }
}

función principal() {
    variable p = Punto(x=3.0, y=4.0)
    escribir(p.norma()) // 5.0
}
```

`yo` (o `este`) se usa dentro de métodos para acceder a la instancia.

---

## 10. Enumeraciones

```glifo
enumeración Estado {
    Activo
    Inactivo
}

función principal() {
    variable e = Estado.Activo
    escribir(e)
}
```

---

## 11. Errores y resultados

### `resultado` + `segun`

```glifo
función dividir(a: entero, b: entero) -> resultado<decimal, texto> {
    si b == 0 { devuelve Error("división por cero") }
    devuelve Bien(a / b)
}

función principal() {
    segun dividir(10, 2) {
        caso Bien(v) => escribir(v)
        caso Error(e) => escribir(e)
    }
}
```

### Propagación con `?`

```glifo
función calcular(a: entero, b: entero) -> resultado<decimal, texto> {
    variable r = dividir(a, b)?
    devuelve Bien(r + 1)
}
```

### `intentar / atrapar / finalmente`

```glifo
intentar {
    variable n = entero_de("nope")
    escribir(n)
} atrapar e {
    escribir("Error: {e}")
} finalmente {
    escribir("Fin")
}
```

### `seguro`

`seguro` ejecuta una función y captura errores como `Bien/Error`:

```glifo
variable r = seguro fn() => entero_de("42")
```

---

## 12. Módulos e imports

### Importar archivo local

```glifo
importar "src/glifo/nucleo.glf" como nucleo
```

También funciona con rutas por puntos (compatibilidad):

```glifo
importar std.matematica como mate
```

### `desde ... importar ...`

```glifo
desde std.matematica importar sumar, PI
```

---

## 13. Pruebas

Glifo soporta dos formas:

### 1) Funciones `prueba_*`

```glifo
función prueba_suma() {
    afirmar(2 + 2 == 4)
}
```

### 2) Bloques `prueba "..."`

```glifo
prueba "suma básica" {
    afirmar(2 + 3 == 5)
}
```

Ejecutar:

```bash
glifo probar mi_archivo.glf
```

---

## 14. Verificación estática

El verificador detecta problemas antes de ejecutar:

```bash
glifo verificar ejemplos/tipos.glf
```

Detecta, entre otros:
- nombres no definidos
- reasignación de constantes
- tipos incompatibles en variables/asignaciones/retornos
- campos inválidos en structs
- errores de aridad en llamadas (advertencias)

Ejemplo de error de tipo: `ejemplos/tipos_mal.lum`.

---

## 15. REPL

Inicia la consola interactiva:

```bash
glifo repl
```

Comandos del REPL:
- `:ayuda`
- `:limpiar`
- `:salir`

Ejemplo:

```text
glifo> variable x = 10
glifo> x * 2
20
```

---

## 16. Extensión VS Code / VSCodium / forks

La extensión está en `vscode-glifo/`.

### Opción A: modo desarrollo
1. Abre `vscode-glifo/` en VS Code/VSCodium.
2. Presiona `F5` (Extension Development Host).
3. Abre un archivo `.glf`.

### Opción B: instalar VSIX

```bash
cd vscode-glifo
npx @vscode/vsce package
```

Luego: `Extensions -> Install from VSIX...`

### Configuración útil

- `glifo.commandPath`: ruta al comando Glifo.
  - Ejemplo: `glifo`
  - Ejemplo: `python3 /ruta/a/glifo.py`

Comandos disponibles en la paleta:
- `Glifo: Ejecutar archivo`
- `Glifo: Verificar archivo`

---

## 17. Estructura del proyecto

- `glifo.py` — runtime bootstrap (intérprete/verificador/CLI)
- `glifo` — launcher
- `src/glifo/` — código Glifo escrito en Glifo (auto-hospedaje)
- `ejemplos/` — ejemplos
- `std/` — módulos estándar
- `vscode-glifo/` — extensión de editor
- `docs/` — documentación
- `files/` — material de identidad de IXTELAVAR

---

## 18. Estado actual y límites

Glifo ya es usable para aprender, prototipar y diseñar DSLs/scripts en español.

Límites actuales (bootstrap):
- No hay backend nativo/WASM todavía (se ejecuta sobre Python).
- El typechecker es práctico, no total (sin genéricos completos).
- El auto-hospedaje está iniciado (núcleo en Glifo), no completo al 100%.

Objetivo de evolución:
- compilador completo en Glifo
- LSP/formateador
- paquetes
- backend nativo/WASM para integración con Tlaxtrelom Engine (Rust)
