# ¿Cuánta plata duerme en la estantería?

Una casa de repuestos de moto tiene la estantería llena y se queda sin lo que la gente pide. Este caso reconstruye el stock de cada día en **BigQuery** y lo muestra en un tablero de **Power BI** que lee de ahí.

> **La casa de repuestos es inventada.** Los productos, los proveedores, los precios y los movimientos se crearon con un programa para este caso, con errores a propósito como los de cualquier sistema.

![Tablero: resumen](capturas/tablero-resumen.png)

## Qué dicen los datos

Diciembre de 2025 a noviembre de 2026, en pesos uruguayos.

1. **6 de cada 10 pesos del stock casi no se mueven.** $ 486 mil están en 41 productos sin una venta en seis meses y $ 271 mil en otros 33 que alcanzan para medio año o más.
2. **Esos productos trajeron 2 de cada 100 pesos de la venta.**
3. **Mientras tanto faltó lo que sí se vende.** Se fueron unos $ 241 mil de ganancia en el año.
4. **Se siguió comprando lo que sobraba:** $ 283 mil.
5. **El pedido de diciembre sale $ 445 mil.** Es menos que lo que duerme.

## La base y las consultas

3 tablas crudas y 7 archivos SQL, cada uno con una pregunta. Corridos en BigQuery.

| Archivo | Pregunta | Qué usa |
| --- | --- | --- |
| [01_limpiar](sql/01_limpiar.sql) | ¿Cuánto había de cada producto, cada día? | `GENERATE_DATE_ARRAY`, suma acumulada con ventana |
| [02_controlar](sql/02_controlar.sql) | ¿El stock de la cuenta es el de la estantería? | `ASSERT`, conciliación contra un conteo físico |
| [03_foto_del_cierre](sql/03_foto_del_cierre.sql) | ¿En qué está la plata? | `LAST_DAY`, `CASE`, participación |
| [04_la_plata_dormida](sql/04_la_plata_dormida.sql) | ¿Qué productos duermen? | `QUALIFY`, acumulado |
| [05_lo_que_falta](sql/05_lo_que_falta.sql) | ¿Y qué falta? | `RANK`, estimación por ritmo de venta |
| [06_se_siguio_comprando](sql/06_se_siguio_comprando.sql) | ¿Se compró lo que no se vende? | `JOIN` con el stock de ese día |
| [07_que_comprar](sql/07_que_comprar.sql) | ¿Qué pido y cuánto? | `CEIL`, `GREATEST`, regla de pedido |

Lo que dio cada una está en [`resultados`](resultados).

## La limpieza

9.098 movimientos: quedaron 9.072. Afuera, un día exportado dos veces y 5 filas de prueba. Contra el conteo físico coinciden 160 de 170 productos; faltan 19 unidades por $ 6.810. Nada se borra en silencio: cada fila descartada queda con su motivo.

## Lo que hay que saber antes de usar los números

- Dormido: ni una venta en 180 días. De más: lo que hay alcanza para 6 meses o más.
- La ganancia que se fue es una estimación: días sin stock por lo que se vendía por día cuando había.
- El pedido sugerido deja afuera lo que vende menos de una unidad por mes, aunque hoy falte. Pasa con un producto: el Juego de juntas mod. C.
- El stock está valuado al costo.

## Cómo se controló

- Los controles de `02_controlar` cortan la corrida si algo no cierra.
- [`scripts/comprobar.py`](scripts/comprobar.py) recalcula las cifras principales en Python desde los archivos crudos, por otro camino, y coinciden.

Para repetirlo, la [guía](GUIA.md).

---

Hecho por [Juan Pablo Beritán](https://beritandatos.com), analista de datos.
