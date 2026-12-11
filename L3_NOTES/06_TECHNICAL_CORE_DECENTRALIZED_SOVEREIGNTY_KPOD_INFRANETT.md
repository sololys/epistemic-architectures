# Technical Core: Local-First Nitrogen Synthesis (`K-POD`) and Relativistic Perimeter Gate (`Infranett`)
### *Physical Consequence Boundaries, Zero-Float Interlocks, and Append-Only Hash-Chain Persistence*

> **Document ID:** `TECH-CORE-KPOD-INFRANETT-TORJUSEN-2026-v1.1`  
> **Author:** Marius Egerhei Torjusen (ORCID: [0009-0006-0431-6637](https://orcid.org/0009-0006-0431-6637))  
> **Location:** Risør, Norway  
> **Epistemic Boundary:** `INSPIRED_BY != IMPLEMENTS != PROVES` (`L1` / `L1.5` software and RTL simulation verified locally; physical hardware in `HOLD`)

---

## 1. Ground State and One-Way Gate Law

Modern industrial control systems often assume that remote cloud connectivity is cheap, fast, and benign. When a fiber trunk is severed or a wireless link is relayed across continents, fail-open controllers either stall or let forged state cross onto physical relays.

I isolate local actuation behind a fail-closed boundary (`KILL > TRAP > HOLD > OPEN`). Proposed actions remain unpowered proposals in `HOLD` (`0.00 V DC`, `0x3C`) until every constraint in the admissible box `K` clears without floating-point rounding (`0 float`), a write-ahead log entry commits via POSIX `fsync()`, and an explicit external witness `W_ext` closes the switch to `5.00 V DC` (`OPEN`, `0xA5`).

```text
+-----------------------------------------------------------------------------+
| LOCAL-FIRST CONSEQUENCE STACK (0.00 V DC REST -> 5.00 V DC AUTHORIZED)      |
+-----------------------------------------------------------------------------+
| BOUNDARY 4 | Optical / UWB Gate : dt_RTT <= 133,425 ps (20.0 m) + 1550 nm   |
| BOUNDARY 3 | Crash Ledger (WAL) : fsync(COMMIT) < RAM-Mutation < Peer-ACK   |
| BOUNDARY 2 | Relay & Watchdog   : 12.5 us FPGA trip-free L01 crowbar (0 V) |
| BOUNDARY 1 | K-POD Reactor Cell : <= 998 mV UOR, 51,488 mg == 51,488 mg     |
+-----------------------------------------------------------------------------+
```

---

## 2. `K-POD` Electrochemical Balance and Interlock Envelope

Rather than compressing nitrogen and hydrogen at `400 C` and `200 bar`, the `K-POD` electrochemical branch couples low-temperature nitrogen reduction with anodic urea oxidation (`UOR`). Every operational check uses exact integer units (`mg`, `mmol`, `mV`, `ppb`, `uOhm`) so software and hardware gates agree bit-for-bit:

* **Closed stoichiometric ledger (`3,000 mmol e-` basis):** `500 mmol` urea (`30,000 mg`) + `500 mmol` water (`9,000 mg`) + `446 mmol` cathode nitrogen (`12,488 mg`) totals `51,488 mg` in, balancing cleanly to `14,000 mg` anode nitrogen + `22,000 mg` carbon dioxide + `15,164 mg` ammonia + `324 mg` hydrogen (`51,488 mg` out, residual `0 mg`, `0 mg O2`).
* **Low-voltage anode depolarization:** Substituting UOR (`+0.37 V`) for oxygen evolution (`+1.23 V`) keeps modeled cell terminal voltage below `998 mV` while directing the `324 mg` scrubbed hydrogen side-stream away from subcritical thermal loops toward lignin hydrodeoxygenation (`C8-POD`).
* **Trip-free hardware watchdog:** Oxygen ingress (`O2 > 100 ppb` / fault flag), high-frequency resistance shorting (`r_hfr <= 20 uOhm`), or pressure overrun (`> 2,500 mbar` mechanical relief valve) cuts power to `0.00 V DC` within one `12.5 us` control cycle (`80 kHz`).

---

## 3. `Infranett` Distance-Bounding and Air-Gap Couriers

Radio signal strength (`RSSI`, $P_r \propto P_t / r^2$) proves nothing about physical distance because a directional antenna and amplifier can make a sender `500 m` away look closer than a hand two meters from the box.

I replace signal-strength heuristics with speed-of-light Time-of-Flight (`UWB IEEE 802.15.4z`) paired with a `1550 nm` coherent optical line-of-sight lock inside the same enclosed room:

* **Verifier-measured `133,425 ps` window (`20.0 m` in air):** Only the local verifier's own monotonic round-trip delta $t_{\text{rx}} - t_{\text{tx}} \le 133\,425\text{ ps}$ is admitted. Client-reported turnaround offsets ($t_3 - t_2$) are never subtracted, preventing remote callers from inflating their claimed processing delay to spoof proximity.
* **Room occlusion and WAN lock:** Radio waves pass through drywall and glass, whereas coherent `1550 nm` light stops at opaque walls (`OPTICAL_LOS_BROKEN -> HOLD`). Any attempt by a remote WAN channel (`src_wan = 1`) to assert immediate `OPEN` cuts directly to `KILL` (`0x00`).
* **Air-gap courier transport:** Across disconnected coastal stretches, sealed capsules (`Noise_KK` mutual static keys, `Ed25519` over canonical bytes, and `87.85 GHz` honeycomb waveguide shielding + sapphire optical window) carry updates physically on foot, by vessel, or by vehicle.

---

## 4. Durable-First Crash Consistency (`fsync < RAM < ACK`)

An authorization bit kept only in volatile RAM breaks causal history if power drops between acknowledgement and disk write. Every local node enforces strict commit ordering before exposing updated state:

$$\text{fsync}(\text{COMMIT}) \prec \text{RAM-Mutation} \prec \text{Network-ACK}$$

Software write-ahead logs (`0600` file descriptors with `EINTR`-safe writes and `fsync` on both file and directory) are **append-only `SHA-256` hash chains**, not physical WORM hardware. Any `ENOSPC` write failure or chain break leaves in-memory state untouched and forces `GATE::KILL` (`0x00`).

---

## 5. Non-Borrowing Evidence Matrix (`INSPIRED_BY != IMPLEMENTS != PROVES`)

| Layer | Scope | What Is Actually Demonstrated | Boundary |
| :--- | :--- | :--- | :--- |
| **`L0`** | Conservation & geometry | Mass-charge integer conservation, Landauer erasure lower bound ($k_B T \ln 2$), and Minkowski round-trip bounds ($ds^2 \le 0$). | Mathematical law does not verify physical parts. |
| **`L1 / L1.5`** | Software & RTL parity | Deterministic integer Python, ISO C11 (`-mgeneral-regs-only`, UBSan/ASan), `#![no_std]` Rust, and `iverilog -g2012` RTL (`XOR == 0`, `0 float`). | Software verification is not wet-lab chemistry or field certification. |
| **`L2 / L3`** | Physical bench & field (`HOLD`) | Physical `$^1\text{H-NMR}$` (`72.5 Hz` doublet for `15N2`), continuous electrochemical stack runs, UWB STS silicon, and optical transceivers. | Held strictly in `HOLD` until laboratory and field measurements exist. |
