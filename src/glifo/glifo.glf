// Glifo escrito en Glifo (entrada auto-hospedada)
// Esta es la capa de lenguaje escrita en Glifo sobre el bootstrap.
// Ejecuta: glifo ejecutar src/glifo/glifo.glf

importar "src/glifo/nucleo.glf" como nucleo

función mostrar_banner() {
    escribir("╔══════════════════════════════════════════════╗")
    escribir("║  Glifo 0.6.0 — Lenguaje en español           ║")
    escribir("║  IXTELAVAR S.A.S. / Zavrex Tonal             ║")
    escribir("╚══════════════════════════════════════════════╝")
}

función principal() {
    mostrar_banner()
    escribir("")
    escribir("Glifo puede ejecutarse a sí mismo (bootstrap).")
    escribir("Demo del núcleo escrito en Glifo:")
    escribir("")

    variable env = {"x": 10, "y": 5}
    variable expresiones = ["2 + 3 * 4", "(2 + 3) * 4", "x + y * 2", "100 / 4 - 5"]
    para e en expresiones {
        escribir("  {e} = {nucleo.evaluar_expresion(e, env)}")
    }

    escribir("")
    escribir("Siguiente paso: compilar el compilador completo en Glifo.")
}
