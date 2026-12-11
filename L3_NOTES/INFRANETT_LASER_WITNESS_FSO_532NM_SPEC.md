# Det optiske laservitnet ($W_{\text{laser}}$): okklusjonsskranke, RF-taus link og $532\text{ nm}$ undervannsport

**Forfatter:** Marius Egerhei Torjusen (ORCID: [0009-0006-0431-6637](https://orcid.org/0009-0006-0431-6637))  
**Sted:** Risør, Norge  
**Epistemisk ramme:** `INSPIRED_BY != IMPLEMENTS != PROVES` (`L1` / `L1.5` heltallskode og SystemVerilog RTL verifisert lokalt; fysiske lasermoduler og feltprøver står i `HOLD`)

---

## 1. Hvorfor jeg kobler UWB-radio sammen med lys ($W_{\text{range}} \land W_{\text{laser}}$)

Ultra-Wideband (`UWB IEEE 802.15.4z`) måler lysets gangtid ($c = 299\,792\,458\text{ m/s}$) og avgrenser adgang til en kule på $r_{\max} = 20{,}0\text{ m}$ ($\Delta t_{\text{RTT}} \le 133\,425\text{ ps}$). Men mikrobølger i `3,1–10,6 GHz`-båndet har én svakhet: **de går rett gjennom tynne vegger, gips, treverk og vinduer.**

Står en fremmed tre meter unna på *utsiden* av veggen til et pumpehus eller kontrollrom, ligger vedkommende godt innenfor $20{,}0\text{ m}$ ($\approx 20\,014\text{ ps} \le 133\,425\text{ ps}$), selv om døren er låst.

Ved å kreve et optisk laservitne ($W_{\text{laser}}$) ved siden av radiopulsen løser jeg fire fysiske oppgaver som radio ikke klarer alene:

1. **Romlig innelukking ved $1550\text{ nm}$:** Koherent lys stopper mot en ugjennomsiktig vegg. Når porten krever både UWB og direkte $1550\text{ nm}$ siktlinje, vet noden at brukeren står inne i samme rom.
2. **RF-taus punktlink uten metallekko:** En smal laserstråle stråler ikke ut radiobølger ($0\,\mu\text{W}$ RF) og spretter ikke ukontrollert mellom stålskap i transformatorrom eller skip.
3. **Undervannsport ved $532\text{ nm}$:** Radiobølger dør etter få centimeter i sjøvann, mens akustisk sonar er treg ($v_{\text{lyd}} \approx 1500\text{ m/s}$). I blågrønt lys ($532\text{ nm}$, brytningsindeks $n = 1{,}334$) går lyset med $v_{\text{vann}} = c / n \approx 224\,731\,977\text{ m/s}$, slik at porten kan låse avstand ned på pikosekunder under vann.
4. **Galvanisk isolert dokking gjennom safirglass:** Dataoverføring mellom kurérkapsel og node skjer rent optisk gjennom $\text{Al}_2\text{O}_3$ safirvindu uten metallpinner ($I_{\text{galvanisk}} = 0\text{ nA}$), adskilt fra lyn og jordfeil.

---

## 2. De fire optiske realiseringsportene

```text
+-----------------------------------------------------------------------------------+
|                 INFRANETT // DET OPTISKE LASERVITNET (W_laser)                  |
+-------------------+-------------------+---------------------+---------------------+
| 1. ROMSPERRE      | 2. RF-TAUS FSO    | 3. SUBSEA 532 nm    | 4. SAFIR-DOKKING    |
| (1550 nm + UWB)   | (Gaussisk strale) | (Blagronn laser)    | (Optisk kapsel)     |
|                   |                   |                     |                     |
| Stopper ved vegg: | 0 uW RF-utslipp   | Sjovann n = 1.334   | Galvanisk skille:   |
| Krever fysisk     | Stralebrudd ->    | v = 2.247e8 m/s     | I_lekk = 0 nA       |
| sikt i samme rom  | 0.00 V DC HOLD    | RTT <= 177 989 ps   | >= 25 kV isolasjon  |
+-------------------+-------------------+---------------------+---------------------+
```

### 2.1 Port 1: Veggsperre i kontrollrom ($W_{\text{range}} \land W_{\text{laser}}$)

For høyrisiko-ventiler og hovedbrytere krever konsekvensporten $\Omega_{\text{room}}$ både gyldig UWB-tur-retur og uavbrutt $1550\text{ nm}$ siktlinje:

$$\Omega_{\text{room}} = \begin{cases}
\mathbf{5{,}00\text{ V DC (OPEN)}} & \text{hvis } ds^2_{\text{UWB}} \le 0 \land \Delta t_{\text{laser,RTT}} \le 133\,425\text{ ps} \land \text{LOS}_{\text{optisk}} = 1 \land \text{Token}_{\text{valid}} = 1 \\
\mathbf{0{,}00\text{ V DC (HOLD)}} & \text{hvis } \text{LOS}_{\text{optisk}} = 0 \quad (\texttt{OPTICAL\_LOS\_BROKEN\_WALL\_OCCLUSION}) \\
\mathbf{0{,}00\text{ V DC (KILL)}} & \text{hvis } ds^2 > 0 \lor \Delta t > 133\,425\text{ ps} \lor \text{Token}_{\text{valid}} = 0
\end{cases}$$

### 2.2 Port 2: RF-taus punktlink og bruddvakt

For en Gaussisk stråle ($\lambda = 1550\text{ nm}$, strålemidje $w_0 = 5\,000\,\mu\text{m}$) er Rayleigh-lengden $z_R \approx 50{,}67\text{ m}$, og stråleradien ved $z = 20{,}0\text{ m}$ er kun $\approx 5{,}38\text{ mm}$. Dersom en hånd, fugl eller sonde bryter strålen slik at mottatt effekt faller under halvparten ($2 P_{\text{rx}} < P_{\text{tx}}$), legger noden utgangen straks tilbake i strømløs hvile (`HOLD`, `0,00 V DC`).

### 2.3 Port 3: $532\text{ nm}$ blågrønn undervannsport og boblevakt

I sjøvann med $n = 1334 / 1000$ ved $\lambda = 532\text{ nm}$ gir en sikkerhetssone på $r_{\max} = 20{,}0\text{ m}$ ($\Delta r = 40{,}0\text{ m}$ tur-retur) et lukket heltallig budsjett uten flyttall:

$$\Delta t_{\text{vann,RTT}} \le \left\lfloor \frac{2 \cdot 20\,000\text{ mm} \cdot 10^9 \cdot 1334}{299\,792\,458 \cdot 1000} \right\rfloor = \mathbf{177\,989\text{ pikosekunder}}$$

Demping fra kystvann (Jerlov Type III), begroing og luftbobler (Mie-spredning) måles mot mottatt effekt i millidesibel (`mdB`): grumsete vann eller boblesløring feller utgangen passivt til `HOLD` ($0{,}00\text{ V DC}$), mens overskredet tidsvindu kutter til `KILL` ($0{,}00\text{ V DC}$).

### 2.4 Port 4: Galvanisk isolert safirdokking

Gjennom et $\text{Al}_2\text{O}_3$ safirvindu ($\Delta r_{\text{dock}} \le 50\,000\,\mu\text{m}$) og en sylindrisk bikube-bølgeleder ($d = 2{,}0\text{ mm}, L = 7{,}0\text{ mm} \implies f_c = 87{,}85\text{ GHz}$) skjer all synkronisering med rent lys:

* **Galvanisk lekkasjestrøm:** $I_{\text{galvanisk}} = 0\text{ nA}$ (`> 0 nA` gir umiddelbar `KILL`).
* **Overspenningsvern:** Dielektrisk skille på $\ge 25\text{ kV}$ beskytter mot lyn, jordfeil og nettstøy.

---

## 3. Sammenligning: Radio mot lys i Infranett

| Egenskap | UWB Radio ($W_{\text{range}}$) | Infranett Laser ($1550\text{ nm}$ / $532\text{ nm}$) | Dobbeltport ($W_{\text{range}} \land W_{\text{laser}}$) |
| :--- | :--- | :--- | :--- |
| **Fysisk bærer** | RF-puls ($3{,}1\text{--}10{,}6\text{ GHz}$) | Koherente fotoner ($1550\text{ nm}$ IR / $532\text{ nm}$ grønn) | Orto-fysisk kryssjekk (RF + Optikk) |
| **RTT-budsjett ($20{,}0\text{ m}$ luft)** | $\le 133\,425\text{ ps}$ | $\le 133\,425\text{ ps}$ | $\max(\Delta t_{\text{UWB}}, \Delta t_{\text{laser}}) \le 133\,425\text{ ps}$ |
| **RTT-budsjett ($20{,}0\text{ m}$ sjøvann)** | Absorberes raskt | **$\le 177\,989\text{ ps}$ ($532\text{ nm}$, $n=1{,}334$)** | $532\text{ nm}$ undervannslaser |
| **Stopper ved innervegg?** | Nei (går gjennom gips/tre) | **Ja ($100\,\%$ okklusjonsskranke)** | **Sikrer samme fysiske rom** |
| **RF-utslipp & metallekko** | Lavt, men kan speiles i stål | **$0\,\mu\text{W}$ RF-utslipp, null metallekko** | Kan kjøre rent optisk ved RF-støy |

---

## 4. Bevisgrense og lokal verifikasjon (`L1` / `L1.5` vs. `HOLD`)

* **Hva som er bevist lokalt (`L1` / `L1.5`):** Den heltallsfrie portlogikken (`infranett_laser_fso_witness_engine.py`, ISO C11 `infranett_phronesis_hal.c` og SystemVerilog-2012 RTL `w_laser_fso_532nm_gate.sv`) er testet med `9/9` Python-tester og `10/10` RTL-paritetssjekker (`XOR == 0`, `0 float`). Append-only `SHA-256` `WAL`-kjeder lagres med `fsync()`, og er programvarekjeder, ikke fysisk WORM-maskinvare.
* **Hva som står i `HOLD` (`L2–L3`):** Fysiske $1550\text{ nm}$ øyesikre lasermoduler, $532\text{ nm}$ undervannstransceivere og safir-optokoblere i felt holdes i `HOLD` inntil fysisk laboratorie- og feltprøving gjennomføres.
