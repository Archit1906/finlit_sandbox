from fastapi import HTTPException
from app.services.access import owned_run

from app.engines import academy, life, mentor
from app.repositories import learning, life as runs


def study(engine, credentials, command=None):
    result = {}
    with engine.begin() as db:
        owner = credentials.owner(db, "learning")
        if command:
            item = academy.QUESTIONS.get(command.question)
            if command.version != academy.VERSION:
                raise HTTPException(409, "Lesson changed. Reload the academy.")
            if not item or command.choice >= len(item[1]):
                raise HTTPException(422, "Unknown exercise or choice.")
            correct = item[2] == command.choice
            saved = learning.record(db, owner, command, correct)
            if tuple(saved) != (command.version, command.question, command.choice):
                raise HTTPException(409, "Attempt identifier already used.")
            result = dict(correct=correct, explanation=item[3])
        progress = learning.progress(db, owner, academy.VERSION)
        return dict(**result, progress={k: v for k, v in progress.items() if k in academy.QUESTIONS})


def context(engine, credentials, run_id):
    with engine.begin() as db:
        owner = credentials.owner(db, "life")
        run = owned_run(db, owner, run_id)
        if run["version"] != life.VERSION:
            raise HTTPException(409, "Exercise version unavailable.")
        return mentor.evidence(runs.entries(db, run_id))
