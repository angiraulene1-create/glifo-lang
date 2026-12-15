// "seguro" captura errores y devuelve Bien/Error

funcion principal() {
    variable ok = seguro entero_de("42")
    variable mal = seguro entero_de("nope")

    segun ok {
        caso Bien(v) => imprimir("ok = {v}")
        caso Error(e) => imprimir("error: {e}")
    }

    segun mal {
        caso Bien(v) => imprimir("ok = {v}")
        caso Error(e) => imprimir("hubo error")
    }
}
