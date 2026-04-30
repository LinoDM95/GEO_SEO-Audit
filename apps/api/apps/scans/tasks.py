import logging

from celery import shared_task

from .services.orchestrator import ScanOrchestrator

logger = logging.getLogger(__name__)


@shared_task(name="scans.run_scan", bind=True, max_retries=0)
def run_scan(self, scan_id: str) -> dict:
    logger.info("run_scan task starting scan_id=%s", scan_id)
    return ScanOrchestrator(scan_id).run()
