#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic L1 Verifier: Quantum Evidential Grammar v0.3 Addendum (0 float)
=============================================================================
Surface          : L2_GATE/verify_quantum_evidential_grammar_v0_3_gate.py
Companion Note   : L3_NOTES/QUANTUM_GRAMMAR.md (Section XII)
Frozen Prior     : L2_GATE/verify_quantum_evidential_grammar_gate.py (v0.2 untouched)
Dependencies     : Python Standard Library ONLY
Arithmetic       : Exact 67-bit Born bounds & exact integers (0 float, 0 true-div)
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

BORN_COEFF_SMALL = 3
BORN_COEFF_LARGE = 17
INT32_MIN = -2_147_483_648
INT32_MAX = 2_147_483_647
INT64_MIN = -9_223_372_036_854_775_808
INT64_MAX = 9_223_372_036_854_775_807
UINT64_MAX = 18_446_744_073_709_551_615

MAX_CLAUSE_BYTES = 32
MAX_CURVATURE_DEFAULT = 120
MAX_PHASE_SPAN_DEFAULT = 1_570
DEFAULT_RING_PERIOD_N = 3_564
MAX_WITNESS_AGE_TICKS = 16
MAX_ACTUATOR_MV = 5_000
GENESIS_HASH = "0" * 64


def is_strict_int(val: object) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


class GateVerdict(IntEnum):
    KILL = 0x00
    HOLD = 0x3C
    TRAP = 0x5A
    OPEN = 0xA5


class EvidentialSuffix(IntEnum):
    CAND = 1
    TRACE = 2
    DIRECT = 3


class ParseDisposition(IntEnum):
    OK = 0
    PARSE_TRAP = 1
    PARSE_KILL = 2


@dataclass(frozen=True)
class ClauseParseV03:
    disposition: ParseDisposition
    suffix: EvidentialSuffix | None
    max_depth: int
    reason: str


def parse_evidential_clause_v03(clause: str) -> ClauseParseV03:
    """Parse a 32B flat clause with a same-cycle 2-bit saturating bracket FSM."""
    if not isinstance(clause, str):
        return ClauseParseV03(ParseDisposition.PARSE_KILL, None, 0, "NON_STRING_CLAUSE_KILL")
    stripped = clause.strip()
    if not stripped:
        return ClauseParseV03(ParseDisposition.PARSE_KILL, None, 0, "EMPTY_CLAUSE_KILL")
    for ch in stripped:
        code = ord(ch)
        if code < 0x20 or code > 0x7E:
            return ClauseParseV03(ParseDisposition.PARSE_KILL, None, 0, "NON_ASCII_CLAUSE_KILL")
    if len(stripped) > MAX_CLAUSE_BYTES:
        return ClauseParseV03(ParseDisposition.PARSE_TRAP, None, 2, "CLAUSE_EXCEEDS_32B_TRAP")

    depth_state = 0
    open_kind = 0
    max_depth = 0
    for ch in stripped:
        if ch in "([":
            if depth_state == 0:
                depth_state = 1
                open_kind = 0 if ch == "(" else 1
                max_depth = 1
            else:
                return ClauseParseV03(
                    ParseDisposition.PARSE_TRAP,
                    None,
                    2,
                    "RECURSIVE_NESTING_DEPTH_GT_1_TRAP",
                )
        elif ch in ")]":
            expected_kind = 0 if ch == ")" else 1
            if depth_state != 1 or open_kind != expected_kind:
                return ClauseParseV03(
                    ParseDisposition.PARSE_TRAP,
                    None,
                    2,
                    "UNBALANCED_OR_MISMATCHED_BRACKET_TRAP",
                )
            depth_state = 0
    if depth_state != 0:
        return ClauseParseV03(
            ParseDisposition.PARSE_TRAP,
            None,
            max_depth,
            "UNBALANCED_OR_MISMATCHED_BRACKET_TRAP",
        )

    compact = "".join(stripped.split())
    if (
        "RAW->COMMITTED" in compact
        or "CAND->OPEN" in compact
        or "CAND->DIRECT" in compact
        or "O->@" in compact
    ):
        return ClauseParseV03(
            ParseDisposition.PARSE_KILL,
            None,
            max_depth,
            "DIRECT_SHORTCUT_PROHIBITED_KILL",
        )

    tokens = stripped.split()
    suffix_map = {
        "-CAND": EvidentialSuffix.CAND,
        "-TRACE": EvidentialSuffix.TRACE,
        "-DIRECT": EvidentialSuffix.DIRECT,
    }
    last_tok = tokens[-1]
    if last_tok not in suffix_map:
        return ClauseParseV03(
            ParseDisposition.PARSE_KILL,
            None,
            max_depth,
            "MISSING_EVIDENTIAL_SUFFIX_KILL",
        )
    if len(tokens) < 2:
        return ClauseParseV03(
            ParseDisposition.PARSE_KILL,
            None,
            max_depth,
            "EMPTY_CLAUSE_STEM_KILL",
        )
    for earlier in tokens[:-1]:
        if earlier in suffix_map:
            return ClauseParseV03(
                ParseDisposition.PARSE_TRAP,
                None,
                max_depth,
                "STACKED_EVIDENTIAL_SUFFIX_TRAP",
            )

    return ClauseParseV03(
        ParseDisposition.OK,
        suffix_map[last_tok],
        max_depth,
        "FLAT_CLAUSE_OK",
    )


