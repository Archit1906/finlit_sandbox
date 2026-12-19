from uuid import uuid4

from fastapi import HTTPException
from app.engines import life, insights
from app.repositories import life as repo, profiles


def inspect_run(db, owner, run, entries, command):
    data = insights.analyze(entries)
    if command.action == "inspect":
        return {**run, **data, "branches": repo.branches(db, run["id"], owner),
                "evidence": repo.decisions(db, owner, run["version"])}
    prior = repo.branch(db, command.key, owner)
    if prior:
        if (prior["parent"], prior["source_revision"], prior["choice"]) != (
                run["id"], command.revision, command.choice):
            raise HTTPException(409, "Branch identifier already used.")
        return {"id": command.key}
    if command.revision != data["revision"] or command.choice not in data["alternatives"]:
        raise HTTPException(409, "Decision unavailable or run changed. Reload the original.")
    index = data["decision"]
    name = f'{run["name"][:31]} · {command.choice} branch'
    if not repo.create(db, owner, command.key, name, run["version"]):
        raise HTTPException(409, "Branch identifier unavailable.")
    profiles.inherit(db, run["id"], command.key)
    repo.link(db, command.key, run["id"], command.revision, index - 1, command.choice)
    # Copy only the prefix. Recompute each eligible command through the source cursor.
    replayed = list(entries[:index])
    for position, item in enumerate(entries):
        action = item["action"]
        postings = item["postings"]
        if position >= index:
            if position == index:
                action = command.choice
            postings = life.propose(life.replay(replayed), action)
            replayed.append(dict(action=action, postings=postings))
        repo.append(db, command.key, position, command.key if position == 0 else uuid4(),
                    action, postings)
    return {"id": command.key}
