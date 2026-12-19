from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from secrets import token_hex, token_urlsafe

from fastapi import Depends, HTTPException, Request, Response

from app.repositories import access as repo, life

DOMAINS = ("life", "practice", "learning")


def digest(value):
    return sha256(value.encode()).hexdigest()


def cookie_name(request):
    return ("__Host-" if request.app.state.secure else "") + "finlit_session"


def session_key(request):
    value = request.cookies.get(cookie_name(request))
    if value is None:
        return None
    if not request.app.state.settings.auth_enabled:
        raise HTTPException(401, "Account access unavailable.")
    return digest(value)


def identity(db, key):
    actor = repo.session(db, key) if key else None
    if not actor:
        raise HTTPException(401, "Sign in again.")
    return actor


def check_session(request, actor, required=False):
    expected = request.headers.get("x-finlit-session")
    current = str(actor["session_id"]) if actor else "guest"
    if (required or expected is not None) and expected != current:
        raise HTTPException(409, "Session changed. Reload before continuing.")


@contextmanager
def authorized(request):
    with request.app.state.engine.begin() as db:
        actor = identity(db, session_key(request))
        check_session(request, actor, request.method == "POST")
        yield db, actor


def authenticated(request: Request):
    with authorized(request) as (_, actor):
        return actor


def required_role(*roles):
    def check(actor=Depends(authenticated)):
        if actor["role"] not in roles:
            raise HTTPException(403, "Access restricted.")
        return actor
    return check


def require_owned(row):
    if not row:
        raise HTTPException(404, "Resource unavailable.")
    return row


def owned_run(db, owner, run_id):
    # Branches are runs with their own owner-scoped journal.
    return require_owned(life.owned(db, owner, run_id))


def account_context(db, actor, domain):
    repo.personal(db, actor, domain, token_hex(32))
    return require_owned(repo.selected(db, actor, domain))


def browser_identity(request):
    if session_key(request) is None:
        return dict(session_id=None, expires_at=None, contexts={})
    with authorized(request) as (db, actor):
        markers = {domain: digest("workspace:" + domain + account_context(db, actor, domain))
                   for domain in DOMAINS}
        return dict(session_id=actor["session_id"], expires_at=actor["expires_at"], contexts=markers)


@dataclass
class Credentials:
    request: Request
    response: Response
    bootstrap: bool = False
    actor: dict | None = None

    def owner(self, db, domain):
        owner = self._resolve(db, domain)
        marker = digest("workspace:" + domain + owner)
        expected = self.request.headers.get("x-finlit-context")
        if expected is not None and expected != marker:
            raise HTTPException(409, "Workspace changed. Reload before continuing.")
        self.response.headers["X-FinLit-Context"] = marker
        return owner

    def _resolve(self, db, domain):
        key = session_key(self.request)
        if key is not None:
            self.actor = identity(db, key)
            check_session(self.request, self.actor)
            return account_context(db, self.actor, domain)
        check_session(self.request, None)
        name = "finlit_" + domain
        value = self.request.cookies.get(name)
        if value and not repo.lock_guest(db, domain, digest(value)):
            return digest(value)
        if not self.bootstrap:
            raise HTTPException(403 if domain == "practice" else 404, "Session unavailable.")
        value = token_urlsafe(32)
        self.response.set_cookie(name, value, httponly=True, samesite="strict",
                                 secure=self.request.app.state.secure, max_age=2592000)
        return digest(value)


def claim(db, actor, domain, cookies):
    value = require_owned(cookies.get("finlit_" + domain))
    owner = digest(value)
    prior = repo.lock_guest(db, domain, owner)
    if prior:
        return require_owned(prior["id"] if prior["user_id"] == actor["user_id"] else None)
    require_owned(repo.has_records(db, domain, owner))
    return repo.claim(db, actor, domain, owner)


def summary(request):
    with authorized(request) as (db, actor):
        available = []
        for domain in DOMAINS:
            repo.personal(db, actor, domain, token_hex(32))
            token = request.cookies.get("finlit_" + domain)
            if token and not repo.lock_guest(db, domain, digest(token)):
                if repo.has_records(db, domain, digest(token)):
                    available.append(domain)
        return dict(**actor, available=available, contexts=repo.contexts(db, actor),
                    drafts=repo.drafts(db, actor))


def select_workspace(request, context):
    with authorized(request) as (db, actor):
        return require_owned(repo.select_context(db, actor, context))


def copy_draft(request, payload):
    with authorized(request) as (db, actor):
        return repo.save_draft(db, actor, digest(payload), payload)


def logout(request, everywhere):
    key = digest(request.cookies.get(cookie_name(request), ""))
    if everywhere:
        with authorized(request) as (db, _):
            repo.revoke(db, key, True)
    else:
        with request.app.state.engine.begin() as db:
            if request.headers.get("x-finlit-session") is not None:
                check_session(request, repo.session(db, key))
            repo.revoke(db, key, False)
