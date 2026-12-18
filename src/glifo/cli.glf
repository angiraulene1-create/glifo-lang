// CLI de Glifo escrita en Glifo (self-host)
// Uso (bootstrap): python3 glifo.py ejecutar src/glifo/cli.glf -- <comando> [args]
// Comandos: ayuda, version, nuevo, tokens, ast, verificar, ejecutar, probar

importar 'src/glifo/lexer.glf' como lex
importar 'src/glifo/parser.glf' como parser
importar 'src/glifo/compilador.glf' como compilador
importar 'src/glifo/interprete.glf' como interp
importar 'src/glifo/pruebas.glf' como pruebas
importar 'src/glifo/verificador.glf' como verificador

funcion version_glifo() {
    devuelve '0.6.0'
}

funcion mostrar_ayuda() {
    escribir('Glifo ' + version_glifo() + ' — lenguaje de programación en español')
    escribir('')
    escribir('Uso:')
    escribir('  glifo ejecutar  <archivo.glf> [args...]   Ejecuta un archivo')
    escribir('  glifo verificar <archivo.glf>             Verifica front-end (self-host)')
    escribir('  glifo probar    <archivo.glf>             Ejecuta pruebas prueba_* (self-host)')
    escribir('  glifo tokens    <archivo.glf>             Muestra tokens')
    escribir('  glifo ast       <archivo.glf>             Muestra AST')
    escribir('  glifo nuevo     <nombre.glf>              Crea archivo plantilla')
    escribir('  glifo version                             Muestra versión')
    escribir('  glifo ayuda                               Muestra esta ayuda')
    escribir('')
    escribir('CLI self-host (en Glifo):')
    escribir('  python3 glifo.py ejecutar src/glifo/cli.glf -- <comando> [args]')
}

funcion cmd_nuevo(nombre) {
    mutable ruta = texto_de(nombre)
    si no termina_con(ruta, '.glf') { ruta = ruta + '.glf' }
    si existe_archivo(ruta) {
        escribir('Ya existe: ' + ruta)
        devuelve 1
    }
    variable plantilla = '// ' + ruta + '\n// Creado con Glifo\n\nfuncion principal() {\n    escribir("Hola desde Glifo")\n}\n'
    escribir_archivo(ruta, plantilla)
    escribir('Creado: ' + ruta)
    devuelve 0
}

funcion cmd_tokens(ruta) {
    variable codigo = leer_archivo(ruta)
    variable tokens = lex.lexear(codigo)
    para t en tokens {
        escribir(texto_de(t.linea) + ':' + texto_de(t.col) + ' ' + texto_de(t.kind) + ' ' + texto_de(t.valor))
    }
    devuelve 0
}

funcion cmd_ast(ruta) {
    variable codigo = leer_archivo(ruta)
    variable ast = parser.parsear_codigo_fuente(codigo)
    escribir(texto_de(ast))
    devuelve 0
}

funcion cmd_verificar(ruta) {
    variable v = verificador.verificar_archivo(ruta)
    variable errs = verificador.reportar(v, ruta)
    si errs > 0 { devuelve 1 }
    devuelve 0
}

funcion cmd_ejecutar(ruta, args_prog) {
    // Ejecuta usando el intérprete self-host en Glifo.
    variable it = interp.nuevo_interprete()
    interp.ent_def(it['global'], '__args__', args_prog)
    variable codigo = leer_archivo(ruta)
    variable ast = parser.parsear_codigo_fuente(codigo)

    variable env = it['global']
    para s en ast['cuerpo'] {
        si es_mapa(s) y contiene(s, 'kind') {
            si s['kind'] == 'Funcion' { it['funcs'][texto_de(s['nombre'])] = s }
            si s['kind'] == 'Estructura' { it['structs'][texto_de(s['nombre'])] = s }
        }
    }
    para s en ast['cuerpo'] {
        si es_mapa(s) y contiene(s, 'kind') {
            si s['kind'] != 'Funcion' {
                interp.eval_sent(it, s, env)
            }
        } sino {
            interp.eval_sent(it, s, env)
        }
    }
    si contiene(it['funcs'], 'principal') {
        variable fnode = it['funcs']['principal']
        variable params = fnode['params']
        si longitud(params) >= 1 {
            interp.llamar_funcion_nodo(it, fnode, [args_prog], [], it['global'], nulo)
        } sino {
            interp.llamar_funcion(it, 'principal', [], env)
        }
    }
    devuelve 0
}

funcion cmd_probar(ruta) {
    escribir('Ejecutando pruebas: ' + ruta)
    variable fallos = pruebas.correr_pruebas_archivo(ruta)
    si fallos > 0 { escribir('RESULTADO: FALLO'); devuelve 1 }
    escribir('RESULTADO: OK')
    devuelve 0
}

funcion principal(args) {
    si no es_lista(args) o longitud(args) == 0 {
        mostrar_ayuda()
        devuelve 0
    }

    mutable i = 0
    si longitud(args) > 0 y texto_de(args[0]) == '--' { i = 1 }
    si i >= longitud(args) {
        mostrar_ayuda()
        devuelve 0
    }

    variable cmd = texto_de(args[i])
    mutable rest = []
    mutable j = i + 1
    mientras j < longitud(args) {
        rest.agregar(args[j])
        j = j + 1
    }

    si cmd == 'ayuda' o cmd == 'help' o cmd == '--help' o cmd == '-h' {
        mostrar_ayuda()
        devuelve 0
    }
    si cmd == 'version' o cmd == '--version' o cmd == '-v' {
        escribir('Glifo ' + version_glifo())
        devuelve 0
    }
    si cmd == 'nuevo' o cmd == 'new' {
        variable nombre = 'hola.glf'
        si longitud(rest) > 0 { nombre = texto_de(rest[0]) }
        devuelve cmd_nuevo(nombre)
    }
    si cmd == 'tokens' {
        si longitud(rest) < 1 { escribir('Falta el archivo .glf'); devuelve 1 }
        devuelve cmd_tokens(texto_de(rest[0]))
    }
    si cmd == 'ast' {
        si longitud(rest) < 1 { escribir('Falta el archivo .glf'); devuelve 1 }
        devuelve cmd_ast(texto_de(rest[0]))
    }
    si cmd == 'verificar' o cmd == 'check' {
        si longitud(rest) < 1 { escribir('Falta el archivo .glf'); devuelve 1 }
        devuelve cmd_verificar(texto_de(rest[0]))
    }
    si cmd == 'probar' o cmd == 'test' {
        si longitud(rest) < 1 { escribir('Falta el archivo .glf'); devuelve 1 }
        devuelve cmd_probar(texto_de(rest[0]))
    }
    si cmd == 'ejecutar' o cmd == 'run' {
        si longitud(rest) < 1 { escribir('Falta el archivo .glf'); devuelve 1 }
        variable ruta = texto_de(rest[0])
        mutable args_prog = []
        mutable k = 1
        mientras k < longitud(rest) {
            args_prog.agregar(rest[k])
            k = k + 1
        }
        devuelve cmd_ejecutar(ruta, args_prog)
    }

    si termina_con(cmd, '.glf') {
        devuelve cmd_ejecutar(cmd, rest)
    }

    escribir('Comando no reconocido: ' + cmd)
    mostrar_ayuda()
    devuelve 1
}
