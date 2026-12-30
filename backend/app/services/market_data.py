"""Offline import boundary. The trusted operator supplies the approved vintage digest."""
import json
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from app.engines.market_data import IST, SPECS, checksum, fingerprint, schedule, terms
from app.schemas.market_data import Manifest, Observation


@dataclass(frozen=True)
class Historical:
    manifest: Manifest
    digest: str
    count: int
    index: Mapping

    def eligible(self, key, day, cutoff):
        return next((r for r in reversed(self.index.get((key, day), ()))
                     if r.effective <= cutoff and r.published <= cutoff), None)


class Archive:
    def __init__(self, approvals):
        self._approved = dict(approvals)
        self._versions = {}

    def get(self, version):
        return self._versions[version]

    def ingest(self, payload: dict) -> Historical:
        if set(payload) != {"manifest", "records"} or not isinstance(payload["records"], list):
            raise ValueError("Invalid dataset envelope")
        m = Manifest.model_validate_json(json.dumps(payload["manifest"]))
        digest = fingerprint(payload)
        if (m.mode != "historical" or not set(m.instruments) <= SPECS.keys()
                or self._approved.get((m.source, m.licence, m.version)) != digest):
            raise ValueError("Unauthorized vintage or checksum mismatch")
        if m.version in self._versions:
            existing = self.get(m.version)
            if existing.digest != digest:
                raise ValueError("Conflicting version")
            return existing
        index, ids = {}, set()
        for record in payload["records"]:
            row = Observation.model_validate_json(json.dumps(record))
            key = row.instrument
            day = row.effective.astimezone(IST).date()
            if (key not in m.instruments or row.source != m.source or row.dataset != m.version
                    or not m.first <= day <= m.last or row.revision in ids
                    or row.checksum != checksum(row) or row.kind != SPECS[key][0]
                    or row.terms != terms(key) or (key == "edu-004" and row.value != "1000.00")):
                raise ValueError("Record differs from approved contract")
            times = schedule(m, key, day)
            if not times or row.effective != times[0] or row.published < times[1]:
                raise ValueError("Invalid session or publication")
            ids.add(row.revision)
            index.setdefault((key,day), []).append(row)
        if not index:
            raise ValueError("Empty vintage")
        for chain in index.values():
            chain.sort(key=lambda r:r.published)
            previous = None
            for row in chain:
                if (row.replaces != (previous.revision if previous else None)
                        or previous and row.published <= previous.published):
                    raise ValueError("Conflicting observation or missing predecessor")
                previous = row
        release = Historical(m, digest, len(ids), MappingProxyType({k:tuple(v) for k,v in index.items()}))
        self._versions[m.version] = release
        return release
