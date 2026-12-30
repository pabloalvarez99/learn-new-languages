# grind

Ejercicios de Python y Rust ordenados por tema, con soluciones y un programa de terminal para recorrerlos.

- `PYTHON/` y `RUST/`: 12 módulos cada uno.
- `SOLUCIONES/`: respuestas para comparar después de intentarlo.
- `grind/`: el programa, con puntos, rachas e insignias.

## Usar

Requiere Python 3.9 o superior y, para los ejercicios de Rust, el compilador de Rust.

```bash
pip install -e .
grind --help
```

## Qué comprueba el programa

`grind` ejecuta tu archivo y compara lo que imprime con lo que imprime la solución. Un ejercicio da puntos solo si coincide y si el `main()` del archivo llega a ejecutar esa función. Cerca de la mitad de los ejercicios no se usa en `main()`: en esos el programa avisa que no puede comprobarlos y permite marcarlos como hechos, sin puntos, después de compararlos con la solución.

## Pruebas

```bash
pip install -e ".[dev]"
pytest
```
