#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic L1 Verifier: Quantum Evidential Grammar Gate (v0.2)
=================================================================
Surface          : L2_GATE/verify_quantum_evidential_grammar_gate.py
Companion Note   : L3_NOTES/QUANTUM_GRAMMAR.md (Section XI)
Dependencies     : Python Standard Library ONLY (ast, dataclasses, enum, hashlib, json, pathlib, unittest)
Arithmetic       : Exact integer arithmetic ONLY (zero floating-point literals, zero true-division)
Epistemic Tier   : L1 Deterministic Software Verifier (PHYSICAL_AUTHORITY = NONE)
Epistemic Bound  : INSPIRED_BY != IMPLEMENTS != PROVES
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from enum import IntEnum
import hashlib
import json
from pathlib import Path
import unittest

STANDALONE_COMMIT_AUTHORITY = "NONE"
PHYSICAL_AUTHORITY = "NONE"

SECTOR_DENOM = 10_000
SECTOR_MIN = 1_500
SECTOR_MAX = 8_500
MAX_CURVATURE = 120
MAX_PHASE_SPAN_MRAD = 1_570
MAX_ACTUATOR_MV = 5_000
GENESIS_HASH = "0" * 64


def require_strict_int(val: object, name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"STRICT_INT_REQUIRED::{name}")
    return val


class GateVerdict(IntEnum):
    KILL = 0x00
    HOLD = 0x3C
    TRAP = 0x5A
    OPEN = 0xA5


class EvidentialSuffix(IntEnum):
    CAND = 1
    TRACE = 2
    DIRECT = 3


def parse_evidential_clause(clause: str) -> tuple[bool, EvidentialSuffix | None, int, str]:
    """Parse a flat quantum realization clause requiring {-CAND, -TRACE, -DIRECT} and depth <= 1."""
    if not isinstance(clause, str) or not clause.strip():
        return False, None, 0, "EMPTY_CLAUSE"
    stripped = clause.strip()

    depth = 0
    max_depth = 0
    for ch in stripped:
        if ch in "([":
            depth += 1
            if depth > max_depth:
                max_depth = depth
        elif ch in ")]":
            depth -= 1
            if depth < 0:
                return False, None, max_depth, "UNBALANCED_BRACKETS"
    if depth != 0:
        return False, None, max_depth, "UNBALANCED_BRACKETS"
    if max_depth > 1:
        return False, None, max_depth, "RECURSIVE_NESTING_PROHIBITED"

    compact = "".join(stripped.split())
    if "RAW->COMMITTED" in compact or "CAND->OPEN" in compact or "O->@" in compact:
        return False, None, max_depth, "DIRECT_SHORTCUT_PROHIBITED"

    tokens = stripped.split()
    last_tok = tokens[-1]
    suffix_map = {
        "-CAND": EvidentialSuffix.CAND,
        "-TRACE": EvidentialSuffix.TRACE,
        "-DIRECT": EvidentialSuffix.DIRECT,
    }
    if last_tok not in suffix_map:
        return False, None, max_depth, "MISSING_EVIDENTIAL_SUFFIX"

    return True, suffix_map[last_tok], max_depth, "CLAUSE_OK"


@dataclass(frozen=True)
class QuantumFrameInput:
    tick: int
    clause: str
    amp_a_num: int
    amp_b_num: int
    q_pos: int
    phase_a_mrad: int
    phase_b_mrad: int
    witness_id: str = ""
    l01_reset_pin: int = 0
    hw_kill_n: int = 1


@dataclass(frozen=True)
class GateStepResult:
    verdict: GateVerdict
    voltage_mv: int
    frames_seen: int
    curvature: int
    phase_span_mrad: int
    witness_head: str
    reason: str