def compute_circular_phase_span(phi_a: int, phi_b: int, ring_period_n: int) -> tuple[bool, int]:
    """Enforce 0 <= phi < N (N >= 2) and return shortest modular arc without division."""
    if ring_period_n < 2 or phi_a < 0 or phi_b < 0 or phi_a >= ring_period_n or phi_b >= ring_period_n:
        return False, 0
    hi = phi_a if phi_a > phi_b else phi_b
    lo = phi_b if phi_a > phi_b else phi_a
    d = hi - lo
    comp = ring_period_n - d
    span = d if d < comp else comp
    return True, span


@dataclass(frozen=True)
class QuantumFrameV03:
    seq_tick: int
    cand_id: int
    wit_id: int
    witness_age_ticks: int
    clause: str
    amp_a_num: int
    amp_b_num: int
    q_pos: int
    phase_a: int
    phase_b: int
    ring_period_n: int = DEFAULT_RING_PERIOD_N
    max_curvature: int = MAX_CURVATURE_DEFAULT
    max_phase_span: int = MAX_PHASE_SPAN_DEFAULT
    requested_mv: int = MAX_ACTUATOR_MV
    l01_reset_pin: int = 0
    hw_kill_n: int = 1


@dataclass(frozen=True)
class GateStepResultV03:
    verdict: GateVerdict
    voltage_mv: int
    frames_seen: int
    kappa_s34: int
    curvature_abs: int
    phase_span: int
    witness_head: str
    reason: str


