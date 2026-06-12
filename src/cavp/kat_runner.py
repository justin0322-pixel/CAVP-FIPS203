from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from cavp.models import KATTestCase, SUTDriver, TestVerdict, VerdictStatus, compare


@dataclass(frozen=True)
class PipelineResult:
    verdicts: tuple[TestVerdict, ...]

    @property
    def total(self) -> int:
        return len(self.verdicts)

    @property
    def passed(self) -> int:
        return sum(1 for v in self.verdicts if v.status is VerdictStatus.PASS)

    @property
    def failed(self) -> int:
        return sum(1 for v in self.verdicts if v.status is VerdictStatus.FAIL)

    @property
    def errored(self) -> int:
        return sum(1 for v in self.verdicts if v.status is VerdictStatus.ERROR)

    @property
    def all_pass(self) -> bool:
        return self.failed == 0 and self.errored == 0


def run_kat(driver: SUTDriver, cases: Sequence[KATTestCase]) -> PipelineResult:
    """Run all KAT test cases through a SUT driver and collect verdicts."""
    verdicts = tuple(compare(tc, driver.run(tc)) for tc in cases)
    return PipelineResult(verdicts=verdicts)
