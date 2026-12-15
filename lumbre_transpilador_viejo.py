#!/usr/bin/env python3
"""
Lumbre - prototipo de lenguaje de programación en español.
Transpila .lum a Python y lo ejecuta.

Uso:
  python3 lumbre.py ejecutar archivo.lum
  python3 lumbre.py compilar archivo.lum   # genera archivo.py
  python3 lumbre.py repl
"""
from __future__ import annotations

import re
import sys
import os
import traceback
from dataclasses import dataclass, field
from typing import List, Optional


# ---------------------------
# Utilidades de texto
# ---------------------------

def proteger_textos(linea: str, placeholders: list[str]) -> str:
    """Reemplaza literales de cadena por placeholders para no tocarlos al transformar."""
    out = []
    i = 0
    n = len(linea)
    while i < n:
        c = linea[i]
        if c in ('"', "'"):
            q = c
            j = i + 1
            buf = [q]
            # triple quote
            triple = linea.startswith(q * 3, i)
            if triple:
                buf = [q * 3]
                j = i + 3
                end = q * 3
                while j < n and not linea.startswith(end, j):
                    buf.append(linea[j])
                    j += 1
                if j < n:
                    buf.append(end)
                    j += 3
                s = ''.join(buf)
                ph = f"__STR{len(placeholders)}__"
                placeholders.append(s)
                out.append(ph)
                i = j
                continue
            while j < n:
                ch = linea[j]
                buf.append(ch)
                if ch == '\\':
                    if j + 1 < n:
                        j += 1
                        buf.append(linea[j])
                    j += 1
                    continue
                if ch == q:
                    j += 1
                    break
                j += 1
            s = ''.join(buf)
            ph = f"__STR{len(placeholders)}__"
            placeholders.append(s)
            out.append(ph)
            i = j
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def restaurar_textos(linea: str, placeholders: list[str]) -> str:
    for idx, s in enumerate(placeholders):
        linea = linea.replace(f"__STR{idx}__", s)
    return linea


def convertir_cadena_interp(s: str) -> str:
    """Convierte interpolación {expr} estilo Lumbre a f-string de Python.
    Solo para cadenas con comillas dobles simples (no triples)."""
    if len(s) >= 6 and ((s.startswith('"""') and s.endswith('"""')) or (s.startswith("'''") and s.endswith("'''"))):
        inner = s[3:-3]
        if '{' in inner:
            # Escapar llaves literales que no sean interpolación es complejo;
            # heurística: convertir {expr} en {expr} dentro de f-string.
            inner = inner.replace('{', '{').replace('}', '}')
            # Proteger {{ y }} ya escapadas no aplica aquí.
            return 'f"""' + inner + '"""'
        return s
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        inner = s[1:-1]
        if '{' in inner:
            # Convertir interpolaciones { ... } a f-string
            # Escapar llaves literales no usadas como interpolación: heurística simple
            # Primero escapamos llaves dobles existentes
            # Luego detectamos { ... } equilibrados
            result = []
            i = 0
            while i < len(inner):
                if inner[i] == '{':
                    # leer hasta }
                    depth = 1
                    j = i + 1
                    expr = []
                    in_str = None
                    while j < len(inner) and depth > 0:
                        ch = inner[j]
                        if in_str:
                            expr.append(ch)
                            if ch == '\\' and j + 1 < len(inner):
                                j += 1
                                expr.append(inner[j])
                            elif ch == in_str:
                                in_str = None
                        else:
                            if ch in ('"', "'"):
                                in_str = ch
                                expr.append(ch)
                            elif ch == '{':
                                depth += 1
                                expr.append(ch)
                            elif ch == '}':
                                depth -= 1
                                if depth > 0:
                                    expr.append(ch)
                            else:
                                expr.append(ch)
                        j += 1
                    if depth == 0:
                        expr_str = ''.join(expr)
                        # traducir la expresión interna también
                        expr_str = traducir_expresion(expr_str)
                        result.append('{' + expr_str + '}')
                        i = j
                    else:
                        result.append('{{')
                        i += 1
                elif inner[i] == '}':
                    result.append('}}')
                    i += 1
                else:
                    result.append(inner[i])
                    i += 1
            return 'f"' + ''.join(result) + '"'
    return s

# ---------------------------
# Traducción de expresiones
# ---------------------------

REEMPLAZOS_EXPR = [
    # operadores lógicos / palabras (no reemplazar cuando son nombre de arg/variable: seguido de = o :)
    (r'(?<!\.)\bverdadero\b', 'True'),
    (r'(?<!\.)\bfalso\b', 'False'),
    (r'(?<!\.)\bnulo\b', 'None'),
    (r'(?<!\.)\bNada\b', 'None'),
    (r'(?<!\.)\by\b(?!\s*[:=])', 'and'),
    (r'(?<!\.)\bo\b(?!\s*[:=])', 'or'),
    (r'(?<!\.)\bno\b(?!\s*[:=])', 'not'),
    (r'(?<!\.)\ben\b(?!\s*[:=])', 'in'),
]

TIPOS_MAP = {
    'entero': 'int',
    'entero64': 'int',
    'entero32': 'int',
    'decimal': 'float',
    'decimal32': 'float',
    'texto': 'str',
    'logico': 'bool',
    'byte': 'int',
    'lista': 'list',
    'mapa': 'dict',
    'conjunto': 'set',
    'opcion': 'Optional',
    'resultado': 'object',
    'cualquiera': 'object',
    'dinamico': 'object',
}


def traducir_tipo(t: str) -> str:
    t = t.strip()
    if not t:
        return ''
    # genéricos T<U, V>
    m = re.match(r'^([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ]*)\s*<(.*)>$', t)
    if m:
        base = m.group(1)
        args = split_args(m.group(2))
        base_py = TIPOS_MAP.get(base, base)
        if base_py == 'Optional':
            inner = traducir_tipo(args[0]) if args else 'object'
            return f'Optional[{inner}]'
        if base == 'resultado':
            return 'object'
        args_py = ', '.join(traducir_tipo(a) for a in args)
        return f'{base_py}[{args_py}]'
    # union A | B
    if '|' in t:
        parts = [traducir_tipo(p) for p in t.split('|')]
        return ' | '.join(parts)
    # opcion abreviada T?
    if t.endswith('?'):
        return f'Optional[{traducir_tipo(t[:-1])}]'
    return TIPOS_MAP.get(t, t)


def split_args(s: str) -> List[str]:
    args = []
    depth = 0
    current = []
    for ch in s:
        if ch in '<([':
            depth += 1
        elif ch in '>)]':
            depth -= 1
        if ch == ',' and depth == 0:
            args.append(''.join(current).strip())
            current = []
        else:
            current.append(ch)
    if current:
        args.append(''.join(current).strip())
    return [a for a in args if a]