class QuantumEvidentialGateV03:
    """Synchronous hardware-locked 0-float gate with 67-bit Born bounds and terminal KILL."""

    def __init__(self) -> None:
        self.prev_tick: int = 0
        self.tick_seen: bool = False
        self.frames_seen: int = 0
        self.q_prev2: int = 0
        self.q_prev1: int = 0
        self.q_curr: int = 0
        self.kill_latched: bool = False
        self.trap_latched: bool = False
        self.prev_l01_pin: int = 0
        self.last_open_cand_id: int = 0
        self.witness_head: str = GENESIS_HASH

    def _chain_witness(
        self,
        frame: QuantumFrameV03,
        verdict: GateVerdict,
        voltage_mv: int,
        kappa_s34: int,
        curvature_abs: int,
        phase_span: int,
        reason: str,
    ) -> str:
        payload = {
            "prev": self.witness_head,
            "seq_tick": frame.seq_tick,
            "cand_id": frame.cand_id,
            "wit_id": frame.wit_id,
            "witness_age_ticks": frame.witness_age_ticks,
            "clause": frame.clause.strip(),
            "q_pos": frame.q_pos,
            "kappa_s34": kappa_s34,
            "curvature_abs": curvature_abs,
            "phase_a": frame.phase_a,
            "phase_b": frame.phase_b,
            "ring_period_n": frame.ring_period_n,
            "phase_span": phase_span,
            "amp_a": frame.amp_a_num,
            "amp_b": frame.amp_b_num,
            "requested_mv": frame.requested_mv,
            "voltage_mv": voltage_mv,
            "gate_hex": int(verdict),
            "reason": reason,
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        self.witness_head = hashlib.sha256(raw).hexdigest()
        return self.witness_head

    def step(self, frame: QuantumFrameV03) -> GateStepResultV03:
        ints_ok = all(
            is_strict_int(v)
            for v in (
                frame.seq_tick,
                frame.cand_id,
                frame.wit_id,
                frame.witness_age_ticks,
                frame.amp_a_num,
                frame.amp_b_num,
                frame.q_pos,
                frame.phase_a,
                frame.phase_b,
                frame.ring_period_n,
                frame.max_curvature,
                frame.max_phase_span,
                frame.requested_mv,
                frame.l01_reset_pin,
                frame.hw_kill_n,
            )
        )
        if not ints_ok:
            self.kill_latched = True
            wh = self._chain_witness(frame, GateVerdict.KILL, 0, 0, 0, 0, "NON_INT_OPERAND_KILL")
            return GateStepResultV03(GateVerdict.KILL, 0, self.frames_seen, 0, 0, 0, wh, "NON_INT_OPERAND_KILL")

        rising_l01 = False
        if frame.l01_reset_pin in (0, 1):
            rising_l01 = self.prev_l01_pin == 0 and frame.l01_reset_pin == 1
            self.prev_l01_pin = frame.l01_reset_pin

        if self.kill_latched:
            wh = self._chain_witness(frame, GateVerdict.KILL, 0, 0, 0, 0, "KILL_LATCHED")
            return GateStepResultV03(GateVerdict.KILL, 0, self.frames_seen, 0, 0, 0, wh, "KILL_LATCHED")

        hard_fault = (
            frame.hw_kill_n != 1
            or frame.l01_reset_pin not in (0, 1)
            or frame.cand_id <= 0
            or frame.requested_mv < 0
            or frame.requested_mv > MAX_ACTUATOR_MV
            or frame.q_pos < INT32_MIN
            or frame.q_pos > INT32_MAX
            or frame.amp_a_num < INT32_MIN
            or frame.amp_a_num > INT32_MAX
            or frame.amp_b_num < INT32_MIN
            or frame.amp_b_num > INT32_MAX
            or frame.phase_a < INT64_MIN
            or frame.phase_a > INT64_MAX
            or frame.phase_b < INT64_MIN
            or frame.phase_b > INT64_MAX
            or frame.ring_period_n < 0
            or frame.ring_period_n > UINT64_MAX
            or frame.max_curvature < 0
            or frame.max_curvature > UINT64_MAX
            or frame.max_phase_span < 0
            or frame.max_phase_span > UINT64_MAX
        )
        if hard_fault:
            self.kill_latched = True
            wh = self._chain_witness(frame, GateVerdict.KILL, 0, 0, 0, 0, "HW_KILL_OR_RANGE_FAULT")
            return GateStepResultV03(GateVerdict.KILL, 0, self.frames_seen, 0, 0, 0, wh, "HW_KILL_OR_RANGE_FAULT")

        parsed = parse_evidential_clause_v03(frame.clause)
        if parsed.disposition == ParseDisposition.PARSE_KILL:
            self.kill_latched = True
            wh = self._chain_witness(frame, GateVerdict.KILL, 0, 0, 0, 0, parsed.reason)
            return GateStepResultV03(GateVerdict.KILL, 0, self.frames_seen, 0, 0, 0, wh, parsed.reason)

        a_sq = frame.amp_a_num * frame.amp_a_num
        b_sq = frame.amp_b_num * frame.amp_b_num
        norm_sq = a_sq + b_sq

        # Exact 67-bit shortened Born bound: 3*a^2 > 17*b^2 -> KILL (terminal)
        if norm_sq > 0 and (BORN_COEFF_SMALL * a_sq > BORN_COEFF_LARGE * b_sq):
            self.kill_latched = True
            wh = self._chain_witness(frame, GateVerdict.KILL, 0, 0, 0, 0, "SECTOR_OVERFLOW_KILL")
            return GateStepResultV03(GateVerdict.KILL, 0, self.frames_seen, 0, 0, 0, wh, "SECTOR_OVERFLOW_KILL")

        if self.trap_latched and not rising_l01:
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, 0, 0, 0, "TRAP_LATCHED")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, 0, 0, 0, wh, "TRAP_LATCHED")

        if parsed.disposition == ParseDisposition.PARSE_TRAP:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, 0, 0, 0, parsed.reason)
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, 0, 0, 0, wh, parsed.reason)

        assert parsed.suffix is not None
        if self.tick_seen and frame.seq_tick <= self.prev_tick:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, 0, 0, 0, "NON_MONOTONIC_TICK_TRAP")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, 0, 0, 0, wh, "NON_MONOTONIC_TICK_TRAP")

        ring_ok, phase_span = compute_circular_phase_span(frame.phase_a, frame.phase_b, frame.ring_period_n)
        if not ring_ok:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, 0, 0, 0, "PHASE_OUT_OF_RING_TRAP")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, 0, 0, 0, wh, "PHASE_OUT_OF_RING_TRAP")
        if phase_span > frame.max_phase_span:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, 0, 0, phase_span, "PHASE_SPAN_DRIFT_TRAP")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, 0, 0, phase_span, wh, "PHASE_SPAN_DRIFT_TRAP")

        next_frames = self.frames_seen + 1
        kappa_s34 = 0
        curvature_abs = 0
        if next_frames >= 3:
            kappa_s34 = frame.q_pos - self.q_curr - self.q_curr + self.q_prev1
            curvature_abs = -kappa_s34 if kappa_s34 < 0 else kappa_s34
        if next_frames >= 3 and curvature_abs > frame.max_curvature:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, kappa_s34, curvature_abs, phase_span, "CURVATURE_DRIFT_TRAP")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "CURVATURE_DRIFT_TRAP")

        if parsed.suffix == EvidentialSuffix.TRACE:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, kappa_s34, curvature_abs, phase_span, "TRACE_QUARANTINE_TRAP")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "TRACE_QUARANTINE_TRAP")

        replay_fault = (
            parsed.suffix == EvidentialSuffix.DIRECT
            and self.last_open_cand_id != 0
            and frame.cand_id == self.last_open_cand_id
        )
        if replay_fault:
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, kappa_s34, curvature_abs, phase_span, "REPLAY_DIRECT_TRAP")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "REPLAY_DIRECT_TRAP")

        if parsed.suffix == EvidentialSuffix.DIRECT and (
            next_frames < 3 or frame.wit_id <= 0 or frame.wit_id == frame.cand_id
        ):
            self.trap_latched = True
            wh = self._chain_witness(frame, GateVerdict.TRAP, 0, kappa_s34, curvature_abs, phase_span, "UNWITNESSED_OR_PREMATURE_DIRECT_TRAP")
            return GateStepResultV03(GateVerdict.TRAP, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "UNWITNESSED_OR_PREMATURE_DIRECT_TRAP")

        self.prev_tick = frame.seq_tick
        self.tick_seen = True
        self.q_prev2 = self.q_prev1
        self.q_prev1 = self.q_curr
        self.q_curr = frame.q_pos
        self.frames_seen = next_frames

        if self.trap_latched and rising_l01:
            self.trap_latched = False
            wh = self._chain_witness(frame, GateVerdict.HOLD, 0, kappa_s34, curvature_abs, phase_span, "L01_RISING_CLEAR_TO_HOLD")
            return GateStepResultV03(GateVerdict.HOLD, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "L01_RISING_CLEAR_TO_HOLD")

        if norm_sq == 0:
            wh = self._chain_witness(frame, GateVerdict.HOLD, 0, kappa_s34, curvature_abs, phase_span, "ZERO_NORM_HOLD")
            return GateStepResultV03(GateVerdict.HOLD, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "ZERO_NORM_HOLD")

        if BORN_COEFF_LARGE * a_sq < BORN_COEFF_SMALL * b_sq:
            wh = self._chain_witness(frame, GateVerdict.HOLD, 0, kappa_s34, curvature_abs, phase_span, "AMPLITUDE_TOO_THIN_HOLD")
            return GateStepResultV03(GateVerdict.HOLD, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "AMPLITUDE_TOO_THIN_HOLD")

        if self.frames_seen < 3:
            wh = self._chain_witness(frame, GateVerdict.HOLD, 0, kappa_s34, curvature_abs, phase_span, "STARTUP_2CYCLE_CAND_HOLD")
            return GateStepResultV03(GateVerdict.HOLD, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "STARTUP_2CYCLE_CAND_HOLD")

        if parsed.suffix == EvidentialSuffix.CAND:
            wh = self._chain_witness(frame, GateVerdict.HOLD, 0, kappa_s34, curvature_abs, phase_span, "CANDIDATE_REVERSIBLE_HOLD")
            return GateStepResultV03(GateVerdict.HOLD, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "CANDIDATE_REVERSIBLE_HOLD")

        if frame.witness_age_ticks < 0 or frame.witness_age_ticks > MAX_WITNESS_AGE_TICKS:
            wh = self._chain_witness(frame, GateVerdict.HOLD, 0, kappa_s34, curvature_abs, phase_span, "STALE_WITNESS_HOLD")
            return GateStepResultV03(GateVerdict.HOLD, 0, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "STALE_WITNESS_HOLD")

        self.last_open_cand_id = frame.cand_id
        wh = self._chain_witness(frame, GateVerdict.OPEN, frame.requested_mv, kappa_s34, curvature_abs, phase_span, "DIRECT_WITNESSED_OPEN")
        return GateStepResultV03(GateVerdict.OPEN, frame.requested_mv, self.frames_seen, kappa_s34, curvature_abs, phase_span, wh, "DIRECT_WITNESSED_OPEN")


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


