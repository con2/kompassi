from __future__ import annotations

import logging

from kompassi.involvement.models.invitation import Invitation

logger = logging.getLogger(__name__)


def program_v2_cron_frequent():
    logger.info("Running frequent tasks for program_v2")
    num_reminders = Invitation.send_due_reminders()
    if num_reminders:
        logger.info("Sent %d invitation reminders", num_reminders)
