"""End-to-end KAT pipeline self-tests.

Proves that the pipeline + ACVPJsonSUTDriver + comparator together:
  - Pass all 180 official ACVP vectors against a known-good SUT.
  - Detect wrong outputs (FAIL) and SUT errors (ERROR) against known-broken SUTs.

Skips gracefully when vectors/pinned/ has not been populated.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from cavp.adapters.acvp_json_sut import ACVPJsonSUTDriver
from cavp.kat_loader import load_mlkem_decaps, load_mlkem_encaps, load_mlkem_keygen
from cavp.kat_runner import run_kat
from cavp.mlkem_oracle import MLKEMOracle
from cavp.models import MLKEMOperation, VerdictStatus
from cavp.oracle_types import MLKEMParamSet

from .fake_suts import FaultMode, make_faulty_handler, make_honest_handler

PINNED = Path("vectors/pinned")
KEYGEN_JSON = PINNED / "mlkem_keygen.json"
ENCDEC_JSON = PINNED / "mlkem_encdec.json"

if not KEYGEN_JSON.exists() or not ENCDEC_JSON.exists():
    pytest.skip(
        "vectors/pinned/ not yet populated",
        allow_module_level=True,
    )


def test_honest_sut_all_pass(oracle: MLKEMOracle) -> None:
    """Known-good SUT → all 180 official ACVP cases pass."""
    cases = (
        load_mlkem_keygen(KEYGEN_JSON)
        + load_mlkem_encaps(ENCDEC_JSON)
        + load_mlkem_decaps(ENCDEC_JSON)
    )
    driver = ACVPJsonSUTDriver(make_honest_handler(oracle))
    result = run_kat(driver, cases)
    assert result.total == 180
    assert result.all_pass, (
        f"{result.failed} FAIL, {result.errored} ERROR — "
        f"first non-pass: {next(v for v in result.verdicts if v.status is not VerdictStatus.PASS)}"
    )


def test_faulty_sut_bit_flip_detected(oracle: MLKEMOracle) -> None:
    """BIT_FLIP SUT → all sampled cases judge FAIL with mismatched_fields populated."""
    cases = load_mlkem_keygen(KEYGEN_JSON)[:3]
    driver = ACVPJsonSUTDriver(make_faulty_handler(oracle, FaultMode.BIT_FLIP))
    result = run_kat(driver, cases)
    assert result.total == 3
    assert all(v.status is VerdictStatus.FAIL for v in result.verdicts)
    assert all(v.mismatched_fields for v in result.verdicts)


def test_faulty_sut_error_detected(oracle: MLKEMOracle) -> None:
    """RETURN_ERROR SUT → all sampled cases judge ERROR with error_detail populated."""
    cases = load_mlkem_keygen(KEYGEN_JSON)[:3]
    driver = ACVPJsonSUTDriver(make_faulty_handler(oracle, FaultMode.RETURN_ERROR))
    result = run_kat(driver, cases)
    assert result.total == 3
    assert all(v.status is VerdictStatus.ERROR for v in result.verdicts)
    assert all(v.error_detail for v in result.verdicts)


def test_all_operations_and_param_sets_covered(oracle: MLKEMOracle) -> None:
    """Known-good SUT covers all 3 param_sets × 3 operations (9 combinations)."""
    cases = (
        load_mlkem_keygen(KEYGEN_JSON)
        + load_mlkem_encaps(ENCDEC_JSON)
        + load_mlkem_decaps(ENCDEC_JSON)
    )
    driver = ACVPJsonSUTDriver(make_honest_handler(oracle))
    result = run_kat(driver, cases)
    assert result.all_pass

    ops_seen = {(tc.param_set, tc.operation) for tc in cases}
    assert ops_seen == {
        (ps, op)
        for ps in MLKEMParamSet
        for op in MLKEMOperation
    }
