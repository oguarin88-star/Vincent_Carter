# Reporte Diario NBA — 2026-12-30
*Actualizado (COT): 2026-12-30 17:35:27*

| Métrica | Valor |
| :--- | :--- |
| Presupuesto jornada | **$2,000 COP** (mín. Codere $1,000) |
| Asignado hoy | **$2,000 COP** en **2 ticket(s)** (6 juegos) |
| EV esperado hoy | **+$254 COP** |
| `sigma_final` | **15.459** (saturada: NO) |
| Histórico | **3G - 1P - 1E** · Win Rate **75.0%** · Neto **$+3,940 COP** · ROI **+41.04%** |

## Cartelera evaluada

| Hora | Partido | Pick | Med (Max) | Casas | Margen | P(Cov) | EV Med | Estado | Monto | Audit |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | ---: | :--- |
| 21:10 | NYK @ UTA | **UTA +5.0** | 1.920 (1.97) | 11 | -0.75 | 59.6% | +16.9% | 🟢 APOSTAR | $1,000 | `OK` |
| 21:10 | PHI @ PHX | **PHI +4.5** | 1.860 (1.89) | 11 | -1.25 | 58.3% | +8.5% | 🟢 APOSTAR | $1,000 | `OK` |
| 22:10 | HOU @ GSW | **GSW +4.5** | 1.910 (1.97) | 25 | -3.67 | 52.1% | -0.4% | ⚪ PASAR | $0 | `OK` |
| 19:10 | NOP @ DET | **NOP +10.5** | 1.910 (1.97) | 27 | -2.00 | 70.9% | +35.4% | ⚠️ MARGINAL | $0 | `EV_EXTREMO` |
| 19:40 | WAS @ TOR | **WAS +8.5** | 1.910 (1.94) | 23 | -1.16 | 68.2% | +30.4% | ⚠️ MARGINAL | $0 | `EV_EXTREMO` |
| 20:10 | BOS @ CHI | **CHI +12.5** | 1.910 (1.96) | 19 | -4.26 | 70.3% | +34.3% | ⚠️ MARGINAL | $0 | `EV_EXTREMO` |

## Detalle de jugadas `+EV`

### 1. NYK @ UTA — `UTA +5.0` (21:10 COT) · `OK`
- **Ejecución:** **$1,000 COP** (peso 63.9%) → Retorno ref $1,920 | Neto ref +$920
- **Métricas:** P(Cover) **59.59%** · P(Win) **49.36%** · Margen **-0.75** · EV med **+16.90%** (max +19.88%) · EV **$+169.00 COP**
- **Forma:** NYK **14-17** `LLLLW` (últ. 2026-12-27) vs. UTA **10-21** `LLWLW` (últ. 2026-12-27)
- **Modelo:** `mu_base +0.56` · `delta_inj -1.31` · `P(Win raw) 54.65%` · `P(Push) 2.48%`
<details><summary>Ver lesiones y ajustes</summary>

- **NYK:** Miles McBride (Out, -0.7p piso), Mohamed Diawara (Out, -0.3p piso), Landry Shamet (Day-To-Day, ya descontado), Tyler Nickel (Day-To-Day, ya descontado) [Total adj: -0.9 pts]
- **UTA:** Darryn Peterson (Out, -1.6p piso), Josh Green (Out, -0.5p piso), Jusuf Nurkic (Out, -0.3p), Jaxson Hayes (Day-To-Day, ya descontado) [Total adj: -2.2 pts]

</details>

### 2. PHI @ PHX — `PHI +4.5` (21:10 COT) · `OK`
- **Ejecución:** **$1,000 COP** (peso 36.1%) → Retorno ref $1,860 | Neto ref +$860
- **Métricas:** P(Cover) **58.33%** · P(Win) **47.11%** · Margen **-1.25** · EV med **+8.49%** (max +10.24%) · EV **$+84.90 COP**
- **Forma:** PHI **22-9** `WLWWW` (últ. 2026-12-29) vs. PHX **13-17** `WWLLW` (últ. 2026-12-28)
- **Modelo:** `mu_base -0.17` · `delta_inj -1.08` · `P(Win raw) 51.42%` · `P(Push) 0.00%`
<details><summary>Ver lesiones y ajustes</summary>

- **PHI:** Ariel Hukporti (Out, -0.2p piso), Joel Embiid (Out, -2.0p piso), LeBron James (Out, -1.8p piso), Jaylen Brown (Day-To-Day, ya descontado) [Total adj: -3.5 pts]
- **PHX:** Dillon Brooks (Out, -1.5p piso), Koa Peat (Out, -0.3p piso), Mark Williams (Out, -0.9p piso) [Total adj: -2.4 pts]

</details>

<details><summary>Validación temporal del modelo</summary>

- Holdout: **2252** partidos (train: 9007) · `alpha=1200`
- Ridge: MAE `12.269` · RMSE `15.524` · Bias `-0.058`
- Brier final `0.2191` (clf `0.2182`, ridge `0.2250`) · Log-Loss `0.6277`
- `SIGNO_MIXTO`: raw `12.12%` → final `9.77%` · `peso_ridge=0.25`

</details>

<details><summary>Log técnico de ejecución</summary>

```text
[1/4] Datos actualizados para 2026-12-30 (espn_games=26, espn_inj=119).
[2/4] Dataset histórico listo: 22331 filas x 207 columnas.
[3/4] Modelos entrenados (desde 2018-10-01) | sigma_final = 15.459
[4/4] Cuotas de consenso obtenidas (us,eu,uk) para 2026-12-30: 6 partidos pendientes.
```

</details>

