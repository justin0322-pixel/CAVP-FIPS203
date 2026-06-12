from __future__ import annotations

from collections.abc import Callable

from cavp.models import KATTestCase, SUTResponse

# A callable that receives an ACVP-style prompt dict and returns a response dict.
# All byte fields are represented as lowercase hex strings.
ACVPJsonHandler = Callable[[dict[str, object]], dict[str, object]]


class ACVPJsonSUTDriver:
    """SUTDriver implementation for the ACVP-style JSON submission interface.

    Translates KATTestCase ↔ ACVP JSON dicts and drives an ACVPJsonHandler.
    One test case per call; the handler must be stateless.

    Prompt fields by operation
    --------------------------
    keyGen : d, z
    encaps : ek, m
    decaps : dk, c

    Response fields by operation
    ----------------------------
    keyGen : ek, dk
    encaps : k, c
    decaps : k
    """

    def __init__(self, handler: ACVPJsonHandler) -> None:
        self._handler = handler

    def run(self, tc: KATTestCase) -> SUTResponse:
        prompt: dict[str, object] = {
            "algorithm": "ML-KEM",
            "revision": "FIPS203",
            "parameterSet": tc.param_set.value,
            "operation": tc.operation.value,
            "tcId": tc.tc_id,
            **{k: v.hex() for k, v in tc.inputs.items()},
        }

        try:
            response = self._handler(prompt)
        except Exception as exc:  # noqa: BLE001
            return SUTResponse(error=str(exc))

        if "error" in response:
            return SUTResponse(error=str(response["error"]))

        outputs: dict[str, bytes] = {}
        for field_name in tc.expected:
            raw = response.get(field_name)
            if raw is None:
                return SUTResponse(error=f"malformed response: missing field '{field_name}'")
            if not isinstance(raw, str):
                return SUTResponse(
                    error=f"malformed response: field '{field_name}' is not a string"
                )
            try:
                outputs[field_name] = bytes.fromhex(raw)
            except ValueError:
                return SUTResponse(
                    error=f"malformed response: field '{field_name}' is not valid hex"
                )

        return SUTResponse(outputs=outputs)
