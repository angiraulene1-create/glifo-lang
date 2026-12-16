// Estructuras y enumeraciones

estructura Usuario {
    id: entero
    nombre: texto
    activo: logico = verdadero
}

enumeracion Estado {
    Activo
    Inactivo
    Suspendido
}

funcion describir(u: Usuario) -> texto {
    si u.activo {
        devuelve "{u.nombre} (#{u.id}) está activo"
    } sino {
        devuelve "{u.nombre} (#{u.id}) está inactivo"
    }
}

funcion principal() {
    variable ana = Usuario(id=1, nombre="Ana", activo=verdadero)
    variable luis = Usuario(id=2, nombre="Luis", activo=falso)

    imprimir(describir(ana))
    imprimir(describir(luis))

    variable estado = Estado.Activo
    imprimir("Estado: {estado}")
}
