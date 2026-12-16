// Mapas (JSON nativo) y bucles

funcion principal() {
    variable persona = {"nombre": "Luna", "edad": 28, "ciudad": "Madrid"}

    imprimir("nombre: {persona['nombre']}")
    imprimir("claves: {claves(persona)}")

    para clave en persona {
        imprimir("{clave} -> {persona[clave]}")
    }

    para k, v en persona {
        imprimir("{k} = {v}")
    }
}
