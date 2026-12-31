"""Deterministic child commands within a v9 period close."""
from uuid import UUID, uuid5
from datetime import timedelta

from app.engines import sip
from app.schemas.execution import Sip


def finish(context, previous, plan):
    month, receipt = plan
    if not context or not context.active or receipt.get("stage") or "automatic" not in previous["versions"]:
        return
    closing = month.plan.closing
    end = closing.current_date
    booked = min(end, closing.end_exclusive - timedelta(days=1))
    outcomes = receipt["installments"] = []
    while True:
        due, key = min(((day, key) for key, item in context.mandates.items()
                        if item["status"] in ("active", "paused")
                        and (day := sip.next_date(item)) and day < end), default=(None, None))
        if not due:
            break
        if due < month.plan.opening.current_date:
            raise ValueError("Unprocessed earlier occurrence")
        mandate = context.mandates[key]
        occurrence = sip.occurrence(mandate, due)
        child = uuid5(context.header["id"], "automatic-v1/" + occurrence)
        cursor = previous["ledger_cursor"] + len(month.entries)
        state = dict(previous, current_date=booked.isoformat(), period=receipt["period"],
                     state="running", pending=None, ledger_cursor=cursor)
        command = Sip(action="sip", operation="sip_process", key=child, revision=previous["revision"],
                      ledger_cursor=cursor, mandate=UUID(key), occurrence=UUID(occurrence))
        _, postings = context.order(state, command, automatic=True)
        month.entries.extend(postings)
        record = context.history[-1]
        record.update(request=str(child), automatic="automatic-v1", boundary=end.isoformat(),
                      mandate=key, instrument=sip.FUND, sequence=len(outcomes),
                      ledger=[str(p.key) for p in postings], lot=str(postings[-1].key) if postings else None,
                      executed=record.get("amount", "0.00"))
        outcomes.append(dict(record))
