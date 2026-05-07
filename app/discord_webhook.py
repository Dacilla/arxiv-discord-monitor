import json
import logging
from typing import Optional

import requests

from app.models import Paper
from app.embed_builder import build_embed

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 15


def send_webhook(
    webhook_url: str,
    paper: Paper,
    dry_run: bool = False,
) -> bool:
    """
    Send a Discord webhook embed for a paper.

    Returns True on success, False on failure.
    """
    embed = build_embed(paper)
    payload = {"embeds": [embed]}

    logger.info(
        "%s webhook for paper %s: %s",
        "Would send" if dry_run else "Sending",
        paper.base_id,
        paper.title,
    )

    if dry_run:
        logger.info("Dry-run payload:\n%s", json.dumps(payload, indent=2))
        return True

    try:
        resp = requests.post(
            webhook_url,
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 204:
            logger.info("Webhook sent successfully for %s", paper.base_id)
            return True
        elif resp.status_code == 429:
            retry_after = resp.json().get("retry_after", 5)
            logger.warning(
                "Webhook rate limited for %s (retry after %ss). Full response: %s",
                paper.base_id,
                retry_after,
                resp.text,
            )
            return False
        else:
            logger.error(
                "Webhook failed for %s: HTTP %d - %s",
                paper.base_id,
                resp.status_code,
                resp.text,
            )
            return False
    except requests.RequestException as e:
        logger.error("Webhook request failed for %s: %s", paper.base_id, e)
        return False
