// Pipeline de datos: estilo funcional + legible (|>)

estructura Venta {
    producto: texto
    monto: decimal
    pagada: logico = verdadero
}

funcion total_pagadas(ventas) -> decimal {
    mutable total = 0.0
    para v en ventas {
        si v.pagada {
            total = total + v.monto
        }
    }
    devuelve total
}

funcion doble(n) { devuelve n * 2 }

funcion principal() {
    variable ventas = [
        Venta(producto="Café", monto=3.5, pagada=verdadero),
        Venta(producto="Té", monto=2.0, pagada=falso),
        Venta(producto="Pastel", monto=5.0, pagada=verdadero)
    ]

    variable nombres = mapear(fn(v) => v.producto, ventas)
    imprimir("Productos: {nombres}")
    imprimir("Total pagadas: {total_pagadas(ventas)}")

    variable altas = filtrar(fn(v) => v.monto >= 3.0, ventas)
    para v en altas {
        imprimir("- {v.producto}: {v.monto}")
    }

    // pipe operator
    variable r = 10 |> doble |> doble
    imprimir("pipe: {r}")
}