class TestQuantumEvidentialGrammarGateV03(unittest.TestCase):
    def test_01_ast_zero_float_zero_truediv(self) -> None:
        self.assertEqual(_count_float_and_div_ast(Path(__file__).resolve()), 0)

    def test_02_67bit_born_at_int32_min_and_one_to_one_bijection(self) -> None:
        gate = QuantumEvidentialGateV03()
        r1 = gate.step(QuantumFrameV03(1, 201, 901, 1, "(PSI -> RHO_TILDE) -CAND", INT32_MIN, INT32_MIN, INT32_MAX, 3_500, 100, max_curvature=9_000_000_000))
        self.assertEqual(r1.verdict, GateVerdict.HOLD)
        self.assertEqual(r1.phase_span, 164)
        r2 = gate.step(QuantumFrameV03(2, 202, 902, 1, "(RHO -> RHO_TILDE) -CAND", 7, 7, INT32_MIN, 3_500, 100, max_curvature=9_000_000_000))
        self.assertEqual(r2.verdict, GateVerdict.HOLD)
        r3 = gate.step(QuantumFrameV03(3, 203, 903, 1, "(RHO -> RHO_TILDE) -DIRECT", INT32_MIN, INT32_MIN, INT32_MAX, 3_500, 100, max_curvature=9_000_000_000))
        self.assertEqual(r3.verdict, GateVerdict.OPEN)
        self.assertEqual(r3.voltage_mv, 5_000)
        self.assertEqual(r3.kappa_s34, 8_589_934_590)

        # -TRACE latches TRAP 0x5A directly
        tr = gate.step(QuantumFrameV03(4, 204, 904, 1, "PSI -TRACE", 7, 7, 100, 100, 200, max_curvature=9_000_000_000))
        self.assertEqual(tr.verdict, GateVerdict.TRAP)
        self.assertEqual(tr.reason, "TRACE_QUARANTINE_TRAP")
        # Clear via L01 rising edge
        cleared = gate.step(QuantumFrameV03(5, 205, 905, 1, "PSI -CAND", 7, 7, 100, 100, 200, max_curvature=9_000_000_000, l01_reset_pin=1))
        self.assertEqual(cleared.verdict, GateVerdict.HOLD)
        self.assertEqual(cleared.reason, "L01_RISING_CLEAR_TO_HOLD")
        # Sector overflow (3*INT32_MIN^2 > 17*100^2) latches terminal KILL immune to L01
        killed = gate.step(QuantumFrameV03(6, 206, 906, 1, "PSI -CAND", INT32_MIN, 100, 100, 100, 200, max_curvature=9_000_000_000, l01_reset_pin=0))
        self.assertEqual(killed.verdict, GateVerdict.KILL)
        sticky = gate.step(QuantumFrameV03(7, 207, 907, 1, "PSI -CAND", 7, 7, 100, 100, 200, max_curvature=9_000_000_000, l01_reset_pin=1))
        self.assertEqual(sticky.verdict, GateVerdict.KILL)

    def test_03_2bit_clause_fsm_stem_and_stacked_suffix(self) -> None:
        nested = QuantumEvidentialGateV03().step(QuantumFrameV03(1, 1, 9, 1, "(PSI (RHO)) -CAND", 7, 7, 10, 0, 100))
        self.assertEqual(nested.verdict, GateVerdict.TRAP)

        mismatch = QuantumEvidentialGateV03().step(QuantumFrameV03(1, 1, 9, 1, "(PSI] -DIRECT", 7, 7, 10, 0, 100))
        self.assertEqual(mismatch.verdict, GateVerdict.TRAP)

        stacked = QuantumEvidentialGateV03().step(QuantumFrameV03(1, 1, 9, 1, "PSI -CAND -DIRECT", 7, 7, 10, 0, 100))
        self.assertEqual(stacked.verdict, GateVerdict.TRAP)

        stem_empty = QuantumEvidentialGateV03().step(QuantumFrameV03(1, 1, 9, 1, "-DIRECT", 7, 7, 10, 0, 100))
        self.assertEqual(stem_empty.verdict, GateVerdict.KILL)
        self.assertEqual(stem_empty.reason, "EMPTY_CLAUSE_STEM_KILL")

    def test_04_circular_ring_phase_guard_catches_int64_min_and_negatives(self) -> None:
        for bad_a, bad_b, n in (
            (INT64_MIN, 0, 3_564),
            (-50, 3_554, 3_564),
            (3_564, 10, 3_564),
            (0, 1, 1),
        ):
            res = QuantumEvidentialGateV03().step(
                QuantumFrameV03(1, 1, 9, 1, "PSI -CAND", 7, 7, 0, bad_a, bad_b, ring_period_n=n)
            )
            self.assertEqual(res.verdict, GateVerdict.TRAP)
            self.assertEqual(res.reason, "PHASE_OUT_OF_RING_TRAP")


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestQuantumEvidentialGrammarGateV03)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        return 1
    gate = QuantumEvidentialGateV03()
    gate.step(QuantumFrameV03(1, 201, 901, 1, "(PSI -> RHO_TILDE) -CAND", INT32_MIN, INT32_MIN, 100, 3_500, 100))
    gate.step(QuantumFrameV03(2, 202, 902, 1, "(RHO -> RHO_TILDE) -CAND", 7, 7, 110, 3_500, 100))
    r3 = gate.step(QuantumFrameV03(3, 203, 903, 1, "(RHO -> RHO_TILDE) -DIRECT", INT32_MIN, INT32_MIN, 121, 3_500, 100))
    summary = {
        "arithmetic_domain": "EXACT_67BIT_BORN_ZERO_FLOAT_ZERO_DIV",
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
