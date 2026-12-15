# Especificación de Lumbre (v0.1)

Lumbre es un lenguaje multiparadigma, en español, con tipado estático e inferencia, seguro por defecto y orientado a ser legible (Python), robusto (Rust), concurrente (Go) y de bajo nivel cuando se necesita (C/Zig).

## 1. Principios

- **Claridad**: sintaxis legible, palabras clave en español.
- **Seguridad por defecto**: sin `null`, sin desbordes silenciosos, sin data races en modo seguro.
- **Errores explícitos**: `resultado<T, E>` y `opcion<T>`.
- **Coste cero**: abstracciones que compilan a código eficiente.
- **Multiparadigma**: imperativo, funcional, concurrente, declarativo (UI/consultas/shaders).
- **Interop**: C ABI directa.

## 2. Influencias por lenguaje

- **Go**: gorutinas, canales, `lanzar`, herramientas integradas, binario único.
- **Rust**: propiedad/préstamos (modo seguro), `opcion/resultado`, `coincide`, traits, inmutabilidad.
- **C**: interop FFI, tipos primitivos, control de memoria en modo `sistema`.
- **C++**: genéricos monomorfizados, RAII (`al_salir`), sobrecarga de operadores.
- **C#**: `asincrono/esperar`, propiedades, LINQ-like.
- **Java**: paquetes/módulos, interfaces, Javadoc-like (`///`).
- **JavaScript**: funciones primera clase, cierres, REPL.
- **HTML**: bloques `vista` declarativos.
- **CSS**: bloques `estilo` con selectores.
- **Python**: indentación no obligatoria pero estilo limpio, comprensiones, rangos.
- **JSON**: literales de objeto/lista nativos.
- **PHP**: modo script con shebang.
- **SQL**: `consultar { seleccionar ... desde ... donde ... }`.
- **Lua**: embebible, tablas simples, runtime pequeño.
- **Zig**: `comptime`, errores como valores, asignadores explícitos.
- **C11**: `atomico<T>`, orden de memoria.
- **TypeScript**: tipos estructurales, uniones `A | B`, `dinamico`.
- **WGSL/GLSL**: `vec2/vec3/vec4/mat4`, `sombreador`.

## 3. Léxico

- Codificación: UTF-8. Identificadores permiten `ñ` y acentos.
- Comentarios: `// línea`, `/* bloque */`, `/// doc`.
- Palabras clave principales:
  - Declaración: `funcion`, `variable`, `mutable`, `constante`, `estructura`, `enumeracion`, `rasgo`, `interfaz`, `tipo`, `modulo`, `importar`, `desde`, `como`.
  - Control: `si`, `sino`, `mientras`, `para`, `en`, `romper`, `continuar`, `devuelve`, `coincide`, `caso`, `otro`, `segun`.
  - Errores: `intentar`, `atrapar`, `lanzar_error`, `Bien`, `Error`, `Algo`, `Nada`.
  - Concurrencia: `asincrono`, `asincrona`, `esperar`, `lanzar`, `canal`.
  - Otros: `externo`, `sistema`, `comptime`, `nuevo`, `verdadero`, `falso`, `nulo` (alias de Nada).

## 4. Tipos

### Primitivos
- `entero`, `entero32`, `entero64`, `byte`
- `decimal`, `decimal32`
- `logico`, `texto`, `caracter`, `vacio`

### Compuestos
- `lista<T>`, `mapa<K,V>`, `conjunto<T>`, `tupla(T1,T2,...)`
- `opcion<T>` = `Algo(T) | Nada`
- `resultado<T,E>` = `Bien(T) | Error(E)`
- Uniones: `A | B` (estilo TypeScript)
- Estructurales: objetos con forma `{ nombre: texto, edad: entero }`

### Gráficos
- `vec2`, `vec3`, `vec4`, `mat4`

### Concurrencia/bajo nivel
- `canal<T>`, `atomico<T>`, `puntero<T>` (solo `sistema`)

## 5. Variables y funciones

```lumbre
constante PI: decimal = 3.14159
variable nombre = "Ana"        // inmutable por defecto
mutable contador: entero = 0

funcion sumar(a: entero, b: entero) -> entero {
    devuelve a + b
}
```

- Inferencia de tipos.
- Argumentos con nombre: `sumar(a: 1, b: 2)`.
- Genéricos: `funcion id<T>(x: T) -> T { devuelve x }`.

## 6. Estructuras, enumeraciones y rasgos

```lumbre
estructura Punto { x: decimal; y: decimal }

enumeracion OpcionColor {
    Rojo
    Verde
    Rgb(r: entero, g: entero, b: entero)
}

rasgo Mostrable {
    funcion mostrar(yo) -> texto
}
```

## 7. Control de flujo