def traducir_expresion(expr: str) -> str:
    if expr is None:
        return expr
    e = expr.strip()
    if not e:
        return e
    # proteger textos
    ph: list[str] = []
    e = proteger_textos(e, ph)

    # lambdas fn(a, b) => expr  o fn(a, b) -> expr
    def repl_fn(m):
        args = m.group(1).strip()
        body = m.group(2).strip()
        return f'(lambda {args}: {traducir_expresion(body)})'
    e = re.sub(r'\bfn\s*\(([^)]*)\)\s*(?:=>|->)\s*(.+)$', repl_fn, e)

    # Algo(x) -> x, Nada -> None
    e = re.sub(r'\bAlgo\s*\(', '(', e)

    # nuevo canal(...) -> nuevo_canal(...)
    e = re.sub(r'\bnuevo\s+canal\s*\(([^)]*)\)', r'nuevo_canal(\1)', e)
    e = re.sub(r'\bnuevo\s+canal\s*<[^>]+>\s*\(([^)]*)\)', r'nuevo_canal(\1)', e)
    # nuevo X(args) -> X(args)
    e = re.sub(r'\bnuevo\s+', '', e)

    # esperar expr -> await expr
    e = re.sub(r'(?<![\w.])esperar\s+', 'await ', e)

    # intentar expr?  -> expr  (simplificado; propagación real requiere más infra)
    e = re.sub(r'\?(\s*(?:\n|$))', r'\1', e)
    e = re.sub(r'\?', '', e)  # fallback

    # .longitud() -> len()  (manejo simple post)
    # rangos  a..=b  y a..b
    e = re.sub(r'(\b[\w\)\]]+)\s*\.\.=\s*([\w\(\)\[\]\.]+)', r'range(\1, \2 + 1)', e)
    e = re.sub(r'(\b[\w\)\]]+)\s*\.\.\s*([\w\(\)\[\]\.]+)', r'range(\1, \2)', e)

    # (no convertir = a == en expresiones generales; rompe named args)

    # palabras clave
    for pat, rep in REEMPLAZOS_EXPR:
        e = re.sub(pat, rep, e)
    # operadores estilo C/JS
    e = e.replace('&&', ' and ')
    e = e.replace('||', ' or ')
    e = re.sub(r'!(?!=)', ' not ', e)

    # métodos comunes
    e = re.sub(r'([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.\[\]\(\)\"\']*)\.longitud\s*\(\s*\)', r'len(\1)', e)
    e = e.replace('.agregar(', '.append(')
    e = e.replace('.agregar_final(', '.append(')
    e = e.replace('.quitar(', '.remove(')
    e = e.replace('.contiene(', '.__contains__(')
    e = e.replace('.claves()', '.keys()')
    e = e.replace('.valores()', '.values()')
    e = e.replace('.mayusculas()', '.upper()')
    e = e.replace('.minusculas()', '.lower()')
    e = e.replace('.recortar()', '.strip()')
    e = e.replace('.dividir(', '.split(')
    e = e.replace('.unir(', '.join(')
    e = e.replace('.reemplazar(', '.replace(')
    e = e.replace('.empieza_con(', '.startswith(')
    e = e.replace('.termina_con(', '.endswith(')

    # len(x.longitud()) fix: restaurar patrón manual
    # convertir x.longitud() -> len(x) mejor
    # (ya quitamos .longitud() arriba de forma ingenua; arreglar)
    # mejor rehacer:
    # (no hacemos nada especial aquí)

    # canal <- valor  y  <-canal
    e = re.sub(r'<-\s*([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.]*)', r'__recv__(\1)', e)

    # restaurar textos e interpolaciones
    for i, s in enumerate(ph):
        if s.startswith('"') and not s.startswith('"""'):
            s2 = convertir_cadena_interp(s)
            e = e.replace(f"__STR{i}__", s2)
        elif s.startswith('"""') or s.startswith("'''"):
            # triple con interpolación simple
            if '{' in s:
                inner = s[3:-3]
                e = e.replace(f"__STR{i}__", 'f"""' + inner + '"""')
            else:
                e = e.replace(f"__STR{i}__", s)
        else:
            e = e.replace(f"__STR{i}__", s)
    return e


def traducir_expresion_pura(expr: str) -> str:
    """Traduce expresión pero NO convierte = en == (para asignaciones)."""
    if expr is None:
        return expr
    e = expr.strip()
    if not e:
        return e
    ph: list[str] = []
    e = proteger_textos(e, ph)

    # lambdas
    def repl_fn(m):
        args = m.group(1).strip()
        body = m.group(2).strip()
        return f'(lambda {args}: {traducir_expresion_pura(body)})'
    e = re.sub(r'\bfn\s*\(([^)]*)\)\s*(?:=>|->)\s*(.+)$', repl_fn, e)

    e = re.sub(r'\bAlgo\s*\(', '(', e)
    e = re.sub(r'\bnuevo\s+canal\s*\(([^)]*)\)', r'nuevo_canal(\1)', e)
    e = re.sub(r'\bnuevo\s+canal\s*<[^>]+>\s*\(([^)]*)\)', r'nuevo_canal(\1)', e)
    e = re.sub(r'\bnuevo\s+', '', e)
    # esperar expr -> await expr
    e = re.sub(r'(?<![\w.])esperar\s+', 'await ', e)
    # rangos
    e = re.sub(r'(\b[\w\)\]]+)\s*\.\.=\s*([\w\(\)\[\]\.]+)', r'range(\1, (\2) + 1)', e)
    e = re.sub(r'(\b[\w\)\]]+)\s*\.\.\s*([\w\(\)\[\]\.]+)', r'range(\1, \2)', e)

    for pat, rep in REEMPLAZOS_EXPR:
        e = re.sub(pat, rep, e)
    # operadores estilo C/JS
    e = e.replace('&&', ' and ')
    e = e.replace('||', ' or ')
    e = re.sub(r'!(?!=)', ' not ', e)

    e = re.sub(r'([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.\[\]\(\)\"\']*)\.longitud\s*\(\s*\)', r'len(\1)', e)
    e = e.replace('.agregar(', '.append(')
    e = e.replace('.quitar(', '.remove(')
    e = e.replace('.claves()', '.keys()')
    e = e.replace('.valores()', '.values()')
    e = e.replace('.mayusculas()', '.upper()')
    e = e.replace('.minusculas()', '.lower()')
    e = e.replace('.recortar()', '.strip()')
    e = e.replace('.dividir(', '.split(')
    e = e.replace('.unir(', '.join(')
    e = e.replace('.reemplazar(', '.replace(')
    e = e.replace('.empieza_con(', '.startswith(')
    e = e.replace('.termina_con(', '.endswith(')
    e = e.replace('.incluye(', '.__contains__(')
    e = e.replace('.contiene(', '.__contains__(')

    e = re.sub(r'<-\s*([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.]*)', r'__recv__(\1)', e)

    for i, s in enumerate(ph):
        if s.startswith('"') and not s.startswith('"""'):
            s2 = convertir_cadena_interp(s)
            e = e.replace(f"__STR{i}__", s2)
        elif s.startswith('"""') or s.startswith("'''"):
            if '{' in s[3:-3]:
                inner = s[3:-3]
                e = e.replace(f"__STR{i}__", 'f"""' + inner + '"""')
            else:
                e = e.replace(f"__STR{i}__", s)
        else:
            e = e.replace(f"__STR{i}__", s)
    return e

# ---------------------------
# Transpilador
# ---------------------------

