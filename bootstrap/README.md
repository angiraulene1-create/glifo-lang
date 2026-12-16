# Bootstrap de Glifo

Glifo usa bootstrap en etapas:

1. **Etapa 0 (actual):** `glifo.py` (Python) implementa el intérprete/verificador/CLI.
2. **Etapa 1 (en progreso):** `src/glifo/*.glf` implementa componentes del lenguaje en Glifo.
3. **Etapa 2 (objetivo):** el compilador completo de Glifo está escrito en Glifo y puede compilarse a sí mismo.

Ejecutar núcleo self-hosted:

```bash
./glifo ejecutar src/glifo/glifo.glf
```
