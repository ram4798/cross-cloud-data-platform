"""Retry transient operations with exponential backoff."""

from time import sleep

from cross_cloud.logging_utils import get_logger

logger = get_logger("retry")


def run_with_retry(
    operation,
    exceptions,
    max_retries=3,
    base_delay=1,
):
    if max_retries < 0 or base_delay < 0:
        raise ValueError("Invalid retry configuration.")

    for attempt in range(max_retries + 1):
        try:
            return operation()

        except exceptions:
            if attempt == max_retries:
                raise

            delay = base_delay * (2**attempt)

            logger.warning(f"Transient failure; retrying in {delay}s")

            sleep(delay)