@dataclass
class Transpilador:
    indent: int = 0
    salida: List[str] = field(default_factory=list)
    en_clase: Optional[str] = None
    en_enum: Optional[str] = None
    enum_count: int = 0
    asincrono_stack: List[bool] = field(default_factory=list)
    lineas: List[str] = field(default_factory=list)
    i: int = 0
    brace_depth: int = 0  # depth inside open parens/brackets/braces within expressions

    def emit(self, texto: str = ''):
        if texto == '':
            self.salida.append('')
        else:
            self.salida.append('    ' * self.indent + texto)

    def push(self):
        self.indent += 1

    def pop(self):
        self.indent = max(0, self.indent - 1)

    def _balance_delta(self, linea: str) -> int:
        ph: list[str] = []
        s = proteger_textos(linea, ph)
        # quitar comentarios
        if '//' in s:
            s = s[:s.find('//')]
        if '#' in s:
            s = s[:s.find('#')]
        opens = s.count('(') + s.count('[') + s.count('{')
        closes = s.count(')') + s.count(']') + s.count('}')
        return opens - closes

    def _juntar_lineas_continuacion(self) -> str:
        # junta líneas mientras haya paréntesis/corchetes/llaves sin cerrar
        # pero NO junta cuando la línea termina con '{' que abre bloque de control/decl
        linea = self.lineas[self.i]
        stripped = self.strip_comment(linea).strip()
        # si es una declaración/bloque que abre con {, no juntar
        if stripped.endswith('{'):
            # pero verificar que no sea un literal de diccionario en asignación?
            # heurística: si parece "variable x = {" o "x = {" o termina en "= {"
            # y la línea tiene '= {' entonces es literal, hay que juntar
            pass
        delta = self._balance_delta(linea)
        if delta <= 0:
            return linea
        # ver si es un bloque estructural (funcion/si/mientras/para/estructura/etc)
        # esos se manejan por el parser normal
        ph: list[str] = []
        s = proteger_textos(stripped, ph)
        # si abre bloque estructural, no juntar
        abre_bloque = False
        kw_bloque = ('funcion ', 'si ', 'mientras ', 'para ', 'repetir', 'coincide ', 'segun ',
                     'estructura ', 'enumeracion ', 'interfaz ', 'rasgo ', 'clase ',
                     'intentar', 'atrapar', 'capturar', 'excepto', 'finalmente', 'sino',
                     'asincrono funcion', 'asincrona funcion', 'vista ', 'componente ', 'estilo ', 'sombreador ')
        for kw in kw_bloque:
            if s.startswith(kw) or s.startswith('} ' + kw):
                abre_bloque = True
                break
        if s == '{' or s.endswith('{') and abre_bloque:
            return linea
        # si termina con { pero es una asignación tipo "x = {" o "return {", juntar
        # juntar líneas hasta balancear
        partes = [linea.rstrip()]
        j = self.i + 1
        bal = delta
        while j < len(self.lineas) and bal > 0:
            sig = self.lineas[j]
            partes.append(sig.strip())
            bal += self._balance_delta(sig)
            j += 1
        if j > self.i + 1:
            self.i = j - 1
            return ' '.join(partes)
        return linea

    def traducir(self, codigo: str) -> str:
        self.salida = []
        self.indent = 0
        self.en_clase = None
        self.en_enum = None
        self.enum_count = 0
        self.asincrono_stack = []
        # normalizar saltos
        codigo = codigo.replace('\r\n', '\n').replace('\r', '\n')
        lineas = codigo.split('\n')
        # shebang
        if lineas and lineas[0].startswith('#!'):
            lineas[0] = ''
        self.lineas = lineas
        self.i = 0

        self.emit_preludio()
        while self.i < len(self.lineas):
            linea = self._juntar_lineas_continuacion()
            self.procesar_linea(linea)
            self.i += 1

        self.emit_main_guard()
        return '\n'.join(self.salida) + '\n'

    def emit_preludio(self):
        self.emit("from __future__ import annotations")
        self.emit("from dataclasses import dataclass, field")
        self.emit("from typing import Any, Optional, Union, List, Dict, Set, Callable")
        self.emit("from enum import Enum, auto")
        self.emit("import asyncio")
        self.emit("import json as _json")
        self.emit("import sys as _sys")
        self.emit("")
        self.emit("# --- utilidades runtime de Lumbre ---")
        self.emit("def imprimir(*args, **kw):")
        self.push()
        self.emit("print(*args, **kw)")
        self.pop()
        self.emit("")
        self.emit("def leer_texto(prompt=''):")
        self.push()
        self.emit("return input(prompt)")
        self.pop()
        self.emit("")
        self.emit("def longitud(x):")
        self.push()
        self.emit("return len(x)")
        self.pop()
        self.emit("")
        self.emit("def rango(*a):")
        self.push()
        self.emit("return range(*a)")
        self.pop()
        self.emit("")
        self.emit("def tipo_de(x):")
        self.push()
        self.emit("return type(x).__name__")
        self.pop()
        self.emit("")
        self.emit("def afirmar(cond, msg='Afirmación fallida'):")
        self.push()
        self.emit("if not cond:")
        self.push()
        self.emit("raise AssertionError(msg)")
        self.pop()
        self.pop()
        self.emit("")
        self.emit("class _Resultado:")
        self.push()
        self.emit("def __init__(self, ok, valor):")
        self.push()
        self.emit("self.ok = ok")
        self.emit("self.valor = valor")
        self.emit("self.error = None if ok else valor")
        self.pop()
        self.emit("def __repr__(self):")
        self.push()
        self.emit("return f'Bien({self.valor!r})' if self.ok else f'Error({self.valor!r})'")
        self.pop()
        self.emit("def es_bien(self): return self.ok")
        self.emit("def es_error(self): return not self.ok")
        self.emit("def desenvolver(self):")
        self.push()
        self.emit("if not self.ok: raise RuntimeError(self.valor)")
        self.emit("return self.valor")
        self.pop()
        self.pop()
        self.emit("")
        self.emit("def Bien(valor=None): return _Resultado(True, valor)")
        self.emit("def Error(valor=None): return _Resultado(False, valor)")
        self.emit("")
        self.emit("class _Canal:")
        self.push()
        self.emit("def __init__(self, capacidad=0):")
        self.push()
        self.emit("import queue")
        self.emit("self._q = queue.Queue(maxsize=capacidad)")
        self.pop()
        self.emit("def enviar(self, v): self._q.put(v)")
        self.emit("def recibir(self): return self._q.get()")
        self.emit("def cerrar(self): pass")
        self.pop()
        self.emit("")
        self.emit("def nuevo_canal(capacidad=0): return _Canal(capacidad)")
        self.emit("")
        self.emit("def __recv__(canal):")
        self.push()
        self.emit("return canal.recibir()")
        self.pop()
        self.emit("")
        self.emit("def lanzar(fn, *args, **kw):")
        self.push()
        self.emit("import threading")
        self.emit("t = threading.Thread(target=fn, args=args, kwargs=kw, daemon=True)")
        self.emit("t.start()")
        self.emit("return t")
        self.pop()
        self.emit("")
        self.emit("def dormir(segundos):")
        self.push()
        self.emit("import time; time.sleep(segundos)")
        self.pop()
        self.emit("")
        self.emit("def a_json(obj):")
        self.push()
        self.emit("return _json.dumps(obj, ensure_ascii=False, indent=2)")
        self.pop()
        self.emit("")
        self.emit("def desde_json(texto):")
        self.push()
        self.emit("return _json.loads(texto)")
        self.pop()
        self.emit("")
        self.emit("def mapear(fn, sec): return list(map(fn, sec))")
        self.emit("def filtrar(fn, sec): return list(filter(fn, sec))")
        self.emit("def reducir(fn, sec, inicial=None):")
        self.push()
        self.emit("from functools import reduce as _reduce")
        self.emit("return _reduce(fn, sec) if inicial is None else _reduce(fn, sec, inicial)")
        self.pop()
        self.emit("")
        self.emit("def ordenar(sec, clave=None, reverso=False): return sorted(sec, key=clave, reverse=reverso)")
        self.emit("def sumar_lista(sec): return sum(sec)")
        self.emit("def maximo(*a): return max(*a)")
        self.emit("def minimo(*a): return min(*a)")
        self.emit("def absoluto(x): return abs(x)")
        self.emit("def redondear(x, n=0): return round(x, n)")
        self.emit("def entero_de(x): return int(x)")
        self.emit("def decimal_de(x): return float(x)")
        self.emit("def texto_de(x): return str(x)")
        self.emit("def lista_de(x): return list(x)")
        self.emit("def mapa_de(x): return dict(x)")
        self.emit("def claves(m): return list(m.keys()) if isinstance(m, dict) else m.keys()")
        self.emit("def valores(m): return list(m.values()) if isinstance(m, dict) else m.values()")
        self.emit("")
        self.emit("def leer_archivo(ruta, codificacion='utf-8'):")
        self.push()
        self.emit("with open(ruta, 'r', encoding=codificacion) as f: return f.read()")
        self.pop()
        self.emit("")
        self.emit("def escribir_archivo(ruta, contenido, codificacion='utf-8'):")
        self.push()
        self.emit("with open(ruta, 'w', encoding=codificacion) as f: f.write(contenido)")
        self.pop()
        self.emit("")
        self.emit("def existe_archivo(ruta):")
        self.push()
        self.emit("import os as _os; return _os.path.exists(ruta)")
        self.pop()
        self.emit("")
        self.emit("def entrada(prompt=''): return input(prompt)")
        self.emit("")
        self.emit("def algun(sec): return any(sec)")
        self.emit("def todos(sec): return all(sec)")
        self.emit("def enumerar(sec, inicio=0): return enumerate(sec, inicio)")
        self.emit("def emparejar(*secs): return zip(*secs)")
        self.emit("")
        self.emit("# --- fin prelude ---")
        self.emit("")

    def emit_main_guard(self):
        # si hay funcion principal, la llamamos
        src = '\n'.join(self.salida)
        es_async = re.search(r'^async def principal\s*\(', src, re.MULTILINE)
        es_sync = re.search(r'^def principal\s*\(', src, re.MULTILINE)
        if es_async or es_sync:
            self.emit("")
            self.emit("if __name__ == '__main__':")
            self.push()
            if es_async:
                self.emit("asyncio.run(principal())")
            else:
                self.emit("principal()")
            self.pop()

    # ---------- parsing helpers ----------

    def linea_actual(self) -> str:
        if self.i < len(self.lineas):
            return self.lineas[self.i]
        return ''

    def peek(self, offset=1) -> str:
        j = self.i + offset
        if j < len(self.lineas):
            return self.lineas[j]
        return ''

    def strip_comment(self, linea: str) -> str:
        # quitar // y # comentarios (respetando strings)
        ph: list[str] = []
        s = proteger_textos(linea, ph)
        # comentario //
        idx = s.find('//')
        if idx >= 0:
            s = s[:idx]
        # comentario # (estilo Python), pero no shebang en primera línea manejada afuera
        idx2 = s.find('#')
        if idx2 >= 0:
            s = s[:idx2]
        s = restaurar_textos(s, ph)
        return s.rstrip()

    def contar_llaves(self, linea: str) -> int:
        ph: list[str] = []
        s = proteger_textos(linea, ph)
        return s.count('{') - s.count('}')

    def extraer_bloque_en_linea(self, linea: str):
        """Devuelve (antes, dentro_o_None, despues_flag) para una línea con { }"""
        ph: list[str] = []
        s = proteger_textos(linea, ph)
        if '{' in s:
            idx = s.find('{')
            antes = restaurar_textos(s[:idx], ph).rstrip()
            resto = s[idx+1:]
            # ver si cierra en la misma línea
            depth = 1
            j = 0
            while j < len(resto):
                if resto[j] == '{':
                    depth += 1
                elif resto[j] == '}':
                    depth -= 1
                    if depth == 0:
                        dentro = restaurar_textos(resto[:j], ph).strip()
                        despues = restaurar_textos(resto[j+1:], ph).strip()
                        return antes, dentro, despues, True
                j += 1
            # no cierra en misma línea
            dentro = restaurar_textos(resto, ph)
            return antes, dentro, '', False
        return restaurar_textos(s, ph), None, '', False

    def procesar_linea(self, linea_raw: str):
        linea = self.strip_comment(linea_raw)
        stripped = linea.strip()

        if stripped == '':
            # no emitir líneas vacías en exceso
            if self.salida and self.salida[-1] != '':
                self.emit('')
            return

        # cierre de bloque
        if stripped == '}' or stripped == '};':
            if self.en_enum and self.indent == 1:
                self.en_enum = None
            self.pop()
            return
        if stripped.startswith('} sino') or stripped.startswith('} sino si') or stripped.startswith('} osi'):
            # manejar en flujo de if
            self.pop()
            self._procesar_sino(stripped)
            return
        if stripped.startswith('} atrapar') or stripped.startswith('} capturar') or stripped.startswith('} excepto'):
            self.pop()
            self._procesar_atrapar(stripped)
            return
        if stripped.startswith('} finalmente'):
            self.pop()
            self.emit('finally:')
            if stripped.endswith('{'):
                self.push()
            return

        # sino / osi en línea propia (después de cerrar bloque en línea anterior)
        if stripped == 'sino {' or stripped == 'sino{' or stripped == 'sino' or stripped == 'de lo contrario {' or stripped == 'de lo contrario':
            self.emit('else:')
            self.push()
            return
        if stripped.startswith('sino si ') or stripped.startswith('osi ') or stripped.startswith('o si '):
            # elif en línea propia
            self._procesar_sino_inline(stripped)
            return
        if stripped.startswith('sino {') :
            self.emit('else:')
            self.push()
            return
        if stripped.startswith('atrapar ') or stripped.startswith('capturar ') or stripped.startswith('excepto '):
            # puede venir tras } en línea previa ya poppeada
            self._procesar_atrapar(stripped)
            return
        if stripped == 'finalmente {' or stripped == 'finalmente{':
            self.emit('finally:')
            self.push()
            return

        # cierre de paréntesis/línea suelta
        if stripped == '{':
            self.push()
            return

        # directivas / decoradores simples
        if stripped.startswith('@'):
            self.emit(stripped)  # dejar como decorador python si coincide
            return

        # importaciones
        if stripped.startswith('importar '):
            self._procesar_importar(stripped)
            return
        if stripped.startswith('desde '):
            self._procesar_desde(stripped)
            return
        if stripped.startswith('modulo '):
            mod = stripped[len('modulo '):].strip().rstrip(';')
            mod = mod.replace('::', '.')
            self.emit(f'# modulo: {mod}')
            return
        if stripped.startswith('externo '):
            self.emit(f'# {stripped}')
            return

        # estructura
        if stripped.startswith('estructura ') or stripped.startswith('clase '):
            stripped2 = stripped.replace('clase ', 'estructura ', 1)
            self._procesar_estructura(stripped2)
            return

        # enumeracion
        if stripped.startswith('enumeracion '):
            self._procesar_enumeracion(stripped)
            return

        # interfaz / rasgo -> clase base
        if stripped.startswith('interfaz ') or stripped.startswith('rasgo '):
            self._procesar_interfaz(stripped)
            return

        # tipo alias
        if stripped.startswith('tipo '):
            m = re.match(r'tipo\s+(\w+)\s*=\s*(.+)', stripped)
            if m:
                nombre = m.group(1)
                valor = traducir_tipo(m.group(2).rstrip(';'))
                self.emit(f'{nombre} = {valor}')
            return

        # funcion
        if (stripped.startswith('funcion ') or stripped.startswith('asincrono funcion ') or stripped.startswith('asincrona funcion ')
            or stripped.startswith('func ') or stripped.startswith('asincrono func ')):
            s2 = stripped.replace('asincrono func ', 'asincrono funcion ', 1).replace('func ', 'funcion ', 1)
            self._procesar_funcion(s2)
            return

        # vista / componente / estilo / sombreador -> bloques declarativos (se capturan como data)
        if stripped.startswith('vista ') or stripped.startswith('componente ') or stripped.startswith('estilo ') or stripped.startswith('sombreador '):
            self._procesar_bloque_declarativo(stripped)
            return

        # control de flujo
        if stripped.startswith('si '):
            self._procesar_si(stripped)
            return
        if stripped.startswith('mientras '):
            self._procesar_mientras(stripped)
            return
        if stripped.startswith('para cada '):
            self._procesar_para(stripped.replace('para cada ', 'para ', 1))
            return
        if stripped.startswith('para '):
            self._procesar_para(stripped)
            return
        if stripped.startswith('repetir'):
            self._procesar_repetir(stripped)
            return
        if stripped.startswith('coincide '):
            self._procesar_coincide(stripped)
            return
        if stripped.startswith('caso '):
            # caso fuera de coincide (p.ej. dentro de segun)
            self._procesar_caso_suelto(stripped)
            return
        if stripped.startswith('segun '):
            self._procesar_segun(stripped)
            return
        if stripped.startswith('intentar'):
            self._procesar_intentar(stripped)
            return
        if stripped.startswith('atrapar ') or stripped.startswith('capturar '):
            self._procesar_atrapar(stripped)
            return
        if stripped.startswith('finalmente'):
            self.emit('finally:')
            if stripped.endswith('{'):
                self.push()
            return

        # retorno / control
        if stripped.startswith('devuelve ') or stripped == 'devuelve' or stripped.startswith('retornar ') or stripped == 'retornar':
            kw = 'devuelve' if stripped.startswith('devuelve') else 'retornar'
            expr = stripped[len(kw):].strip().rstrip(';')
            if expr:
                self.emit(f'return {traducir_expresion_pura(expr)}')
            else:
                self.emit('return')
            return
        if stripped == 'romper' or stripped == 'romper;':
            self.emit('break')
            return
        if stripped == 'continuar' or stripped == 'continuar;':
            self.emit('continue')
            return
        if stripped == 'pasar' or stripped == 'pasar;':
            self.emit('pass')
            return

        # lanzamiento
        if stripped.startswith('lanzar '):
            expr = stripped[len('lanzar '):].strip().rstrip(';')
            # lanzar f(args) -> lanzar(f, args...)
            m = re.match(r'([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.]*)\s*\((.*)\)\s*$', expr)
            if m:
                fn = m.group(1)
                args = m.group(2).strip()
                if args:
                    self.emit(f'lanzar({fn}, {traducir_expresion_pura(args)})')
                else:
                    self.emit(f'lanzar({fn})')
            else:
                self.emit(f'lanzar({traducir_expresion_pura(expr)})')
            return

        # esperar como sentencia
        if stripped.startswith('esperar '):
            expr = stripped[len('esperar '):].strip().rstrip(';')
            self.emit(f'await {traducir_expresion_pura(expr)}')
            return

        # variables
        if stripped.startswith('variable ') or stripped.startswith('mutable ') or stripped.startswith('constante ') or stripped.startswith('sea ') or stripped.startswith('var '):
            s2 = stripped
            if s2.startswith('sea '):
                s2 = 'variable ' + s2[4:]
            if s2.startswith('var '):
                s2 = 'mutable ' + s2[4:]
            self._procesar_variable(s2)
            return

        # asignación con tipo explicito: nombre: tipo = valor
        m = re.match(r'^([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ]*)\s*:\s*([A-Za-z_ÁÉÍÓÚáéíóúÑñ<>\[\],\s\?\|\.]+)\s*=\s*(.+)$', stripped)
        if m and not stripped.startswith('caso '):
            nombre = m.group(1)
            valor = m.group(3).rstrip(';')
            self.emit(f'{nombre} = {traducir_expresion_pura(valor)}')
            return
        # asignación simple
        m = re.match(r'^([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.\[\]]*)\s*(\+=|-=|\*=|/=|%=|=)\s*(.+)$', stripped)
        if m:
            nombre = m.group(1)
            op = m.group(2)
            valor = m.group(3).rstrip(';')
            self.emit(f'{nombre} {op} {traducir_expresion_pura(valor)}')
            return

        # impresión rápida
        if stripped.startswith('imprimir(') or stripped.startswith('imprimir ('):
            inner = stripped[stripped.find('(')+1:]
            # quitar ) final si está
            if inner.rstrip().endswith(')'):
                inner = inner.rstrip()[:-1]
            inner = inner.rstrip(';')
            self.emit(f'imprimir({traducir_expresion_pura(inner)})')
            return
        if stripped.startswith('imprimir ') and not stripped.startswith('imprimir('):
            inner = stripped[len('imprimir '):].strip().rstrip(';')
            self.emit(f'imprimir({traducir_expresion_pura(inner)})')
            return
        if stripped.startswith('mostrar ') and not stripped.startswith('mostrar('):
            inner = stripped[len('mostrar '):].strip().rstrip(';')
            self.emit(f'imprimir({traducir_expresion_pura(inner)})')
            return
        if stripped.startswith('mostrar('):
            inner = stripped[stripped.find('(')+1:]
            if inner.rstrip().endswith(')'):
                inner = inner.rstrip()[:-1]
            inner = inner.rstrip(';')
            self.emit(f'imprimir({traducir_expresion_pura(inner)})')
            return

        # canal envio: canal <- valor
        m = re.match(r'^([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.]*)\s*<-\s*(.+)$', stripped)
        if m:
            canal = m.group(1)
            valor = m.group(2).rstrip(';')
            self.emit(f'{canal}.enviar({traducir_expresion_pura(valor)})')
            return

        # expresión suelta (llamada, etc.)
        expr = stripped.rstrip(';')
        # aplicar traducciones de expresiones comunes
        expr = traducir_expresion_pura(expr)
        # arreglar .longitud() restante -> len()
        expr = re.sub(r'len\(([^)]+)\)\s*$', r'len(\1)', expr)
        # patrón x.longitud() -> len(x)
        expr = re.sub(r'([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.\[\]\(\)]*)\.longitud\(\)', r'len(\1)', expr)
        self.emit(expr)

    # ---------- procesadores ----------

    def _procesar_importar(self, stripped: str):
        resto = stripped[len('importar '):].strip().rstrip(';')
        # importar std::http como http
        alias = None
        m = re.match(r'(.+)\s+como\s+(\w+)\s*$', resto)
        if m:
            resto = m.group(1).strip()
            alias = m.group(2)
        mod = resto.replace('::', '.').replace('/', '.')
        # mapear std.* a módulos conocidos donde tenga sentido
        mapa = {
            'std.json': '_json',
            'std.matematica': 'math',
            'std.math': 'math',
            'std.tiempo': 'time',
            'std.sistema': 'os',
            'std.archivo': 'os',
            'std.aleatorio': 'random',
            'std.re': 're',
        }
        py_mod = mapa.get(mod, mod)
        if alias:
            self.emit(f'import {py_mod} as {alias}')
        else:
            # usar último segmento como alias
            nombre = py_mod.split('.')[-1]
            if nombre != py_mod:
                self.emit(f'import {py_mod} as {nombre}')
            else:
                self.emit(f'import {py_mod}')

    def _procesar_desde(self, stripped: str):
        # desde std::json importar cargar, volcar
        m = re.match(r'desde\s+(.+)\s+importar\s+(.+)', stripped)
        if m:
            mod = m.group(1).strip().replace('::', '.')
            nombres = m.group(2).strip().rstrip(';')
            self.emit(f'from {mod} import {nombres}')
        else:
            self.emit(f'# {stripped}')

    def _procesar_estructura(self, stripped: str):
        # estructura Nombre { ... }  o  estructura Nombre { campo: tipo, ... }
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        m = re.match(r'estructura\s+(\w+)', antes)
        if not m:
            self.emit(f'# {stripped}')
            return
        nombre = m.group(1)
        self.emit('@dataclass')
        self.emit(f'class {nombre}:')
        self.push()
        if cerrada:
            if dentro and dentro.strip():
                self._emit_campos_inline(dentro)
            else:
                self.emit('pass')
            self.pop()
        else:
            # bloque multilínea: leer campos hasta }
            campos_vistos = 0
            self.i += 1
            while self.i < len(self.lineas):
                l = self.strip_comment(self.lineas[self.i]).strip()
                if l == '}' or l == '};':
                    break
                if l == '':
                    self.i += 1
                    continue
                if l.startswith('funcion '):
                    # método dentro de estructura
                    self._procesar_funcion(l)
                    campos_vistos += 1
                    self.i += 1
                    continue
                # campo: tipo = valor  o campo: tipo
                m2 = re.match(r'^(\w+)\s*:\s*(.+)$', l.rstrip(',;'))
                if m2:
                    campo = m2.group(1)
                    resto = m2.group(2).strip()
                    if '=' in resto:
                        # tipo = valor
                        # separar por primer =
                        partes = resto.split('=', 1)
                        tipo = traducir_tipo(partes[0].strip())
                        valor = traducir_expresion_pura(partes[1].strip().rstrip(','))
                        self.emit(f'{campo}: {tipo} = {valor}')
                    else:
                        tipo = traducir_tipo(resto.rstrip(','))
                        self.emit(f'{campo}: {tipo} = None')
                    campos_vistos += 1
                else:
                    # puede ser línea suelta
                    self.emit(f'# {l}')
                self.i += 1
            if campos_vistos == 0:
                self.emit('pass')
            self.pop()
        # no incrementar i extra aquí, el loop principal lo hará

    def _emit_campos_inline(self, dentro: str):
        # campos separados por coma o punto y coma
        partes = split_args(dentro.replace(';', ','))
        if not partes:
            self.emit('pass')
            return
        for p in partes:
            p = p.strip()
            if not p:
                continue
            m = re.match(r'^(\w+)\s*:\s*(.+)$', p)
            if m:
                campo = m.group(1)
                resto = m.group(2).strip()
                if '=' in resto:
                    partes2 = resto.split('=', 1)
                    tipo = traducir_tipo(partes2[0].strip())
                    valor = traducir_expresion_pura(partes2[1].strip())
                    self.emit(f'{campo}: {tipo} = {valor}')
                else:
                    tipo = traducir_tipo(resto)
                    self.emit(f'{campo}: {tipo} = None')
            else:
                self.emit(f'# {p}')

    def _procesar_enumeracion(self, stripped: str):
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        m = re.match(r'enumeracion\s+(\w+)', antes)
        if not m:
            self.emit(f'# {stripped}')
            return
        nombre = m.group(1)
        self.emit(f'class {nombre}(Enum):')
        self.push()
        if cerrada:
            if dentro and dentro.strip():
                self._emit_enum_miembros(dentro)
            else:
                self.emit('pass')
            self.pop()
        else:
            n = 0
            self.i += 1
            while self.i < len(self.lineas):
                l = self.strip_comment(self.lineas[self.i]).strip()
                if l == '}' or l == '};':
                    break
                if l == '':
                    self.i += 1
                    continue
                miembro = l.rstrip(',;')
                # Miembro o Miembro(datos)
                m2 = re.match(r'^(\w+)(?:\((.*)\))?$', miembro)
                if m2:
                    nom = m2.group(1)
                    # simplificación: miembros con datos se tratan como auto()
                    n += 1
                    self.emit(f'{nom} = {n}')
                else:
                    self.emit(f'# {l}')
                self.i += 1
            if n == 0:
                self.emit('pass')
            self.pop()

    def _emit_enum_miembros(self, dentro: str):
        partes = split_args(dentro.replace(';', ','))
        n = 0
        for p in partes:
            p = p.strip()
            if not p:
                continue
            m = re.match(r'^(\w+)', p)
            if m:
                n += 1
                self.emit(f'{m.group(1)} = {n}')
        if n == 0:
            self.emit('pass')

    def _procesar_interfaz(self, stripped: str):
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        m = re.match(r'(?:interfaz|rasgo)\s+(\w+)', antes)
        nombre = m.group(1) if m else 'Interfaz'
        self.emit(f'class {nombre}:')
        self.push()
        if cerrada:
            self.emit('pass')
            self.pop()
        else:
            # saltar cuerpo por ahora
            tiene_algo = False
            self.i += 1
            while self.i < len(self.lineas):
                l = self.strip_comment(self.lineas[self.i]).strip()
                if l == '}' or l == '};':
                    break
                if l == '':
                    self.i += 1
                    continue
                if l.startswith('funcion '):
                    self._procesar_funcion(l)
                    tiene_algo = True
                else:
                    self.emit(f'# {l}')
                self.i += 1
            if not tiene_algo:
                self.emit('pass')
            self.pop()

    def _procesar_funcion(self, stripped: str):
        asincrona = stripped.startswith('asincrono ') or stripped.startswith('asincrona ')
        s = stripped
        if asincrona:
            s = s.replace('asincrono funcion ', '', 1).replace('asincrona funcion ', '', 1)
        else:
            s = s.replace('funcion ', '', 1)

        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(s)
        # antes: nombre(params) -> tipo
        m = re.match(r'(\w+)\s*\(([^)]*)\)\s*(?:->\s*(.+))?$', antes.strip())
        if not m:
            # intentar sin tipo retorno
            m = re.match(r'(\w+)\s*\(([^)]*)\)\s*$', antes.strip())
        if not m:
            self.emit(f'# {stripped}')
            return
        nombre = m.group(1)
        params_raw = m.group(2).strip()
        ret = m.group(3).strip() if m.lastindex >= 3 and m.group(3) else None

        params = self._traducir_params(params_raw)
        pref = 'async def' if asincrona else 'def'
        ret_ann = ''
        if ret:
            ret_ann = f' -> {traducir_tipo(ret)}'
        self.emit(f'{pref} {nombre}({params}){ret_ann}:')
        self.push()

        if cerrada:
            if dentro and dentro.strip():
                # cuerpo en una sola línea
                cuerpo = dentro.strip()
                # puede haber múltiples sentencias separadas por ;
                sentencias = [x.strip() for x in cuerpo.split(';') if x.strip()]
                for sent in sentencias:
                    self._emit_sentencia_inline(sent)
            else:
                self.emit('pass')
            self.pop()
        else:
            # cuerpo multilínea: se procesará en el loop principal;
            # el cierre } hará pop
            # pero necesitamos marcar que abrimos bloque
            # Nada extra: el '}' hará pop
            pass

    def _traducir_params(self, params_raw: str) -> str:
        if not params_raw:
            return ''
        params = split_args(params_raw)
        out = []
        for p in params:
            p = p.strip()
            if not p:
                continue
            if p == 'yo' or p == 'self':
                out.append('self')
                continue
            # nombre: tipo = defecto
            m = re.match(r'^(\w+)\s*:\s*(.+)$', p)
            if m:
                nombre = m.group(1)
                resto = m.group(2).strip()
                defecto = None
                if '=' in resto:
                    # cuidado con genéricos
                    # buscar = al nivel 0
                    depth = 0
                    idx = -1
                    for k, ch in enumerate(resto):
                        if ch in '<([':
                            depth += 1
                        elif ch in '>)]':
                            depth -= 1
                        elif ch == '=' and depth == 0:
                            idx = k
                            break
                    if idx >= 0:
                        tipo = traducir_tipo(resto[:idx].strip())
                        defecto = traducir_expresion_pura(resto[idx+1:].strip())
                    else:
                        tipo = traducir_tipo(resto)
                else:
                    tipo = traducir_tipo(resto)
                if defecto is not None:
                    out.append(f'{nombre}: {tipo} = {defecto}')
                else:
                    out.append(f'{nombre}: {tipo}')
            else:
                # sin tipo
                m2 = re.match(r'^(\w+)\s*=\s*(.+)$', p)
                if m2:
                    out.append(f'{m2.group(1)}={traducir_expresion_pura(m2.group(2))}')
                else:
                    out.append(p)
        # si estamos en clase y no hay self, no forzamos
        return ', '.join(out)

    def _emit_sentencia_inline(self, sent: str):
        # reutiliza lógica mínima
        if sent.startswith('devuelve '):
            self.emit(f'return {traducir_expresion_pura(sent[len("devuelve "):].strip())}')
        elif sent == 'devuelve':
            self.emit('return')
        elif sent.startswith('imprimir('):
            inner = sent[sent.find('(')+1:]
            if inner.rstrip().endswith(')'):
                inner = inner.rstrip()[:-1]
            self.emit(f'imprimir({traducir_expresion_pura(inner)})')
        else:
            # asignación o expr
            m = re.match(r'^(\w+)\s*(=|\+=|-=|\*=|/=)\s*(.+)$', sent)
            if m:
                self.emit(f'{m.group(1)} {m.group(2)} {traducir_expresion_pura(m.group(3))}')
            else:
                self.emit(traducir_expresion_pura(sent))

    def _procesar_variable(self, stripped: str):
        # variable/mutable/constante nombre: tipo = expr
        # variable/mutable/constante nombre = expr
        m = re.match(r'^(?:variable|mutable|constante)\s+(\w+)(?:\s*:\s*([^=]+?))?\s*=\s*(.+)$', stripped)
        if m:
            nombre = m.group(1)
            # tipo = m.group(2)
            valor = m.group(3).rstrip(';')
            valor_t = traducir_expresion_pura(valor)
            # .longitud() -> len()
            valor_t = re.sub(r'([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.\[\]\(\)]*)\.longitud\(\)', r'len(\1)', valor_t)
            self.emit(f'{nombre} = {valor_t}')
            return
        # sin valor
        m = re.match(r'^(?:variable|mutable|constante)\s+(\w+)\s*:\s*(.+)$', stripped)
        if m:
            nombre = m.group(1)
            self.emit(f'{nombre} = None')
            return
        self.emit(f'# {stripped}')

    def _procesar_si(self, stripped: str):
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        # antes: "si condicion"
        cond = antes[2:].strip()  # quitar "si"
        cond = self._traducir_condicion(cond)
        if cerrada:
            self.emit(f'if {cond}:')
            self.push()
            if dentro and dentro.strip():
                for sent in [x.strip() for x in dentro.split(';') if x.strip()]:
                    self._emit_sentencia_inline(sent)
            else:
                self.emit('pass')
            self.pop()
            # manejar sino en la misma línea (despues)
            if despues:
                self._procesar_sino_inline(despues)
        else:
            self.emit(f'if {cond}:')
            self.push()

    def _traducir_condicion(self, cond: str) -> str:
        c = cond.strip()
        # quitar paréntesis exteriores si envuelven todo
        if c.startswith('(') and c.endswith(')'):
            depth = 0
            ok = True
            for i, ch in enumerate(c):
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth -= 1
                if depth == 0 and i < len(c) - 1:
                    ok = False
                    break
            if ok:
                c = c[1:-1].strip()
        # proteger strings
        ph: list[str] = []
        c = proteger_textos(c, ph)
        # comparaciones
        c = re.sub(r'(?<![<>=!])=(?!=)', '==', c)
        c = c.replace('====', '==').replace('===', '==')
        for pat, rep in REEMPLAZOS_EXPR:
            c = re.sub(pat, rep, c)
        c = c.replace('&&', ' and ')
        c = c.replace('||', ' or ')
        c = re.sub(r'!(?!=)', ' not ', c)
        # es Nada / no es Nada
        c = re.sub(r'\bes\s+None\b', 'is None', c)
        c = re.sub(r'\bno es\s+None\b', 'is not None', c)
        # .longitud()
        c = re.sub(r'([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.\[\]\(\)]*)\.longitud\(\)', r'len(\1)', c)
        c = c.replace('.contiene(', '.__contains__(')
        # restaurar
        for i, s in enumerate(ph):
            if s.startswith('"') and not s.startswith('"""') and '{' in s:
                s = convertir_cadena_interp(s)
            c = c.replace(f"__STR{i}__", s)
        return c

    def _procesar_sino(self, stripped: str):
        # } sino {  o } sino si ... {
        s = stripped
        if s.startswith('}'):
            s = s[1:].strip()
        self._procesar_sino_inline(s)

    def _procesar_sino_inline(self, s: str):
        s = s.strip()
        if s.startswith('sino si ') or s.startswith('osi ') or s.startswith('o si ') or s.startswith('si no si '):
            # elif
            if s.startswith('sino si '):
                prefix = 'sino si '
            elif s.startswith('osi '):
                prefix = 'osi '
            elif s.startswith('o si '):
                prefix = 'o si '
            else:
                prefix = 'si no si '
            resto = s[len(prefix):]
            antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(resto)
            cond = self._traducir_condicion(antes)
            if cerrada:
                self.emit(f'elif {cond}:')
                self.push()
                if dentro and dentro.strip():
                    for sent in [x.strip() for x in dentro.split(';') if x.strip()]:
                        self._emit_sentencia_inline(sent)
                else:
                    self.emit('pass')
                self.pop()
                if despues:
                    self._procesar_sino_inline(despues)
            else:
                self.emit(f'elif {cond}:')
                self.push()
        elif s.startswith('sino'):
            resto = s[4:].strip()
            if resto.startswith('{'):
                resto = resto[1:]
            antes, dentro, despues, cerrada = self.extraer_bloque_en_linea('{' + resto) if not resto.startswith('{') else self.extraer_bloque_en_linea(resto)
            # Simplificar: si la linea es solo 'sino {' o 'sino'
            if s == 'sino {' or s == 'sino{':
                self.emit('else:')
                self.push()
            elif cerrada:
                self.emit('else:')
                self.push()
                if dentro and dentro.strip():
                    for sent in [x.strip() for x in dentro.split(';') if x.strip()]:
                        self._emit_sentencia_inline(sent)
                else:
                    self.emit('pass')
                self.pop()
            else:
                self.emit('else:')
                self.push()
        else:
            # no reconocido
            self.emit(f'# {s}')

    def _procesar_mientras(self, stripped: str):
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        cond = antes[len('mientras '):].strip()
        cond = self._traducir_condicion(cond)
        if cerrada:
            self.emit(f'while {cond}:')
            self.push()
            if dentro and dentro.strip():
                for sent in [x.strip() for x in dentro.split(';') if x.strip()]:
                    self._emit_sentencia_inline(sent)
            else:
                self.emit('pass')
            self.pop()
        else:
            self.emit(f'while {cond}:')
            self.push()

    def _procesar_para(self, stripped: str):
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        # para i en 0..10  / para x en lista / para (k, v) en mapa.items()
        m = re.match(r'para\s+(.+)\s+en\s+(.+)', antes)
        if not m:
            self.emit(f'# {stripped}')
            if not cerrada:
                self.push()
            return
        var = m.group(1).strip()
        it = m.group(2).strip()
        it_t = traducir_expresion_pura(it)
        # arreglar .longitud en iterador
        it_t = re.sub(r'([A-Za-z_ÁÉÍÓÚáéíóúÑñ][\wÁÉÍÓÚáéíóúÑñ\.\[\]\(\)]*)\.longitud\(\)', r'len(\1)', it_t)
        if cerrada:
            self.emit(f'for {var} in {it_t}:')
            self.push()
            if dentro and dentro.strip():
                for sent in [x.strip() for x in dentro.split(';') if x.strip()]:
                    self._emit_sentencia_inline(sent)
            else:
                self.emit('pass')
            self.pop()
        else:
            self.emit(f'for {var} in {it_t}:')
            self.push()

    def _procesar_repetir(self, stripped: str):
        # repetir { ... } mientras cond  (simplificado: bucle infinito con break manual)
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        if cerrada:
            self.emit('while True:')
            self.push()
            if dentro and dentro.strip():
                for sent in [x.strip() for x in dentro.split(';') if x.strip()]:
                    self._emit_sentencia_inline(sent)
            else:
                self.emit('pass')
            self.pop()
        else:
            self.emit('while True:')
            self.push()

    def _procesar_coincide(self, stripped: str):
        # coincide expr { caso ... => ... }
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        expr = antes[len('coincide '):].strip()
        expr_t = traducir_expresion_pura(expr)
        # Python 3.10+ match/case; usamos if/elif por compatibilidad más amplia
        self.emit(f'__coincide__ = {expr_t}')
        if not cerrada:
            # leer casos
            self.i += 1
            primero = True
            while self.i < len(self.lineas):
                lraw = self.lineas[self.i]
                l = self.strip_comment(lraw).strip()
                if l == '}' or l == '};':
                    break
                if l == '' :
                    self.i += 1
                    continue
                if l.startswith('caso '):
                    primero = self._emit_caso(l, primero)
                elif l.startswith('otro ') or l == 'otro' or l.startswith('_ '):
                    self.emit('else:')
                    self.push()
                    # cuerpo
                    cuerpo = l
                    if '=>' in cuerpo:
                        cuerpo = cuerpo.split('=>', 1)[1].strip()
                        if cuerpo:
                            self._emit_sentencia_inline(cuerpo.rstrip(';'))
                        else:
                            self.emit('pass')
                    else:
                        self.emit('pass')
                    self.pop()
                else:
                    # puede ser continuación
                    self.emit(f'# {l}')
                self.i += 1
        else:
            # casos en una línea (raro)
            self.emit('pass')

    def _emit_caso(self, l: str, primero: bool) -> bool:
        # caso Patron => expr
        # caso Patron => { ... }
        m = re.match(r'caso\s+(.+?)\s*=>\s*(.*)$', l)
        if not m:
            self.emit(f'# {l}')
            return primero
        patron = m.group(1).strip()
        cuerpo = m.group(2).strip().rstrip(';')
        cond = self._patron_a_condicion(patron)
        kw = 'if' if primero else 'elif'
        if cuerpo == '{' or cuerpo == '':
            self.emit(f'{kw} {cond}:')
            self.push()
            if cuerpo != '{':
                self.emit('pass')
            # si cuerpo es {, el bloque se cerrará con }
        else:
            self.emit(f'{kw} {cond}:')
            self.push()
            # puede ser múltiple
            for sent in [x.strip() for x in cuerpo.split(';') if x.strip()]:
                if sent == '{':
                    continue
                if sent == '}':
                    continue
                self._emit_sentencia_inline(sent)
            self.pop()
        return False

    def _patron_a_condicion(self, patron: str) -> str:
        p = patron.strip()
        # literal
        if p in ('verdadero', 'falso', 'Nada', 'nulo'):
            v = {'verdadero': 'True', 'falso': 'False', 'Nada': 'None', 'nulo': 'None'}[p]
            return f'__coincide__ == {v}'
        # número o string
        if re.match(r'^-?\d+(\.\d+)?$', p) or (p.startswith('"') and p.endswith('"')):
            return f'__coincide__ == {p}'
        # Nombre(arg) - patrón de variante (simplificado)
        m = re.match(r'^(\w+)\((.*)\)$', p)
        if m:
            nombre = m.group(1)
            # tratar como comparación de tipo/valor simple
            inner = m.group(2).strip()
            if inner == '':
                return f'__coincide__ == {nombre}'
            # binding: guardamos en variable
            # simplificación: compara tipo por nombre y liga variable
            return f'isinstance(__coincide__, {nombre}) if False else (__asignar__ := __coincide__) or True'
        # Nombre simple (variante de enum o binding)
        if re.match(r'^[A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚáéíóúÑñ]*$', p):
            # podría ser enum o clase
            return f'__coincide__ == {p} if "{p}" in dir() else getattr(__coincide__, "name", None) == "{p}"'
        # binding por nombre minúscula
        if re.match(r'^[a-z_áéíóúñ]\w*$', p):
            return f'({p} := __coincide__) or True'
        # _ comodín
        if p == '_':
            return 'True'
        return f'__coincide__ == {traducir_expresion_pura(p)}'

    def _procesar_caso_suelto(self, stripped: str):
        # cuando aparece caso a nivel indentado dentro de segun manual
        # lo tratamos como if/elif sobre __segun__
        self.emit(f'# {stripped}')

    def _procesar_segun(self, stripped: str):
        # segun expr { caso Bien(x) => ... caso Error(e) => ... }
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        expr = antes[len('segun '):].strip()
        expr_t = traducir_expresion_pura(expr)
        self.emit(f'__segun__ = {expr_t}')
        if not cerrada:
            self.i += 1
            primero = True
            while self.i < len(self.lineas):
                l = self.strip_comment(self.lineas[self.i]).strip()
                if l == '}' or l == '};':
                    break
                if l == '':
                    self.i += 1
                    continue
                m = re.match(r'caso\s+Bien\s*\((\w+)\)\s*=>\s*(.*)$', l)
                if m:
                    var = m.group(1)
                    cuerpo = m.group(2).strip().rstrip(';')
                    kw = 'if' if primero else 'elif'
                    primero = False
                    self.emit(f'{kw} getattr(__segun__, "ok", False):')
                    self.push()
                    self.emit(f'{var} = __segun__.valor')
                    if cuerpo and cuerpo != '{':
                        for sent in [x.strip() for x in cuerpo.split(';') if x.strip()]:
                            self._emit_sentencia_inline(sent)
                    self.pop()
                    self.i += 1
                    continue
                m = re.match(r'caso\s+Error\s*\((\w+)\)\s*=>\s*(.*)$', l)
                if m:
                    var = m.group(1)
                    cuerpo = m.group(2).strip().rstrip(';')
                    kw = 'if' if primero else 'elif'
                    primero = False
                    self.emit(f'{kw} not getattr(__segun__, "ok", True):')
                    self.push()
                    self.emit(f'{var} = getattr(__segun__, "valor", __segun__)')
                    if cuerpo and cuerpo != '{':
                        for sent in [x.strip() for x in cuerpo.split(';') if x.strip()]:
                            self._emit_sentencia_inline(sent)
                    self.pop()
                    self.i += 1
                    continue
                m = re.match(r'caso\s+(.+?)\s*=>\s*(.*)$', l)
                if m:
                    primero = self._emit_caso_segun(l, primero)
                    self.i += 1
                    continue
                self.i += 1

    def _emit_caso_segun(self, l: str, primero: bool) -> bool:
        m = re.match(r'caso\s+(.+?)\s*=>\s*(.*)$', l)
        if not m:
            return primero
        patron = m.group(1).strip()
        cuerpo = m.group(2).strip().rstrip(';')
        cond = f'__segun__ == {traducir_expresion_pura(patron)}'
        kw = 'if' if primero else 'elif'
        self.emit(f'{kw} {cond}:')
        self.push()
        if cuerpo and cuerpo != '{':
            for sent in [x.strip() for x in cuerpo.split(';') if x.strip()]:
                self._emit_sentencia_inline(sent)
        else:
            self.emit('pass')
        self.pop()
        return False

    def _procesar_intentar(self, stripped: str):
        if stripped.strip() == 'intentar {' or stripped.strip() == 'intentar{':
            self.emit('try:')
            self.push()
        else:
            self.emit('try:')
            self.push()

    def _procesar_atrapar(self, stripped: str):
        s = stripped
        if s.startswith('}'):
            s = s[1:].strip()
        # atrapar e {  o atrapar (e) {
        m = re.match(r'(?:atrapar|capturar)\s*(?:\(?(\w+)\)?)?\s*\{?', s)
        nombre = m.group(1) if m and m.group(1) else '_e'
        self.emit(f'except Exception as {nombre}:')
        self.push()

    def _procesar_bloque_declarativo(self, stripped: str):
        # vista/estilo/sombreador/componente: capturar como string de datos
        antes, dentro, despues, cerrada = self.extraer_bloque_en_linea(stripped)
        m = re.match(r'(vista|componente|estilo|sombreador)\s+(\w+)(?:\(([^)]*)\))?', antes)
        if not m:
            self.emit(f'# {stripped}')
            return
        tipo = m.group(1)
        nombre = m.group(2)
        params = m.group(3) or ''
        contenido = []
        if cerrada:
            contenido.append(dentro or '')
        else:
            # consumir hasta cierre balanceado
            depth = 1
            self.i += 1
            while self.i < len(self.lineas):
                l = self.lineas[self.i]
                ph: list[str] = []
                s2 = proteger_textos(l, ph)
                depth += s2.count('{') - s2.count('}')
                if depth <= 0:
                    # quitar la } final
                    # agregar parte antes de }
                    idx = s2.rfind('}')
                    if idx >= 0:
                        contenido.append(restaurar_textos(s2[:idx], ph))
                    break
                contenido.append(l.rstrip('\n'))
                self.i += 1
        texto = '\\n'.join(contenido).replace("'''", "\\'\\'\\'")
        self.emit(f'# bloque declarativo {tipo}: {nombre}')
        self.emit(f'{nombre} = {{"tipo": "{tipo}", "params": "{params}", "cuerpo": \'\'\'{texto}\'\'\'}}')


