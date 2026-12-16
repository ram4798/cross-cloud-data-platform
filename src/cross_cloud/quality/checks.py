"""Reusable data quality validation utilities."""

from dataclasses import asdict, dataclass, field


@dataclass
class CheckResult:
    name: str
    expected: object
    actual: object
    passed: bool


@dataclass
class QualityReport:
    results: list[CheckResult] = field(default_factory=list)

    def check(self, name, expected, actual):
        result = CheckResult(
            name=name,
            expected=expected,
            actual=actual,
            passed=expected == actual,
        )

        self.results.append(result)

        status = "PASS" if result.passed else "FAIL"

        print(f"[{status}] {name}: expected={expected}, actual={actual}")

        return result

    @property
    def passed(self):
        return bool(self.results) and all(result.passed for result in self.results)

    def summary(self):
        passed_count = sum(result.passed for result in self.results)

        return {
            "status": "PASS" if self.passed else "FAIL",
            "total_checks": len(self.results),
            "passed_checks": passed_count,
            "failed_checks": len(self.results) - passed_count,
            "results": [asdict(result) for result in self.results],
        }

    def require_success(self):
        if not self.passed:
            raise RuntimeError("Data quality validation failed.")
