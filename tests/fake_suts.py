"""In-process fake SUT factories for KAT pipeline self-testing.

Both factories implement the ACVPJsonHandler protocol so they exercise the
full ACVPJsonSUTDriver adapter path as well as the pipeline and comparator.
"""

from __future__ import annotations

from enum import StrEnum

from cavp.adapters.acvp_json_sut import ACVPJsonHandler
from cavp.mlkem_oracle import MLKEMOracle
from cavp.oracle_types import (
    DecapsInput,
    EncapsInput,
    KeyGenInput,
    MLKEMParamSet,
)


class FaultMode(StrEnum):
    BIT_FLIP = "bit_flip"
    RETURN_ERROR = "return_error"


def make_honest_handler(oracle: MLKEMOracle) -> ACVPJsonHandler:
    """Known-good SUT: compute correct outputs via oracle."""

    def handler(prompt: dict[str, object]) -> dict[str, object]:
        op = str(prompt["operation"])
        ps = MLKEMParamSet(str(prompt["parameterSet"]))
        tc_id = int(str(prompt["tcId"]))

        if op == "keyGen":
            result = oracle.keygen(KeyGenInput(
                param_set=ps,
                d=bytes.fromhex(str(prompt["d"])),
                z=bytes.fromhex(str(prompt["z"])),
            ))
            return {"tcId": tc_id, "ek": result.ek.hex(), "dk": result.dk.hex()}

        if op == "encaps":
            result_enc = oracle.encaps(EncapsInput(
                param_set=ps,
                ek=bytes.fromhex(str(prompt["ek"])),
                m=bytes.fromhex(str(prompt["m"])),
            ))
            return {"tcId": tc_id, "k": result_enc.K.hex(), "c": result_enc.c.hex()}

        if op == "decaps":
            result_dec = oracle.decaps(DecapsInput(
                param_set=ps,
                dk=bytes.fromhex(str(prompt["dk"])),
                c=bytes.fromhex(str(prompt["c"])),
            ))
            return {"tcId": tc_id, "k": result_dec.K.hex()}

        return {"error": f"unknown operation: {op}"}

    return handler


def make_faulty_handler(oracle: MLKEMOracle, fault: FaultMode) -> ACVPJsonHandler:
    """Known-broken SUT: either signal an error or return bit-flipped outputs."""

    if fault is FaultMode.RETURN_ERROR:
        def error_handler(prompt: dict[str, object]) -> dict[str, object]:
            return {"error": "simulated SUT failure"}
        return error_handler

    # FaultMode.BIT_FLIP: compute honest result, then flip last byte of the
    # first output field (the one that is NOT tcId).
    honest = make_honest_handler(oracle)

    def bit_flip_handler(prompt: dict[str, object]) -> dict[str, object]:
        result = dict(honest(prompt))
        if "error" in result:
            return result
        first_field = next(k for k in result if k != "tcId")
        original = bytearray(bytes.fromhex(str(result[first_field])))
        original[-1] ^= 0xFF
        result[first_field] = original.hex()
        return result

    return bit_flip_handler