# ---------------------------
# CLI / REPL
# ---------------------------

VERSION = '0.2.0'

BANNER = f"""Lumbre {VERSION} — lenguaje en español
Escribe código Lumbre. Comandos: :salir  :ayuda  :py  :limpiar
"""


def ejecutar_codigo_fuente(codigo: str, nombre='<lumbre>', como='ejecutar') -> int:
    t = Transpilador()
    py = t.traducir(codigo)
    if como == 'compilar':
        return py  # type: ignore
    # ejecutar
    env = {'__name__': '__main__', '__file__': nombre}
    try:
        exec(compile(py, nombre, 'exec'), env, env)
        return 0
    except SystemExit as e:
        return int(e.code) if isinstance(e.code, int) else 1
    except Exception:
        traceback.print_exc()
        return 1


def cmd_ejecutar(ruta: str) -> int:
    with open(ruta, 'r', encoding='utf-8') as f:
        codigo = f.read()
    return ejecutar_codigo_fuente(codigo, nombre=ruta, como='ejecutar')


def cmd_compilar(ruta: str) -> int:
    with open(ruta, 'r', encoding='utf-8') as f:
        codigo = f.read()
    t = Transpilador()
    py = t.traducir(codigo)
    base, _ = os.path.splitext(ruta)
    salida = base + '.py'
    with open(salida, 'w', encoding='utf-8') as f:
        f.write(py)
    print(f'Compilado: {ruta} -> {salida}')
    return 0


