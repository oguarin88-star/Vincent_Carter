# Reporte Diario NBA — 2026-12-30
*Actualizado (COT): 2026-12-30 06:41:09*

| Métrica | Valor |
| :--- | :--- |
| Presupuesto jornada | **$3,000 COP** (mín. Codere $1,000) |
| Asignado hoy | **$3,000 COP** en **3 ticket(s)** (6 juegos) |
| EV esperado hoy | **+$666 COP** |
| `sigma_final` | **15.459** (saturada: NO) |
| Histórico | **3G - 1P - 1E** · Win Rate **75.0%** · Neto **$+3,940 COP** · ROI **+41.04%** |

## Cartelera evaluada

| Hora | Partido | Pick | Med (Max) | Casas | Margen | P(Cov) | EV Med | Estado | Monto | Audit |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | ---: | :--- |
| 21:10 | PHI @ PHX | **PHI +3.5** | 1.910 (1.98) | 12 | +2.04 | 64.0% | +22.2% | 🟢 APOSTAR | $1,000 | `OK` |
| 21:10 | NYK @ UTA | **UTA +5.5** | 1.930 (1.99) | 26 | -0.75 | 62.1% | +19.8% | 🟢 APOSTAR | $1,000 | `OK` |
| 20:10 | BOS @ CHI | **CHI +11.5** | 1.910 (1.97) | 22 | -5.46 | 65.2% | +24.5% | 🟢 APOSTAR | $1,000 | `OK` |
| 22:10 | HOU @ GSW | **GSW +6.5** | 1.920 (1.98) | 10 | -6.74 | 49.4% | -5.2% | ⚪ PASAR | $0 | `OK` |
| 19:10 | NOP @ DET | **NOP +9.5** | 1.880 (1.91) | 11 | +0.83 | 74.8% | +40.6% | ⚠️ MARGINAL | $0 | `EV_EXTREMO` |
| 19:40 | WAS @ TOR | **WAS +8.5** | 1.890 (1.92) | 11 | +0.01 | 70.9% | +34.0% | ⚠️ MARGINAL | $0 | `SIGNO_MIXTO+EV_EXTREMO` |

## Detalle de jugadas `+EV`

### 1. PHI @ PHX — `PHI +3.5` (21:10 COT) · `OK`
- **Ejecución:** **$1,000 COP** (peso 33.3%) → Retorno ref $1,910 | Neto ref +$910
- **Métricas:** P(Cover) **64.00%** · P(Win) **58.63%** · Margen **+2.04** · EV med **+22.24%** (max +26.72%) · EV **$+222.40 COP**
- **Forma:** PHI **22-9** `WLWWW` (últ. 2026-12-29) vs. PHX **13-17** `WWLLW` (últ. 2026-12-28)
- **Modelo:** `mu_base -0.17` · `delta_inj +2.21` · `P(Win raw) 51.42%` · `P(Push) 0.00%`
<details><summary>Ver lesiones y ajustes</summary>

- **PHI:** Ariel Hukporti (Out, -0.2p piso), Jaylen Brown (Day-To-Day, ya descontado) [Total adj: -0.2 pts]
- **PHX:** Dillon Brooks (Out, -1.5p piso), Koa Peat (Out, -0.3p piso), Mark Williams (Out, -0.9p piso) [Total adj: -2.4 pts]

</details>

### 2. NYK @ UTA — `UTA +5.5` (21:10 COT) · `OK`
- **Ejecución:** **$1,000 COP** (peso 33.3%) → Retorno ref $1,930 | Neto ref +$930
- **Métricas:** P(Cover) **62.08%** · P(Win) **49.36%** · Margen **-0.75** · EV med **+19.81%** (max +23.53%) · EV **$+198.10 COP**
- **Forma:** NYK **14-17** `LLLLW` (últ. 2026-12-27) vs. UTA **10-21** `LLWLW` (últ. 2026-12-27)
- **Modelo:** `mu_base +0.56` · `delta_inj -1.31` · `P(Win raw) 54.65%` · `P(Push) 0.00%`
<details><summary>Ver lesiones y ajustes</summary>

- **NYK:** Miles McBride (Out, -0.7p piso), Mohamed Diawara (Out, -0.3p piso), Landry Shamet (Day-To-Day, ya descontado), Tyler Nickel (Day-To-Day, ya descontado) [Total adj: -0.9 pts]
- **UTA:** Darryn Peterson (Out, -1.6p piso), Josh Green (Out, -0.5p piso), Jusuf Nurkic (Out, -0.3p) [Total adj: -2.2 pts]

</details>

### 3. BOS @ CHI — `CHI +11.5` (20:10 COT) · `OK`
- **Ejecución:** **$1,000 COP** (peso 33.3%) → Retorno ref $1,910 | Neto ref +$910
- **Métricas:** P(Cover) **65.20%** · P(Win) **30.74%** · Margen **-5.46** · EV med **+24.54%** (max +28.45%) · EV **$+245.40 COP**
- **Forma:** BOS **23-8** `WWWWW` (últ. 2026-12-28) vs. CHI **11-19** `LLLLL` (últ. 2026-12-29)
- **Modelo:** `mu_base -3.90` · `delta_inj -1.56` · `P(Win raw) 35.24%` · `P(Push) 0.00%`
<details><summary>Ver lesiones y ajustes</summary>

- **BOS:** Devin Carter (Day-To-Day, ya descontado) [Total adj: -0.0 pts]
- **CHI:** Jalen Smith (Out, -1.6p piso) [Total adj: -1.6 pts]

</details>

<details><summary>Validación temporal del modelo</summary>

- Holdout: **2252** partidos (train: 9007) · `alpha=1200`
- Ridge: MAE `12.269` · RMSE `15.524` · Bias `-0.058`
- Brier final `0.2191` (clf `0.2182`, ridge `0.2250`) · Log-Loss `0.6277`
- `SIGNO_MIXTO`: raw `12.12%` → final `9.77%` · `peso_ridge=0.25`

</details>

<details><summary>Log técnico de ejecución</summary>

```text
[1/4] Datos actualizados para 2026-12-30 (espn_games=50, espn_inj=104).
[2/4] Dataset histórico listo: 22331 filas x 207 columnas.
[3/4] Modelos entrenados (desde 2018-10-01) | sigma_final = 15.459
[4/4] Cuotas de consenso obtenidas (us,eu,uk) para 2026-12-30: 6 partidos pendientes.
```

</details>

