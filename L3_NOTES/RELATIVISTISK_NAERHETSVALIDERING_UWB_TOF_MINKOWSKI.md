# Relativistisk nærhetsvalidering: Lysets gangtid som fysisk skranke

**Forfatter:** Marius Egerhei Torjusen (ORCID: [0009-0006-0431-6637](https://orcid.org/0009-0006-0431-6637))  
**Sted:** Risør, Norge  
**Epistemisk ramme:** `INSPIRED_BY != IMPLEMENTS != PROVES` (`L1` / `L1.5` heltallssimulering og RTL er lokalt verifisert; fysisk maskinvare står i `HOLD`)

---

## 1. Problemet med signalstyrke og trådløs tillit

Når du låser opp en dør med telefonen eller kobler deg til et lokalt nettverk, stoler systemene på at kryptografiske nøkler også beviser hvor du står. Det gjør de ikke.

I et klassisk **reléangrep** fanger en angriper opp radiosignalet fra en autorisert enhet langt unna, sender pakkene over fiber eller mobilnett til en liten boks rett foran døren, og spiller dem av. Dersom mottakeren bare måler signalstyrke (`RSSI`, $P_r \propto P_t / r^2$), kan en kraftig retningsantenne og en forsterker få et rop fra $500\text{ meter}$ unna til å se ut som en hvisking på to meters hold.

For å stanse reléangrep uten å stole på sendeeffekten, binder jeg adgangskontrollen i **Infranett** til den ene størrelsen ingen forsterker kan øke: lysets hastighet i vakuum ($c = 299\,792\,458\text{ m/s}$).

---

## 2. Heltallig tidsvindu ($133\,425\text{ ps}$) og reléfellen ($t_3 - t_2$)

Med **Ultra-Wideband (UWB IEEE 802.15.4z)** sender den fastmonterte noden ut en engangs kryptografisk utfordring ved tidspunkt $t_{\text{tx}}$ og stempler når det signerte svaret kommer tilbake ved tidspunkt $t_{\text{rx}}$.

```text
LOKAL NODE A (VERIFIKATOR)                      ENHET B (INNENFOR 20,0 M)
  |                                                    |
  |--- 1. Utfordring: Nonce N_ephem, logg t_tx ------->|
  |                                                    | (Mottar, signerer)
  |<-- 2. Svar: Signert kvittering --------------------|
  |
  +-- Sjekker KUN lokal totaltid: dt_RTT = t_rx - t_tx <= 133 425 ps
```

En klassisk sikkerhetsfelle i enkle ToF-formler er å skrive $\Delta t_{\text{ToF}} = [(t_4 - t_1) - (t_3 - t_2)] / 2$, der man trekker fra tiden $(t_3 - t_2)$ som klienten selv hevder å ha brukt på å signere. **Det åpner porten for juks:** En angriper $500\text{ meter}$ unna kan ganske enkelt oppgi et oppblåst svarvindu $t_3 - t_2$, slik at den beregnede gangtiden krymper ned i godkjent sone.

Derfor bruker konsekvensporten i Infranett utelukkende **verifikatorens egen urørte totaltid** i hele pikosekunder uten flyttall (`0 float`):

$$\Delta t_{\text{RTT}} = t_{\text{rx}} - t_{\text{tx}} \le \left\lfloor \frac{2 \cdot 20\,000\text{ mm} \cdot 10^9}{299\,792\,458} \right\rfloor = \mathbf{133\,425\text{ pikosekunder}}$$

Et operativsystem som Linux eller Windows skaper $25\,000$ til $500\,000\text{ ns}$ tilfeldig avbruddsstøy, noe som ville druknet en frist på $133{,}425\text{ ns}$. Selve tidsstemplingen hører derfor hjemme nede i dedikert `L1`-silisium (maskinvareteller og kryptografisk korrelator), mens programvaren etterpå verifiserer signaturen og heltallsbudsjettet.

---

## 3. Regnestykket mot et $500\text{ meters}$ reléangrep

For en ærlig enhet som står inne i rommet, tar lyset frem og tilbake maksimalt $133\,425\text{ ps}$. Kommer pakken via et relé $500\text{ meter}$ unna ($\Delta r = 1000\text{ meter}$ tur-retur), setter fysikken en absolutt nedre grense uansett hvor rask elektronikk angriperen eier:

$$\Delta t_{\text{min}} = \frac{1000{,}0\text{ m}}{299\,792\,458\text{ m/s}} \approx 3\,335\,640\text{ ps}$$

| Størrelse | Lokal enhet ($15\text{ m}$) | Reléangrep ($500\text{ m}$) |
| :--- | :--- | :--- |
| **Fysisk strekning tur-retur ($\Delta r$)** | $30{,}0\text{ m}$ | $1000{,}0\text{ m}$ |
| **Minste reisetid ($\Delta t_{\text{RTT}}$)** | $\approx 100\,070\text{ ps}$ | $\approx 3\,335\,640\text{ ps}$ |
| **Minkowski-intervall ($ds^2 = \Delta r^2 - c^2 \Delta t^2$)** | $\le 0$ (tidslignende) | $> 0$ (romlignende ved forsøk på $< 133\,425\text{ ps}$) |
| **Portens dom** | **Kan gå til `OPEN` med gyldig vitne** | **Kuttes til `KILL` (`0,00 V DC`)** |

---

## 4. Fra romlignende brudd til $0{,}00\text{ V DC}$ hvile

Et feil-åpent system prøver å gjette seg videre når nettet lugger. I Infranett er standardtilstanden alltid strømløs hvile (`HOLD`, `0,00 V DC`):

* **`5,00 V DC` (`OPEN`, `0xA5`):** Bare når totaltiden $\Delta t_{\text{RTT}} \le 133\,425\text{ ps}$, det optiske vegglåset bekrefter samme rom, og hendelsen er skrevet sikkert ned i en lokal append-only `SHA-256` hash-kjede (`fsync()` før minneendring), kan porten slippe gjennom spenning. *(Merk at en programvarebasert `WAL` med `fsync()` er en append-only hash-kjede på lagringsmediet, ikke fysisk WORM-maskinvare.)*
* **`0,00 V DC` (`HOLD` / `KILL`):** Ved utløpt frist, brutt siktlinje eller feil i loggkjeden faller styrespenningen til null volt, og returfjærer eller aktiv kortslutning (`crowbar`) legger aktuatoren død uavhengig av hva operativsystemet gjør videre.

---

## 5. Ærlig avgrensning (`L0 / L1 / L2–L3`)

* **Matematisk ramme (`L0`):** Minkowski-linjeelementet $ds^2 = -c^2 (\Delta t)^2 + (\Delta r)^2$ og lyshastigheten $c$ er fast fysikk, ikke programvarebevis.
* **Lokal kode og RTL (`L1` / `L1.5`):** Flyttallsfri pikosekundssjekk (`<= 133 425 ps`), tilstandsmaskiner og `fsync()`-logg er verifisert deterministisk i programvare og syntetiserbar RTL (`0 float`).
* **Fysisk rigg (`L2–L3` i `HOLD`):** Fysiske `IEEE 802.15.4z STS`-brikker med pikosekunds maskinvarestempel og fysiske brytere i felt står fortsatt i `HOLD` inntil praktisk prøving på benk og anlegg foreligger.
