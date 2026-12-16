// Compilador/analizador de Glifo escrito en Glifo (bootstrap self-host)
// Etapa 1: front-end en Glifo (lexer + parser) capaz de analizar programas Glifo.

importar 'src/glifo/lexer.glf' como lex
importar 'src/glifo/parser.glf' como parser

funcion resumen(ast) {
    si ast == nulo { devuelve 'nulo' }
    si no es_mapa(ast) { devuelve texto_de(ast) }
    si contiene(ast, 'kind') {
        variable k = ast['kind']
        si k == 'Programa' { devuelve 'Programa(' + texto_de(longitud(ast['cuerpo'])) + ' sentencias)' }
        si k == 'Funcion' { devuelve 'Funcion ' + texto_de(ast['nombre']) }
        si k == 'Variable' { devuelve 'Variable ' + texto_de(ast['nombre']) }
        si k == 'Estructura' { devuelve 'Estructura ' + texto_de(ast['nombre']) }
        si k == 'Enum' { devuelve 'Enum ' + texto_de(ast['nombre']) }
        si k == 'Importar' { devuelve 'Importar ' + texto_de(ast['ruta']) }
        devuelve texto_de(k)
    }
    devuelve 'mapa'
}

funcion listar_declaraciones(ast) {
    variable nombres = []
    si es_mapa(ast) y contiene(ast, 'cuerpo') y es_lista(ast['cuerpo']) {
        para nodo en ast['cuerpo'] {
            si es_mapa(nodo) y contiene(nodo, 'kind') {
                si nodo['kind'] == 'Funcion' { nombres.agregar('funcion ' + texto_de(nodo['nombre'])) }
                osi nodo['kind'] == 'Estructura' { nombres.agregar('estructura ' + texto_de(nodo['nombre'])) }
                osi nodo['kind'] == 'Enum' { nombres.agregar('enum ' + texto_de(nodo['nombre'])) }
                osi nodo['kind'] == 'Variable' { nombres.agregar('variable ' + texto_de(nodo['nombre'])) }
                osi nodo['kind'] == 'Importar' { nombres.agregar('importar ' + texto_de(nodo['ruta'])) }
                sino { nombres.agregar(texto_de(nodo['kind'])) }
            }
        }
    }
    devuelve nombres
}

funcion analizar_archivo(ruta) {
    variable codigo = leer_archivo(ruta)
    variable tokens = lex.lexear(codigo)
    variable ast = parser.parsear_codigo_fuente(codigo)
    devuelve { 'ruta': ruta, 'tokens': longitud(tokens), 'ast': ast, 'declaraciones': listar_declaraciones(ast) }
}

funcion principal(args) {
    escribir('Glifo compiler (self-host) - front-end en Glifo')
    mutable ruta = 'ejemplos/hola.glf'
    si es_lista(args) y longitud(args) > 0 {
        ruta = texto_de(args[0])
    }
    escribir('Analizando: ' + ruta)
    variable r = analizar_archivo(ruta)
    escribir('Tokens: ' + texto_de(r['tokens']))
    escribir('AST: ' + resumen(r['ast']))
    escribir('Declaraciones:')
    para d en r['declaraciones'] {
        escribir(' - ' + d)
    }
    escribir('OK: front-end self-host analizó el archivo.')
}
