// Runner de pruebas en Glifo (self-host, experimental)
// Uso: glifo ejecutar src/glifo/pruebas.glf -- ejemplos/prueba.glf

importar 'src/glifo/parser.glf' como parser
importar 'src/glifo/interprete.glf' como interp

funcion empieza_con_texto(t, pref) {
    variable s = texto_de(t)
    variable p = texto_de(pref)
    si longitud(s) < longitud(p) { devuelve falso }
    mutable i = 0
    mientras i < longitud(p) {
        si s[i] != p[i] { devuelve falso }
        i = i + 1
    }
    devuelve verdadero
}

funcion correr_pruebas_archivo(ruta) {
    variable it = interp.nuevo_interprete()
    variable codigo = leer_archivo(ruta)
    variable ast = parser.parsear_codigo_fuente(codigo)

    // Registrar decls sin auto-ejecutar principal()
    variable env = it['global']
    para s en ast['cuerpo'] {
        si es_mapa(s) y contiene(s, 'kind') {
            si s['kind'] == 'Funcion' { it['funcs'][texto_de(s['nombre'])] = s }
            si s['kind'] == 'Estructura' { it['structs'][texto_de(s['nombre'])] = s }
        }
    }
    para s en ast['cuerpo'] {
        si es_mapa(s) y contiene(s, 'kind') {
            si s['kind'] != 'Funcion' y s['kind'] != 'Estructura' y s['kind'] != 'Enum' y s['kind'] != 'Importar' y s['kind'] != 'DesdeImportar' y s['kind'] != 'TipoAlias' {
                interp.eval_sent(it, s, env)
            }
        }
    }

    mutable total = 0
    mutable ok = 0
    mutable fallos = 0

    para nombre en claves(it['funcs']) {
        si empieza_con_texto(nombre, 'prueba_') {
            total = total + 1
            intentar {
                interp.llamar_funcion(it, texto_de(nombre), [], it['global'])
                ok = ok + 1
                escribir('  [OK] ' + texto_de(nombre))
            } atrapar e {
                fallos = fallos + 1
                escribir('  [FALLO] ' + texto_de(nombre) + ': ' + texto_de(e))
            }
        }
    }

    escribir('')
    escribir('Pruebas: ' + texto_de(ok) + '/' + texto_de(total) + ' pasaron, ' + texto_de(fallos) + ' fallaron')
    devuelve fallos
}

funcion principal(args) {
    mutable ruta = 'ejemplos/prueba.glf'
    si es_lista(args) y longitud(args) > 0 { ruta = texto_de(args[0]) }
    escribir('Ejecutando pruebas: ' + ruta)
    variable fallos = correr_pruebas_archivo(ruta)
    si fallos > 0 { escribir('RESULTADO: FALLO') }
    sino { escribir('RESULTADO: OK') }
}