class QuantumEvidentialGate:
    """Stateful 0-float evidential quantum realization gate enforcing KILL > TRAP > HOLD > OPEN."""

    def __init__(self) -> None:
        self.prev_tick: int = 0
        self.frames_seen: int = 0
        self.q_hist: list[int] = []
        self.kill_latched: bool = False
        self.trap_latched: bool = False
        self.prev_l01_pin: int = 0
        self.witness_head: str = GENESIS_HASH

    def _chain_witness(self, frame: QuantumFrameInput, verdict: GateVerdict, reason: str) -> str:
        payload = (
            f"{self.witness_head}|{frame.tick}|{frame.clause.strip()}|"
            f"{int(verdict):#04x}|{reason}|{frame.witness_id}"
        ).encode("utf-8")
        self.witness_head = hashlib.sha256(payload).hexdigest()
        return self.witness_head

    def step(self, frame: QuantumFrameInput) -> GateStepResult:
        tick = require_strict_int(frame.tick, "tick")
        a_num = require_strict_int(frame.amp_a_num, "amp_a_num")
        b_num = require_strict_int(frame.amp_b_num, "amp_b_num")
        q_pos = require_strict_int(frame.q_pos, "q_pos")
        phi_a = require_strict_int(frame.phase_a_mrad, "phase_a_mrad")
        phi_b = require_strict_int(frame.phase_b_mrad, "phase_b_mrad")
        l01_pin = require_strict_int(frame.l01_reset_pin, "l01_reset_pin")
        hw_kill_n = require_strict_int(frame.hw_kill_n, "hw_kill_n")

        if hw_kill_n == 0 or tick <= self.prev_tick:
            self.kill_latched = True
            wh = self._chain_witness(frame, GateVerdict.KILL, "HW_KILL_OR_NON_MONOTONIC_TICK")
            return GateStepResult(GateVerdict.KILL, 0, self.frames_seen, 0, 0, wh, "HW_KILL_OR_NON_MONOTONIC_TICK")

        self.prev_tick = tick
        rising_l01 = self.prev_l01_pin == 0 and l01_pin == 1
        self.prev_l01_pin = l01_pin

        clause_ok, suffix, _, clause_reason = parse_evidential_clause(frame.clause)
        if not clause_ok or suffix is None:
            self.kill_latched = True
            wh = self._chain_witness(frame, GateVerdict.KILL, clause_reason)
            return GateStepResult(GateVerdict.KILL, 0, self.frames_seen, 0, 0, wh, clause_reason)

        norm_sq = a_num * a_num + b_num * b_num
        if norm_sq <= 0:
            if self.kill_latched:
                wh = self._chain_witness(frame, GateVerdict.KILL, "KILL_LATCHED")
                return GateStepResult(GateVerdict.KILL, 0, self.frames_seen, 0, 0, wh, "KILL_LATCHED")
            return GateStepResult(GateVerdict.HOLD, 0, self.frames_seen, 0, 0, self.witness_head, "ZERO_NORM_HOLD")

        a_sq = a_num * a_num
        if a_sq * SECTOR_DENOM > SECTOR_MAX * norm_sq:
            self.kill_latched = True
            wh = self._chain_witness(frame, GateVerdict.KILL, "SECTOR_OVERFLOW_KILL")
            return GateStepResult(GateVerdict.KILL, 0, self.frames_seen, 0, 0, wh, "SECTOR_OVERFLOW_KILL")

        self.q_hist.append(q_pos)
        if len(self.q_hist) > 3:
            self.q_hist.pop(0)
        self.frames_seen += 1

        curvature = 0
        if len(self.q_hist) == 3:
            curvature = abs(self.q_hist[2] - 2 * self.q_hist[1] + self.q_hist[0])
        phase_span = abs(phi_a - phi_b)

        # Trip-free L01 reset clears latches only when active faults are physically absent
        fault_active = (
            curvature > MAX_CURVATURE
            or phase_span > MAX_PHASE_SPAN_MRAD
            or a_sq * SECTOR_DENOM < SECTOR_MIN * norm_sq
        )
        if rising_l01 and not fault_active and suffix != EvidentialSuffix.DIRECT:
            self.kill_latched = False
            self.trap_latched = False
            return GateStepResult(GateVerdict.HOLD, 0, self.frames_seen, curvature, phase_span, self.witness_head, "L01_RISING_CLEAR_TO_HOLD")

        if self.kill_latched:
            return GateStepResult(GateVerdict.KILL, 0, self.frames_seen, curvature, phase_span, self.witness_head, "KILL_LATCHED")

        if phase_span > MAX_PHASE_SPAN_MRAD or curvature > MAX_CURVATURE:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, "PHASE_SPAN_OR_CURVATURE_TRAP")
            return GateStepResult(GateVerdict.TRAP, 0, self.frames_seen, curvature, phase_span, wh, "PHASE_SPAN_OR_CURVATURE_TRAP")

        if self.trap_latched:
            return GateStepResult(GateVerdict.TRAP, 0, self.frames_seen, curvature, phase_span, self.witness_head, "TRAP_LATCHED")

        # Mandatory startup HOLD across first 2 clock cycles (< 3 verified frames)
        if self.frames_seen < 3:
            if suffix == EvidentialSuffix.DIRECT:
                self.trap_latched = True
                wh = self._chain_witness(frame, GateVerdict.TRAP, "PREMATURE_DIRECT_CLAIM_IN_STARTUP")
                return GateStepResult(GateVerdict.TRAP, 0, self.frames_seen, curvature, phase_span, wh, "PREMATURE_DIRECT_CLAIM_IN_STARTUP")
            return GateStepResult(GateVerdict.HOLD, 0, self.frames_seen, curvature, phase_span, self.witness_head, "STARTUP_2CYCLE_HOLD")

        if a_sq * SECTOR_DENOM < SECTOR_MIN * norm_sq:
            return GateStepResult(GateVerdict.HOLD, 0, self.frames_seen, curvature, phase_span, self.witness_head, "AMPLITUDE_TOO_THIN_HOLD")

        if suffix == EvidentialSuffix.CAND:
            return GateStepResult(GateVerdict.HOLD, 0, self.frames_seen, curvature, phase_span, self.witness_head, "CANDIDATE_REVERSIBLE_HOLD")

        if suffix == EvidentialSuffix.TRACE:
            return GateStepResult(GateVerdict.HOLD, 0, self.frames_seen, curvature, phase_span, self.witness_head, "TRACE_CURVATURE_HOLD")

        # EvidentialSuffix.DIRECT requires non-empty external witness
        if not frame.witness_id.strip():
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, "DIRECT_WITHOUT_EXTERNAL_WITNESS_TRAP")
            return GateStepResult(GateVerdict.TRAP, 0, self.frames_seen, curvature, phase_span, wh, "DIRECT_WITHOUT_EXTERNAL_WITNESS_TRAP")

        wh = self._chain_witness(frame, GateVerdict.OPEN, "DIRECT_WITNESSED_OPEN")
        return GateStepResult(GateVerdict.OPEN, MAX_ACTUATOR_MV, self.frames_seen, curvature, phase_span, wh, "DIRECT_WITNESSED_OPEN")


