// Compilador/analizador de Glifo escrito en Glifo (bootstrap self-host)
// Front-end en Glifo: lexer + parser. Verifica/analiza archivos .glf.

importar 'src/glifo/lexer.glf' como lex
importar 'src/glifo/parser.glf' como parser

funcion termina_con_glf(ruta) {
    variable n = longitud(ruta)
    si n < 4 { devuelve falso }
    devuelve texto_de(ruta[n - 4]) + texto_de(ruta[n - 3]) + texto_de(ruta[n - 2]) + texto_de(ruta[n - 1]) == '.glf'
}

funcion unir_ruta(base, nombre) {
    si termina_con(base, '/') { devuelve base + nombre }
    devuelve base + '/' + nombre
}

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

funcion analizar_y_reportar(ruta) {
    variable r = analizar_archivo(ruta)
    escribir('OK  ' + ruta)
    escribir('    tokens=' + texto_de(r['tokens']) + ' ast=' + resumen(r['ast']))
    variable decls = r['declaraciones']
    si longitud(decls) > 0 {
        mutable linea = '    decls: '
        mutable i = 0
        mientras i < longitud(decls) {
            si i > 0 { linea = linea + ', ' }
            linea = linea + texto_de(decls[i])
            i = i + 1
        }
        escribir(linea)
    }
    devuelve verdadero
}

funcion analizar_silencioso(ruta) {
    intentar {
        variable r = analizar_archivo(ruta)
        escribir('OK  ' + ruta + ' (' + texto_de(r['tokens']) + ' tokens, ' + texto_de(longitud(r['declaraciones'])) + ' decls)')
        devuelve verdadero
    } atrapar e {
        escribir('ERR ' + ruta)
        escribir('    ' + texto_de(e))
        devuelve falso
    }
}

funcion recolectar_glf_en_dir(dir) {
    variable archivos = []
    variable entradas = listar_dir(dir)
    para nombre en entradas {
        variable ruta = unir_ruta(dir, texto_de(nombre))
        si es_carpeta(ruta) {
            variable sub = recolectar_glf_en_dir(ruta)
            para s en sub { archivos.agregar(s) }
        } osi termina_con_glf(texto_de(nombre)) {
            archivos.agregar(ruta)
        }
    }
    devuelve archivos
}

funcion verificar_objetivo(objetivo) {
    mutable rutas = []
    si es_carpeta(objetivo) {
        rutas = recolectar_glf_en_dir(objetivo)
    } sino {
        rutas = [objetivo]
    }

    mutable ok = 0
    mutable err = 0
    para ruta en rutas {
        si analizar_silencioso(ruta) {
            ok = ok + 1
        } sino {
            err = err + 1
        }
    }
    escribir('')
    escribir('Resumen: ' + texto_de(ok) + ' OK, ' + texto_de(err) + ' ERR, ' + texto_de(longitud(rutas)) + ' archivos')
    devuelve err
}

funcion principal(args) {
    escribir('Glifo compiler (self-host) - front-end en Glifo')
    escribir('==============================================')

    si es_lista(args) y longitud(args) > 0 {
        variable objetivo = texto_de(args[0])
        si objetivo == '--todo' o objetivo == 'todo' {
            escribir('Modo: verificacion total (ejemplos + std + src/glifo)')
            mutable total_err = 0
            para dir en ['ejemplos', 'std', 'src/glifo'] {
                si existe_archivo(dir) o es_carpeta(dir) {
                    escribir('')
                    escribir('== ' + dir + ' ==')
                    total_err = total_err + verificar_objetivo(dir)
                }
            }
            escribir('')
            si total_err == 0 {
                escribir('RESULTADO: OK (sin errores de front-end)')
            } sino {
                escribir('RESULTADO: ERRORES=' + texto_de(total_err))
            }
            devuelve nulo
        }

        si es_carpeta(objetivo) {
            escribir('Analizando directorio: ' + objetivo)
            verificar_objetivo(objetivo)
            devuelve nulo
        }

        escribir('Analizando: ' + objetivo)
        intentar {
            analizar_y_reportar(objetivo)
            escribir('OK: front-end self-host analizó el archivo.')
        } atrapar e {
            escribir('ERROR: ' + texto_de(e))
        }
        devuelve nulo
    }

    // sin args: demo rápida + sugerencia
    escribir('Analizando: ejemplos/hola.glf')
    intentar {
        analizar_y_reportar('ejemplos/hola.glf')
    } atrapar e {
        escribir('ERROR: ' + texto_de(e))
    }
    escribir('')
    escribir('Tip: glifo ejecutar src/glifo/compilador.glf --todo')
    escribir('     glifo ejecutar src/glifo/compilador.glf ejemplos/')
    escribir('     glifo ejecutar src/glifo/compilador.glf ruta/archivo.glf')
}
