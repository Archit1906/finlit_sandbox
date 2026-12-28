from fastapi import HTTPException

from app.repositories import profiles as repo
from app.services.access import authorized, digest, require_owned


def owned(db, user, profile):
    return require_owned(next(iter(repo.records(db, user, profile)), None))


def read(request, profile=None, history=False):
    with authorized(request) as (db, actor):
        user = actor["user_id"]
        if profile is None:
            return dict(session_id=actor["session_id"], profiles=repo.records(db, user))
        if history:
            return require_owned(repo.history(db, user, profile))
        return owned(db, user, profile)


def check_version(row, version, state="available"):
    if row["version"] != version or row["state"] != state:
        raise HTTPException(409, "Profile changed. Reload before continuing.")


def mutate(request, command, profile=None):
    with authorized(request) as (db, actor):
        user = actor["user_id"]
        repo.serialize(db, user)
        fingerprint = digest(str(profile) + command.model_dump_json())
        prior = repo.receipt(db, user, command.key)
        if prior:
            if prior["fingerprint"] != fingerprint:
                raise HTTPException(409, "Request already used for another change.")
            return dict(id=prior["id"], version=prior["version"])

        if profile is None:
            profile = repo.create(db, user)
            version, state, active = 1, "available", True
            repo.append(db, profile, version, command.setup.model_dump(exclude_none=True), None)
        else:
            current = owned(db, user, profile)
            action = command.action
            version, state, active = current["version"], current["state"], current["active"]
            expected = {"restore": "archived", "delete": state}.get(action, "available")
            check_version(current, command.version, expected)
            if action in ("edit", "plan", "duplicate"):
                setup, plan = current["setup"], current["plan"]
                if action == "duplicate":
                    profile = repo.create(db, user)
                    setup = {**setup, "name": setup["name"][:33] + " (copy)"}
                    version, active = 1, False
                else:
                    version += 1
                    if action == "edit":
                        setup = command.setup.model_dump(exclude_none=True)
                    else:
                        plan = command.plan.model_dump()
                repo.append(db, profile, version, setup, plan)
            elif action == "select":
                active = True
            elif action == "restore":
                state = "available"
            elif action == "archive":
                state, active = "archived", False
            elif action == "delete":
                if current["used"]:
                    raise HTTPException(409, "A simulation or wallet uses this profile. Archive it instead.")
                state, active = "deleted", False
        repo.update(db, user, profile, version, state, active)
        repo.record(db, user, command.key, fingerprint, profile, version)
        return dict(id=profile, version=version)
