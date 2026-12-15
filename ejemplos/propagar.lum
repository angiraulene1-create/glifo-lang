// Propagación de errores con ? (estilo Rust)

funcion dividir(a: entero, b: entero) -> resultado<decimal, texto> {
    si b == 0 { devuelve Error("división por cero") }
    devuelve Bien(a / b)
}

funcion calcular(x: entero, y: entero) -> resultado<decimal, texto> {
    variable r = dividir(x, y)?
    devuelve Bien(r + 10)
}

funcion principal() {
    segun calcular(20, 4) {
        caso Bien(v) => imprimir("ok: {v}")
        caso Error(e) => imprimir("error: {e}")
    }

    segun calcular(20, 0) {
        caso Bien(v) => imprimir("ok: {v}")
        caso Error(e) => imprimir("error: {e}")
    }
}