def cmd_repl() -> int:
    print(BANNER)
    buffer: List[str] = []
    pendientes = 0
    env = {'__name__': '__main__'}
    # precargar prelude en env
    t0 = Transpilador()
    prelude = t0.traducir('')  # genera solo prelude + main guard (sin main)
    exec(compile(prelude, '<prelude>', 'exec'), env, env)

    while True:
        try:
            prompt = '... ' if pendientes > 0 else 'lum> '
            linea = input(prompt)
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print()
            buffer = []
            pendientes = 0
            continue

        if pendientes == 0:
            cmd = linea.strip()
            if cmd in (':salir', ':sal', ':q', ':exit'):
                break
            if cmd in (':ayuda', ':help'):
                print('Comandos: :salir :ayuda :py <codigo> :limpiar')
                print('Pega código Lumbre. Bloques se detectan por { }.')
                continue
            if cmd == ':limpiar':
                buffer = []
                pendientes = 0
                continue
            if cmd.startswith(':py '):
                try:
                    exec(cmd[4:], env, env)
                except Exception:
                    traceback.print_exc()
                continue
            if cmd == '':
                continue

        buffer.append(linea)
        # contar llaves
        ph: list[str] = []
        s = proteger_textos('\n'.join(buffer), ph)
        pendientes = s.count('{') - s.count('}')

        if pendientes <= 0:
            codigo = '\n'.join(buffer)
            buffer = []
            pendientes = 0
            t = Transpilador()
            py = t.traducir(codigo)
            # quitar prelude/main guard para REPL: ejecutar solo el cuerpo
            # extraer cuerpo tras "# --- fin prelude ---"
            marker = '# --- fin prelude ---'
            cuerpo = py
            if marker in py:
                cuerpo = py.split(marker, 1)[1]
            # quitar main guard
            cuerpo = re.sub(r"\nif __name__ == '__main__':\n(?:    .*\n?)*", '\n', cuerpo)
            try:
                exec(compile(cuerpo, '<repl>', 'exec'), env, env)
            except SystemExit:
                pass
            except Exception:
                traceback.print_exc()