```lumbre
si edad >= 18 { imprimir("adulto") } sino { imprimir("menor") }

mientras contador < 10 { contador = contador + 1 }

para i en 0..10 { imprimir(i) }      // 0 a 9
para i en 0..=10 { imprimir(i) }     // 0 a 10
```

## 8. Coincidencia de patrones

```lumbre
coincide valor {
    caso 0 => imprimir("cero")
    caso n => imprimir("otro: {n}")
}
```

## 9. Errores

```lumbre
funcion abrir(ruta: texto) -> resultado<texto, texto> {
    si ruta == "" { devuelve Error("ruta vacía") }
    devuelve Bien("ok")
}
```

- `?` propaga el error al llamador (azúcar sintáctica).

## 10. Concurrencia

```lumbre
variable c = nuevo canal<entero>(1)
lanzar trabajador(c)
c <- 42
variable v = <-c
```

- `asincrono funcion` + `esperar` para I/O no bloqueante.
- Modelo de memoria seguro inspirado en C11 (`atomico<T>`).

## 11. Módulos

```lumbre
modulo mi_app::utiles
importar std::http
importar std::json como json
desde std::mat importar seno, coseno
```

## 12. Modo sistema y comptime

```lumbre
comptime constante TABLA = [1, 2, 3]

sistema funcion reservar(n: entero, a: Asignador) -> puntero<byte> {
    devuelve a.reservar(n)
}
```

## 13. Declarativo: vista, estilo, consulta, sombreador

```lumbre
vista Saludo(nombre: texto) {
    <texto>"Hola, {nombre}"</texto>
}

estilo .boton {
    fondo: #0a84ff;
    color: blanco;
}

variable mayores = consultar {
    seleccionar nombre
    desde usuarios
    donde edad >= 18
}

sombreador frag(c: vec4) -> vec4 {
    devuelve c
}
```

## 14. Interop C

```lumbre
externo "C" {
    funcion puts(s: puntero<byte>) -> entero
}
```

## 15. Gramática (EBNF resumida)

```ebnf
programa      = { declaracion } ;
declaracion   = decl_funcion | decl_estructura | decl_enum
              | decl_var | decl_import | decl_modulo | decl_tipo ;

decl_funcion  = [ "asincrono" ], "funcion", ident, "(", [ params ], ")", [ "->", tipo ], bloque ;
params        = param, { ",", param } ;
param         = ident, [ ":", tipo ], [ "=", expr ] ;

decl_var      = ("variable" | "mutable" | "constante"), ident, [ ":", tipo ], "=", expr, ";"? ;
decl_estructura = "estructura", ident, "{", { campo }, "}" ;
campo         = ident, ":", tipo, [ "=", expr ], ";"? ;
decl_enum     = "enumeracion", ident, "{", { ident, [ "(", params, ")" ] }, "}" ;

bloque        = "{", { sentencia }, "}" ;
sentencia     = decl_var | si | mientras | para | devuelve | coincide | expr_stmt | bloque ;

si            = "si", expr, bloque, [ "sino", (si | bloque) ] ;
mientras      = "mientras", expr, bloque ;
para          = "para", ident, "en", expr, bloque ;
devuelve      = "devuelve", [ expr ] ;
coincide      = "coincide", expr, "{", { "caso", patron, "=>", (expr | bloque) }, "}" ;

expr          = asignacion ;
asignacion    = logico_o, [ ("=" | "+=" | "-="), asignacion ] ;
logico_o      = logico_y, { "o", logico_y } ;
logico_y      = igualdad, { "y", igualdad } ;
igualdad      = comparacion, { ("==" | "!="), comparacion } ;
comparacion   = termino, { ("<" | ">" | "<=" | ">="), termino } ;
termino       = factor, { ("+" | "-"), factor } ;
factor        = unario, { ("*" | "/" | "%"), unario } ;
unario        = ("-" | "no" | "<-"), unario | llamada ;
llamada       = primario, { "(", [ args ], ")" | ".", ident | "[", expr, "]" } ;
primario      = numero | cadena | "verdadero" | "falso" | "Nada" | ident | lista | objeto | "(", expr, ")" ;

tipo          = ident, [ "<", tipo, { ",", tipo }, ">" ], { "|" , tipo } ;
```

## 15. Herramientas previstas

```bash
lumbre iniciar <proyecto>
lumbre ejecutar archivo.lum
lumbre compilar
lumbre prueba
lumbre formato .
lumbre paquete publicar
```

## 16. Estado de esta entrega

- Esta carpeta incluye un **prototipo** (`lumbre.py`) que transpila un subconjunto útil de Lumbre a Python para poder ejecutar ejemplos reales hoy.
- La especificación anterior define el lenguaje completo objetivo; el prototipo implementa el subconjunto descrito en el README.