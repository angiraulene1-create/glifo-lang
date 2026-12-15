// Métodos en estructuras

estructura Contador {
    valor: entero = 0

    funcion inc(yo) {
        yo.valor = yo.valor + 1
    }

    funcion dec(yo) {
        yo.valor = yo.valor - 1
    }

    funcion obtener(yo) -> entero {
        devuelve yo.valor
    }
}

funcion principal() {
    variable c = Contador(valor=10)
    c.inc()
    c.inc()
    c.dec()
    imprimir("valor = {c.obtener()}")
}
