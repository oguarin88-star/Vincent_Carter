# Reporte Diario NBA — 2026-12-31
*Actualizado (COT): 2026-12-31 17:26:35*

| Métrica | Valor |
| :--- | :--- |
| Presupuesto jornada | **$2,000 COP** (mín. Codere $1,000) |
| Asignado hoy | **$2,000 COP** en **2 ticket(s)** (4 juegos) |
| EV esperado hoy | **+$366 COP** |
| `sigma_final` | **15.428** (saturada: NO) |
| Histórico | **3G - 1P - 1E** · Win Rate **75.0%** · Neto **$+3,940 COP** · ROI **+41.04%** |

## Cartelera evaluada

| Hora | Partido | Pick | Med (Max) | Casas | Margen | P(Cov) | EV Med | Estado | Monto | Audit |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | ---: | :--- |
| 20:10 | MIA @ OKC | **OKC -2.5** | 1.910 (2.00) | 19 | +3.53 | 52.7% | +0.6% | ⚪ PASAR | $0 | `OK` |
| 18:10 | BKN @ SAC | **SAC +5.5** | 1.870 (1.91) | 19 | -2.67 | 57.3% | +7.1% | 🟢 APOSTAR | $1,000 | `OK` |
| 21:11 | NYK @ PHX | **NYK +1.5** | 1.930 (2.00) | 23 | -1.06 | 51.1% | -1.3% | ⚪ PASAR | $0 | `OK` |
| 20:10 | LAL @ NOP | **NOP +10.5** | 1.930 (2.01) | 15 | -3.68 | 67.1% | +29.4% | 🟡 REVISAR | $1,000 | `EV_ALTO` |

## Detalle de jugadas `+EV`

### 1. BKN @ SAC — `SAC +5.5` (18:10 COT) · `OK`
- **Ejecución:** **$1,000 COP** (peso 48.7%) → Retorno ref $1,870 | Neto ref +$870
- **Métricas:** P(Cover) **57.28%** · P(Win) **40.37%** · Margen **-2.67** · EV med **+7.11%** (max +9.40%) · EV **$+71.10 COP**
- **Forma:** BKN **12-18** `WWWLL` (últ. 2026-12-29) vs. SAC **2-28** `LLLLL` (últ. 2026-12-29)
- **Modelo:** `mu_base -1.92` · `delta_inj -0.75` · `P(Win raw) 42.80%` · `P(Push) 0.00%`
<details><summary>Ver lesiones y ajustes</summary>

- **BKN:** Nolan Traore (Out, -1.4p piso) [Total adj: -1.4 pts]
- **SAC:** Ben Simmons (Out, -0.2p piso), De'Andre Hunter (Out, -1.5p piso), Gabe Vincent (Out, -0.4p piso), Leaky Black (Out, -0.2p piso) [Total adj: -2.1 pts]

</details>

### 2. LAL @ NOP — `NOP +10.5` (20:10 COT) · `EV_ALTO`
- **Ejecución:** **$1,000 COP** (peso 51.3%) → Retorno ref $1,930 | Neto ref +$930
- **Métricas:** P(Cover) **67.07%** · P(Win) **33.38%** · Margen **-3.68** · EV med **+29.45%** (max +34.82%) · EV **$+294.50 COP**
- **Forma:** LAL **23-9** `WWLWW` (últ. 2026-12-29) vs. NOP **10-22** `LLLLL` (últ. 2026-12-30)
- **Modelo:** `mu_base -1.40` · `delta_inj -2.28` · `P(Win raw) 39.45%` · `P(Push) 0.00%`
<details><summary>Ver lesiones y ajustes</summary>

- **LAL:** Chris Manon (Day-To-Day, -0.1p), Walker Kessler (Day-To-Day, ya descontado) [Total adj: -0.1 pts]
- **NOP:** Zion Williamson (Out, -2.4p piso), Herbert Jones (Day-To-Day, ya descontado), Michael Porter Jr. (Day-To-Day, ya descontado), Saddiq Bey (Day-To-Day, ya descontado) [Total adj: -2.3 pts]

</details>

<details><summary>Validación temporal del modelo</summary>

- Holdout: **2253** partidos (train: 9012) · `alpha=1200`
- Ridge: MAE `12.262` · RMSE `15.515` · Bias `-0.028`
- Brier final `0.2191` (clf `0.2183`, ridge `0.2250`) · Log-Loss `0.6277`
- `SIGNO_MIXTO`: raw `12.21%` → final `9.76%` · `peso_ridge=0.25`

</details>

<details><summary>Log técnico de ejecución</summary>

```text
[1/4] Datos actualizados para 2026-12-31 (espn_games=38, espn_inj=124).
[2/4] Dataset histórico listo: 22337 filas x 207 columnas.
[3/4] Modelos entrenados (desde 2018-10-01) | sigma_final = 15.428
[4/4] Cuotas de consenso obtenidas (us,eu,uk) para 2026-12-31: 4 partidos pendientes.
```

</details>

