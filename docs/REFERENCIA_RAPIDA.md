# Referencia rápida de Glifo

## Ejecutar

```bash
glifo ejecutar programa.glf
glifo verificar programa.glf
glifo probar pruebas.glf
glifo repl
```

## Palabras clave comunes

`función`, `variable`, `mutable`, `constante`, `si`, `sino`, `osi`, `mientras`, `para`, `en`, `repetir`, `hasta`, `romper`, `continuar`, `devuelve`, `estructura`, `enumeración`, `importar`, `desde`, `como`, `intentar`, `atrapar`, `finalmente`, `según`, `caso`, `coincide`, `asincrono`, `esperar`, `prueba`.

## Operadores

- Aritméticos: `+ - * / % **`
- Comparación: `== != < > <= >=`
- Lógicos: `y o no` (también `&& || !`)
- Nulos: `??`
- Rango: `..` `..=`
- Pipe: `|>`
- Pertenencia: `en` / `no en`

## Builtins útiles

`escribir`, `imprimir`, `longitud`, `rango`, `tipo_de`, `texto_de`, `entero_de`, `decimal_de`, `lista_de`, `mapa_de`, `claves`, `valores`, `mapear`, `filtrar`, `reducir`, `ordenar`, `sumar_lista`, `contiene`, `leer_archivo`, `escribir_archivo`, `existe_archivo`, `a_json`, `desde_json`, `seguro`, `afirmar`.

## Plantillas

### Programa

```glifo
función principal() {
    escribir("Hola")
}
```

### Función tipada

```glifo
función suma(a: entero, b: entero) -> entero {
    devuelve a + b
}
```

### Estructura

```glifo
estructura Usuario {
    nombre: texto
    edad: entero
}
```

### Resultado

```glifo
función dividir(a, b) -> resultado<decimal, texto> {
    si b == 0 { devuelve Error("cero") }
    devuelve Bien(a / b)
}
```
