// Resultado estilo Rust: Bien / Error

funcion dividir(a: entero, b: entero) -> resultado<entero, texto> {
    si b == 0 {
        devuelve Error("no se puede dividir por cero")
    }
    devuelve Bien(a / b)
}

funcion principal() {
    variable casos = [[10, 2], [7, 0], [9, 3]]
    para par en casos {
        variable a = par[0]
        variable b = par[1]
        variable r = dividir(a, b)
        segun r {
            caso Bien(v) => imprimir("{a} / {b} = {v}")
            caso Error(e) => imprimir("{a} / {b} -> error: {e}")
        }
    }
}
