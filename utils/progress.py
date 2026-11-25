"""Display terminal progress or log progress for each completed task."""

from tqdm import tqdm


def iter_progress(iterable, *, total, desc, logger):
    """Yield items, showing a progress bar on a terminal or logging otherwise."""
    progress = tqdm(iterable, total=total, leave=False, desc=desc, disable=None)
    if not progress.disable:
        yield from progress
        return

    def log_progress(completed):
        logger.info("%s: %d/%d tasks processed", desc, completed, total)

    log_progress(0)
    for completed, item in enumerate(progress, start=1):
        log_progress(completed)
        yield item
