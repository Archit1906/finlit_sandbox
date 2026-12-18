from fastapi import HTTPException

from app.engines import academy, life, mentor
from app.repositories import learning, life as runs


def study(engine, owner, command=None):
    result = {}
    with engine.begin() as db:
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
        return dict(**result, progress=learning.progress(db, owner, academy.VERSION))


def context(engine, owner, run_id):
    with engine.begin() as db:
        run = runs.owned(db, owner, run_id)
        if not run:
            raise HTTPException(404, "Run unavailable.")
        if run["version"] != life.VERSION:
            raise HTTPException(409, "Exercise version unavailable.")
        return mentor.evidence(runs.entries(db, run_id))
