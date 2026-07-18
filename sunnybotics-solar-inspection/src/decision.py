"""
Bonus — decision logic for the robot / operations queue.

A diagnosis is only useful if it turns into an action. This module maps
(condition, priority_band) to one of a small set of operational decisions
a fleet-management system would actually execute:

  - flag_for_technician   damage is a safety/warranty issue; no robot
                          should attempt to "clean" a cracked or hotspot
                          panel, a person needs to look at it.
  - schedule_cleaning     confirmed dirt/dust above the priority floor;
                          queue this panel_id for the next cleaning pass.
  - requeue_recapture     the system isn't confident enough to act
                          (uncertain / low-confidence glare or shadow);
                          re-photograph this panel later (different time
                          of day / after cloud cover clears) instead of
                          guessing.
  - no_action             panel is clean, nothing to do.
"""
from __future__ import annotations


def decide_action(condition: str, priority_band: str) -> str:
    if condition == "damaged":
        return "flag_for_technician"
    if condition == "dirty" and priority_band in ("medium", "high", "critical"):
        return "schedule_cleaning"
    if condition in ("uncertain", "shadowed", "glare"):
        return "requeue_recapture"
    return "no_action"