def _count_float_and_div_ast(path: Path) -> int:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    bad = 0
    fl_name = "fl" + "oat"
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and type(node.value).__name__ == fl_name:
            bad += 1
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in (fl_name, "time", "cos", "sin"):
            bad += 1
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            bad += 1
    return bad


class TestQuantumEvidentialGrammarGate(unittest.TestCase):
    def test_01_ast_zero_float_zero_truediv(self) -> None:
        self.assertEqual(_count_float_and_div_ast(Path(__file__).resolve()), 0)

    def test_02_startup_hold_and_evidential_suffixes(self) -> None:
        gate = QuantumEvidentialGate()
        r1 = gate.step(QuantumFrameInput(1, "(PSI -> RHO_TILDE) -CAND", 7, 7, 100, 100, 300))
        self.assertEqual(r1.verdict, GateVerdict.HOLD)
        self.assertEqual(r1.voltage_mv, 0)
        r2 = gate.step(QuantumFrameInput(2, "(RHO -> RHO_TILDE) -TRACE", 7, 7, 110, 100, 300))
        self.assertEqual(r2.verdict, GateVerdict.HOLD)
        r3 = gate.step(QuantumFrameInput(3, "(RHO -> RHO_TILDE) -TRACE", 7, 7, 122, 100, 300))
        self.assertEqual(r3.verdict, GateVerdict.HOLD)
        self.assertEqual(r3.curvature, 2)
        r4 = gate.step(QuantumFrameInput(4, "(RHO -> RHO_TILDE) -DIRECT", 7, 7, 134, 100, 300, witness_id="W-EXT-01"))
        self.assertEqual(r4.verdict, GateVerdict.OPEN)
        self.assertEqual(r4.voltage_mv, 5_000)

    def test_03_unwitnessed_direct_and_phase_span_trigger_trap(self) -> None:
        gate = QuantumEvidentialGate()
        gate.step(QuantumFrameInput(1, "PSI -CAND", 7, 7, 10, 100, 200))
        gate.step(QuantumFrameInput(2, "PSI -TRACE", 7, 7, 20, 100, 200))
        trapped = gate.step(QuantumFrameInput(3, "PSI -DIRECT", 7, 7, 30, 100, 200, witness_id=""))
        self.assertEqual(trapped.verdict, GateVerdict.TRAP)
        self.assertEqual(trapped.voltage_mv, 0)

        gate2 = QuantumEvidentialGate()
        gate2.step(QuantumFrameInput(1, "PSI -CAND", 7, 7, 10, 100, 200))
        gate2.step(QuantumFrameInput(2, "PSI -TRACE", 7, 7, 20, 100, 200))
        span_trap = gate2.step(QuantumFrameInput(3, "PSI -TRACE", 7, 7, 30, 0, 2500))
        self.assertEqual(span_trap.verdict, GateVerdict.TRAP)
        self.assertEqual(span_trap.voltage_mv, 0)

    def test_04_recursive_nesting_and_missing_suffix_kill(self) -> None:
        gate = QuantumEvidentialGate()
        nested = gate.step(QuantumFrameInput(1, "(PSI (RHO -> RHO_TILDE)) -CAND", 7, 7, 10, 0, 100))
        self.assertEqual(nested.verdict, GateVerdict.KILL)
        self.assertEqual(nested.reason, "RECURSIVE_NESTING_PROHIBITED")

        gate2 = QuantumEvidentialGate()
        bare = gate2.step(QuantumFrameInput(1, "PSI -> RHO_TILDE", 7, 7, 10, 0, 100))
        self.assertEqual(bare.verdict, GateVerdict.KILL)
        self.assertEqual(bare.reason, "MISSING_EVIDENTIAL_SUFFIX")

    def test_05_cand_to_open_shortcut_and_sector_overflow_kill(self) -> None:
        gate = QuantumEvidentialGate()
        sc = gate.step(QuantumFrameInput(1, "CAND -> OPEN -CAND", 7, 7, 10, 0, 100))
        self.assertEqual(sc.verdict, GateVerdict.KILL)
        self.assertEqual(sc.reason, "DIRECT_SHORTCUT_PROHIBITED")

        gate2 = QuantumEvidentialGate()
        ov = gate2.step(QuantumFrameInput(1, "PSI -CAND", 95, 5, 10, 0, 100))
        self.assertEqual(ov.verdict, GateVerdict.KILL)
        self.assertEqual(ov.reason, "SECTOR_OVERFLOW_KILL")

    def test_06_trip_free_l01_clearance_only_when_fault_gone(self) -> None:
        gate = QuantumEvidentialGate()
        gate.step(QuantumFrameInput(1, "PSI -CAND", 7, 7, 10, 100, 200))
        gate.step(QuantumFrameInput(2, "PSI -TRACE", 7, 7, 20, 100, 200))
        self.assertEqual(
            gate.step(QuantumFrameInput(3, "PSI -DIRECT", 7, 7, 30, 100, 200, witness_id="")).verdict,
            GateVerdict.TRAP,
        )
        # Fault still present (phase span exceeded) overrides L01 reset
        still_trapped = gate.step(QuantumFrameInput(4, "PSI -CAND", 7, 7, 40, 0, 3000, l01_reset_pin=1))
        self.assertEqual(still_trapped.verdict, GateVerdict.TRAP)
        # Drop L01 pin then rising edge with clean input clears back to HOLD
        gate.step(QuantumFrameInput(5, "PSI -CAND", 7, 7, 50, 100, 200, l01_reset_pin=0))
        cleared = gate.step(QuantumFrameInput(6, "PSI -CAND", 7, 7, 60, 100, 200, l01_reset_pin=1))
        self.assertEqual(cleared.verdict, GateVerdict.HOLD)
        self.assertEqual(cleared.reason, "L01_RISING_CLEAR_TO_HOLD")


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestQuantumEvidentialGrammarGate)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        return 1
    gate = QuantumEvidentialGate()
    gate.step(QuantumFrameInput(1, "(PSI -> RHO_TILDE) -CAND", 7, 7, 100, 100, 250))
    gate.step(QuantumFrameInput(2, "(RHO -> RHO_TILDE) -TRACE", 7, 7, 110, 100, 250))
    r3 = gate.step(QuantumFrameInput(3, "(RHO -> RHO_TILDE) -DIRECT", 7, 7, 121, 100, 250, witness_id="W-QG-V02"))
    summary = {
        "arithmetic_domain": "EXACT_INT_ZERO_FLOAT_ZERO_DIV",
        "epistemic_boundary": "INSPIRED_BY != IMPLEMENTS != PROVES",
        "legal_authority": "NONE_HUMAN_L01_REQUIRED",
        "sample_open_verdict": r3.verdict.name,
        "sample_witness_head": r3.witness_head,
        "tests_passed": result.testsRun,
        "verdict": "HOLD_READY_FOR_W2",
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