def uso():
    print(f'Lumbre {VERSION} - lenguaje de programación en español')
    print()
    print('Uso:')
    print('  lumbre ejecutar <archivo.lum>     Ejecuta un programa')
    print('  lumbre compilar <archivo.lum>     Transpila a Python (.py)')
    print('  lumbre probar <archivo.lum>       Ejecuta funciones prueba_*')
    print('  lumbre repl                       REPL interactivo')
    print('  lumbre version                    Muestra la versión')
    print('  lumbre ayuda                      Muestra esta ayuda')
    print()
    print('Atajo:')
    print('  lumbre <archivo.lum>              Ejecuta el archivo')


def cmd_probar(ruta: str) -> int:
    with open(ruta, 'r', encoding='utf-8') as f:
        codigo = f.read()
    t = Transpilador()
    py = t.traducir(codigo)
    # inyectar runner de pruebas
    runner = r'''
# --- runner de pruebas Lumbre ---
def __lumbre_ejecutar_pruebas__():
    pruebas = [(n, f) for n, f in globals().items() if n.startswith('prueba_') and callable(f)]
    pruebas.sort(key=lambda x: x[0])
    total = 0
    ok = 0
    fallos = 0
    for nombre, fn in pruebas:
        total += 1
        try:
            fn()
            ok += 1
            print(f"  [OK] {nombre}")
        except Exception as e:
            fallos += 1
            print(f"  [FALLO] {nombre}: {e}")
    print(f"\nPruebas: {ok}/{total} pasaron, {fallos} fallaron")
    return 0 if fallos == 0 else 1

if __name__ == '__main__':
    # si hay principal, no lo usamos en modo prueba; ejecutamos pruebas
    import sys as _sys
    _sys.exit(__lumbre_ejecutar_pruebas__())
'''
    # quitar main guard original
    py2 = re.sub(r"\nif __name__ == '__main__':\n(?:    .*\n?)*", '\n', py)
    py2 = py2 + runner
    env = {'__name__': '__main__', '__file__': ruta}
    try:
        exec(compile(py2, ruta, 'exec'), env, env)
        return 0
    except SystemExit as e:
        return int(e.code) if isinstance(e.code, int) else 1
    except Exception:
        traceback.print_exc()
        return 1


def main(argv: List[str]) -> int:
    if len(argv) < 2:
        uso()
        return 0
    cmd = argv[1]
    if cmd in ('ejecutar', 'run', 'correr'):
        if len(argv) < 3:
            print('Falta el archivo .lum')
            return 1
        return cmd_ejecutar(argv[2])
    if cmd in ('compilar', 'build', 'transpilar'):
        if len(argv) < 3:
            print('Falta el archivo .lum')
            return 1
        return cmd_compilar(argv[2])
    if cmd in ('probar', 'test', 'pruebas'):
        if len(argv) < 3:
            print('Falta el archivo .lum')
            return 1
        return cmd_probar(argv[2])
    if cmd in ('repl', 'interactivo', 'consola'):
        return cmd_repl()
    if cmd in ('version', '--version', '-v'):
        print(f'Lumbre {VERSION}')
        return 0
    if cmd in ('ayuda', '-h', '--help', 'help'):
        uso()
        return 0
    # si es un archivo .lum
    if cmd.endswith('.lum') and os.path.exists(cmd):
        return cmd_ejecutar(cmd)
    uso()
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
