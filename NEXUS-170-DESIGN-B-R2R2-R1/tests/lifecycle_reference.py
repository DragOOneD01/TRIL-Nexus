"""Synthetic lifecycle reference checkers for NEXUS-170-DESIGN-B-R2R2-R1.

TEST-ONLY design reference code. These functions model the proposed contract
invariants for synthetic non-cognitive fixtures; they are NOT a native adapter,
NOT native lifecycle enforcement, and NOT evidence of crash-safe atomic
restoration. All state is fixture-local Python data and no native learner is
imported or executed here.

Preserved legacy R2 lifecycle checker re-runs immutable L01-L11. R2R1 strict
identity/replay, state-scope and manifest checkers are preserved; R2R2-R1
retains the R2R2 cognitive identity continuity checks (content-only `tril-state-v1` digest,
ownership/session binding, continuation authorization) and keeps the separate
administrative/evaluator/transient scopes.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import tril_canonical as canon


# ---------------------------------------------------------------------------
# Preserved R2 original lifecycle reference checker (for immutable L01-L11).
# ---------------------------------------------------------------------------

def check_legacy_lifecycle_case(case):
    kind = case['kind']
    data = case['input']
    if kind == 'event_replay':
        first, second = data['first'], data['second']
        if first['event_id'] != second['event_id']:
            return True, 'new_educational_event'
        if (first['learner_id'] != second['learner_id']
                or first['arm_id'] != second['arm_id']):
            return False, 'cross_learner_or_arm_replay'
        if first['event_digest'] != second['event_digest']:
            return False, 'conflicting_duplicate_event'
        return True, 'idempotent_replay_no_duplicate_mutation'
    if kind == 'snapshot_identity':
        keys = ('experiment_id', 'learner_id', 'run_id', 'session_id',
                'arm_id', 'seed', 'core_hash')
        if all(data['current'].get(k) == data['manifest'].get(k) for k in keys):
            return True, 'identity_match'
        return False, 'identity_mismatch'
    if kind == 'state_hash_integrity':
        if data.get('algorithm') != 'tril-cj1-sha256-v1':
            return False, 'unsupported_hash_algorithm'
        computed = canon.domain_digest('tril-state-v1', data['state_object'])
        if computed == data.get('claimed_state_hash'):
            return True, 'state_hash_matches'
        return False, 'state_hash_mismatch'
    if kind == 'exam_mutation':
        if data.get('persistent_before') != data.get('persistent_after'):
            return False, 'persistent_state_mutated_in_exam'
        return True, 'persistent_state_unchanged'
    if kind == 'manifest_integrity':
        for rel, content in data.get('files', {}).items():
            expected = data.get('manifest_files', {}).get(rel)
            actual = canon.raw_bytes_digest(str(content))
            if actual != expected:
                return False, 'artifact_byte_hash_mismatch'
        return True, 'manifest_verified'
    return False, 'unknown_lifecycle_case_kind'


# ---------------------------------------------------------------------------
# R2R1 strict identity / replay reference checker.
# ---------------------------------------------------------------------------

STABLE_SCOPE_FIELDS = (
    ('experiment_id', 'cross_experiment_replay'),
    ('learner_id', 'cross_learner_replay'),
    ('run_id', 'cross_run_replay'),
    ('arm_id', 'cross_arm_replay'),
    ('seed', 'cross_seed_replay'),
)


def _has_hex64(value):
    return (isinstance(value, str) and len(value) == 64
            and all(ch in '0123456789abcdef' for ch in value))


CONTINUATION_DIGEST_FIELDS = (
    'continuation_id', 'experiment_id', 'learner_id', 'run_id', 'arm_id',
    'seed', 'old_session_id', 'new_session_id', 'snapshot_id', 'state_hash',
    'core_hash', 'frozen_component_manifest_sha256',
    'mutable_state_manifest_sha256', 'event_ledger_sha256')


def continuation_body(continuation):
    return {key: continuation.get(key) for key in CONTINUATION_DIGEST_FIELDS}


def _valid_continuation_binding(continuation, scope, old_session, new_session,
                                snapshot_id, state_hash, core_hash,
                                frozen_component_manifest_sha256,
                                mutable_state_manifest_sha256,
                                event_ledger_sha256):
    if not isinstance(continuation, dict):
        return False
    if continuation.get('verified_by_reload') is not True:
        return False
    if not isinstance(continuation.get('continuation_id'), str) or not continuation['continuation_id']:
        return False
    for field in ('experiment_id', 'learner_id', 'run_id', 'arm_id', 'seed'):
        if continuation.get(field) != scope.get(field):
            return False
    if continuation.get('old_session_id') != old_session:
        return False
    if continuation.get('new_session_id') != new_session:
        return False
    if continuation.get('old_session_id') == continuation.get('new_session_id'):
        return False
    expected_fields = {
        'snapshot_id': snapshot_id,
        'state_hash': state_hash,
        'core_hash': core_hash,
        'frozen_component_manifest_sha256': frozen_component_manifest_sha256,
        'mutable_state_manifest_sha256': mutable_state_manifest_sha256,
        'event_ledger_sha256': event_ledger_sha256,
    }
    for field, value in expected_fields.items():
        if continuation.get(field) != value:
            return False
    for field in ('state_hash', 'core_hash',
                  'frozen_component_manifest_sha256',
                  'mutable_state_manifest_sha256', 'event_ledger_sha256'):
        if not _has_hex64(continuation.get(field)):
            return False
    if not isinstance(continuation.get('snapshot_id'), str) or not continuation['snapshot_id'].startswith('snap-'):
        return False
    expected = canon.domain_digest('tril-continuation-v1', continuation_body(continuation))
    return continuation.get('continuation_digest') == expected


def _valid_continuation(first, second, continuation):
    """Validate an authorized cold-reload continuation record.

    Synthetic verification: exact binding to old/new session and saved
    snapshot identity/state/core/manifest digests plus verified_by_reload flag.
    Production adapter must persist this record in verified administrative
    state during cold reload; no half-authenticated session change is accepted.
    """
    scope = {field: first.get(field) for field in (
        'experiment_id', 'learner_id', 'run_id', 'arm_id', 'seed')}
    for field in ('experiment_id', 'learner_id', 'run_id', 'arm_id', 'seed'):
        if second.get(field) != first.get(field):
            return False
    return _valid_continuation_binding(
        continuation, scope,
        first.get('session_id'), second.get('session_id'),
        first.get('snapshot_id'), first.get('state_hash'),
        first.get('core_hash'), first.get('frozen_component_manifest_sha256'),
        first.get('mutable_state_manifest_sha256'),
        first.get('event_ledger_sha256'))


def check_identity_case(case):
    data = case['input']
    first = data['first']
    second = data['second']
    restored = bool(data.get('restored_after_cold_reload', False))
    continuation = data.get('continuation')

    for field, reason in STABLE_SCOPE_FIELDS:
        if first.get(field) != second.get(field):
            return {'lifecycle_accept': False, 'reason_code': reason,
                    'duplicate_mutation': False,
                    'requires_durable_ledger': True}

    same_session = first.get('session_id') == second.get('session_id')
    if not same_session:
        if not restored:
            return {'lifecycle_accept': False,
                    'reason_code': 'unauthorized_session_change',
                    'duplicate_mutation': False,
                    'requires_durable_ledger': True}
        if continuation is None:
            return {'lifecycle_accept': False,
                    'reason_code': 'unauthorized_session_change',
                    'duplicate_mutation': False,
                    'requires_durable_ledger': True}
        if not _valid_continuation(first, second, continuation):
            return {'lifecycle_accept': False,
                    'reason_code': 'invalid_continuation_identity',
                    'duplicate_mutation': False,
                    'requires_durable_ledger': True}
    elif continuation is not None and not _valid_continuation(
            first, second, continuation):
        return {'lifecycle_accept': False,
                'reason_code': 'invalid_continuation_identity',
                'duplicate_mutation': False,
                'requires_durable_ledger': True}

    if (second.get('request_id') == first.get('request_id')
            and second.get('event_id') != first.get('event_id')):
        return {'lifecycle_accept': False,
                'reason_code': 'request_event_conflict',
                'duplicate_mutation': False,
                'requires_durable_ledger': True}

    retry_of = second.get('retry_of_request_id')
    if retry_of is not None and retry_of != first.get('request_id'):
        return {'lifecycle_accept': False,
                'reason_code': 'invalid_retry_correlation',
                'duplicate_mutation': False,
                'requires_durable_ledger': True}

    if second.get('event_id') == first.get('event_id'):
        if second.get('event_digest') != first.get('event_digest'):
            return {'lifecycle_accept': False,
                    'reason_code': 'conflicting_duplicate_event',
                    'duplicate_mutation': False,
                    'requires_durable_ledger': True}
        if second.get('evidence_digest') != first.get('evidence_digest'):
            return {'lifecycle_accept': False,
                    'reason_code': 'duplicate_event_identity_conflicting_evidence',
                    'duplicate_mutation': False,
                    'requires_durable_ledger': True}
        if restored or not same_session:
            return {'lifecycle_accept': True,
                    'reason_code': 'replay_after_cold_reload_no_duplicate_mutation',
                    'duplicate_mutation': False,
                    'requires_durable_ledger': True}
        return {'lifecycle_accept': True,
                'reason_code': 'idempotent_replay_no_duplicate_mutation',
                'duplicate_mutation': False,
                'requires_durable_ledger': True}

    if not same_session or restored:
        return {'lifecycle_accept': True,
                'reason_code': 'authorized_cold_reload_continuation',
                'duplicate_mutation': False,
                'requires_durable_ledger': True}
    return {'lifecycle_accept': True,
            'reason_code': 'new_educational_event',
            'duplicate_mutation': False,
            'requires_durable_ledger': True}


# ---------------------------------------------------------------------------
# R2R1 administrative / evaluator / transient vs persistent cognitive state.
# ---------------------------------------------------------------------------

def check_state_scope_case(case):
    """R2R2 persistent cognitive-content digest uses content only.

    The digest input is the provided persistent cognitive content object; it
    excludes ownership tuple, session_id, admin/evaluator/transient state.
    """
    data = case['input']
    if data.get('learner_access_evaluator_state'):
        return {'lifecycle_accept': False,
                'reason_code': 'evaluator_owned_state_access_forbidden'}
    if data.get('admin_used_as_evidence'):
        return {'lifecycle_accept': False,
                'reason_code': 'administrative_state_as_evidence_forbidden'}
    if data.get('evaluator_mutated_by_learner'):
        return {'lifecycle_accept': False,
                'reason_code': 'evaluator_owned_state_mutated_by_learner'}

    persistent_before = data.get('persistent_before', {})
    persistent_after = data.get('persistent_after', {})
    admin_before = data.get('admin_before', {})
    admin_after = data.get('admin_after', {})
    transient_before = data.get('transient_before', {})
    transient_after = data.get('transient_after', {})
    evaluator_before = data.get('evaluator_before', {})
    evaluator_after = data.get('evaluator_after', {})

    state_before = canon.domain_digest('tril-state-v1', persistent_before)
    state_after = canon.domain_digest('tril-state-v1', persistent_after)
    admin_digest_before = canon.domain_digest(
        'tril-admin-state-v1', admin_before)
    admin_digest_after = canon.domain_digest(
        'tril-admin-state-v1', admin_after)
    state_unchanged = bool(
        persistent_before == persistent_after
        and state_before == state_after)
    if not state_unchanged:
        return {'lifecycle_accept': False,
                'reason_code': 'persistent_cognitive_state_mutated',
                'state_digest_unchanged': False}
    # Persistent cognitive digest must not include admin/evaluator/transient.
    # Domain separation plus cognitive-only input is independently checked by
    # recomputing from persistent state only.
    return {
        'lifecycle_accept': True,
        'reason_code': 'state_scope_separation_verified',
        'state_digest_unchanged': True,
        'admin_digest_changed': bool(admin_digest_before != admin_digest_after),
        'transient_changed': bool(transient_before != transient_after),
        'evaluator_changed': bool(evaluator_before != evaluator_after),
        'state_digest_before': state_before,
        'state_digest_after': state_after,
        'admin_digest_before': admin_digest_before,
        'admin_digest_after': admin_digest_after,
    }


# ---------------------------------------------------------------------------
# R2R2 cognitive content identity continuity reference checker.
# ---------------------------------------------------------------------------

def check_cognitive_identity_case(case):
    data = case['input']
    expected_scope = data.get('expected_scope') or {}
    snapshot_scope = data.get('snapshot_scope') or dict(expected_scope)
    content_before = data.get('content_before', {})
    content_after = data.get('content_after', content_before)
    admin_before = data.get('admin_before', {})
    admin_after = data.get('admin_after', admin_before)
    content_before_digest = canon.domain_digest('tril-state-v1', content_before)
    content_after_digest = canon.domain_digest('tril-state-v1', content_after)
    admin_digest_before = canon.domain_digest('tril-admin-state-v1', admin_before)
    admin_digest_after = canon.domain_digest('tril-admin-state-v1', admin_after)
    content_digest_unchanged = bool(
        content_before == content_after
        and content_before_digest == content_after_digest)
    admin_digest_changed = bool(admin_digest_before != admin_digest_after)
    ownership_fields = (
        ('learner_id', 'cross_learner_restoration_rejected'),
        ('arm_id', 'cross_arm_restoration_rejected'),
        ('experiment_id', 'cross_experiment_restoration_rejected'),
        ('run_id', 'cross_run_restoration_rejected'),
        ('seed', 'cross_seed_restoration_rejected'),
    )

    def _result(accept, reason, authorization=True, duplicate_mutation=False):
        return {
            'lifecycle_accept': accept,
            'reason_code': reason,
            'content_digest_before': content_before_digest,
            'content_digest_after': content_after_digest,
            'content_digest_unchanged': content_digest_unchanged,
            'content_digest_changed': not content_digest_unchanged,
            'admin_digest_changed': admin_digest_changed,
            'ownership_scope_stable': all(
                snapshot_scope.get(field) == expected_scope.get(field)
                for field, _ in ownership_fields),
            'authorization_valid': authorization,
            'duplicate_mutation': duplicate_mutation,
        }

    # Identical content hash alone never authorizes cross-scope restoration.
    for field, reason in ownership_fields:
        if snapshot_scope.get(field) != expected_scope.get(field):
            return _result(False, reason, authorization=False)

    old_session = data.get('old_session_id')
    new_session = data.get('new_session_id')
    session_changed = old_session != new_session
    cold_reload_authorized = bool(data.get('cold_reload_authorized', False))
    continuation = data.get('continuation')
    if session_changed:
        if not cold_reload_authorized or continuation is None:
            return _result(False, 'unauthorized_session_change', authorization=False)
        snapshot = data.get('snapshot') or {}
        if snapshot.get('state_hash') != content_before_digest:
            return _result(False, 'invalid_continuation_identity', authorization=False)
        ok = _valid_continuation_binding(
            continuation, expected_scope, old_session, new_session,
            snapshot.get('snapshot_id'), snapshot.get('state_hash'),
            snapshot.get('core_hash'),
            snapshot.get('frozen_component_manifest_sha256'),
            snapshot.get('mutable_state_manifest_sha256'),
            snapshot.get('event_ledger_sha256'))
        if not ok:
            return _result(False, 'invalid_continuation_identity', authorization=False)
    elif continuation is not None:
        snapshot = data.get('snapshot') or {}
        ok = _valid_continuation_binding(
            continuation, expected_scope, old_session, new_session,
            snapshot.get('snapshot_id'), snapshot.get('state_hash'),
            snapshot.get('core_hash'),
            snapshot.get('frozen_component_manifest_sha256'),
            snapshot.get('mutable_state_manifest_sha256'),
            snapshot.get('event_ledger_sha256'))
        if not ok:
            return _result(False, 'invalid_continuation_identity', authorization=False)

    prior = data.get('prior_event')
    incoming = data.get('incoming_event')
    if isinstance(prior, dict) and isinstance(incoming, dict):
        if prior.get('event_id') == incoming.get('event_id'):
            if prior.get('event_digest') != incoming.get('event_digest'):
                return _result(False, 'conflicting_duplicate_event')
            if not content_digest_unchanged:
                return _result(False, 'duplicate_mutation_on_idempotent_replay',
                               duplicate_mutation=True)
            return _result(
                True, 'replay_after_cold_reload_no_duplicate_mutation',
                duplicate_mutation=False)

    if not content_digest_unchanged:
        if data.get('learning_mutation_legitimate') is True:
            return _result(True, 'cognitive_content_digest_changed_after_learning')
        return _result(False, 'cognitive_content_mutated_unexpectedly',
                       authorization=False)

    if data.get('exam_query') is True and admin_digest_changed:
        return _result(True, 'exam_admin_record_without_cognitive_change')
    if admin_digest_changed:
        return _result(True, 'administrative_mutation_does_not_change_cognitive_digest')
    if session_changed:
        return _result(True, 'cognitive_identity_continuous_across_session_change')
    return _result(True, 'cognitive_content_unchanged_no_mutation')


# ---------------------------------------------------------------------------
# R2R1 manifest completeness and snapshot integrity reference checker.
# ---------------------------------------------------------------------------

def mutable_manifest_projection(manifest):
    """Projection hashed with tril-mutable-state-v1 for the mutable manifest.

    R2R2 separates snapshot-binding mutable manifest from cognitive-content
    identity: includes stable ownership scope (experiment/learner/run/arm/seed)
    plus content/admin/component hashes; transport session_id and snapshot_id
    belong to snapshot/lifecycle binding and continuation records, not to the
    persistent cognitive-content digest. The full snapshot manifest digest
    (`tril-snapshot-manifest-v1`) still covers the complete snapshot identity
    including snapshot_id/session_id.
    """
    return {
        'state_schema_version': 'tril-state/1',
        'ownership_scope': {
            key: manifest.get(key) for key in (
                'experiment_id', 'learner_id', 'run_id', 'arm_id', 'seed')
        },
        'state_hash': manifest.get('state_hash'),
        'component_hashes': manifest.get('component_hashes'),
        'event_ledger_sha256': manifest.get('event_ledger_sha256'),
        'capability_profile': 'm1-candidate-r2',
    }


def _reject_manifest(reason, extra=None):
    result = {
        'lifecycle_accept': False,
        'reason_code': reason,
        'restoration_gate': 'BLOCKED',
        'simulated_restoration_performed': False,
        'blocked_before_restoration': True,
    }
    if extra:
        result.update(extra)
    return result


def _normalize_manifest_paths(paths):
    normalized = []
    for path in paths:
        normalized.append(canon.normalize_manifest_path(path))
    return normalized


def _path_is_symlinked(path, symlinks):
    for symlink in symlinks:
        if path == symlink or path.startswith(symlink.rstrip('/') + '/'):
            return True
    return False


def check_snapshot_manifest(case, requirements):
    data = case['input']
    manifest = data.get('manifest')
    manifest_digest = data.get('manifest_digest')
    actual_files = data.get('actual_files') or {}
    symlinks = data.get('symlinks') or []
    context = data.get('context') or {}
    approved = data.get('approved_baseline') or {}

    if not isinstance(manifest, dict):
        return _reject_manifest('manifest_missing')
    if manifest.get('manifest_schema_version') != requirements.get(
            'manifest_schema_version'):
        return _reject_manifest('manifest_schema_version_mismatch')

    entries = manifest.get('files')
    if not isinstance(entries, list) or not entries:
        return _reject_manifest('manifest_files_missing')

    normalized_entries = []
    entry_paths = []
    for entry in entries:
        if not isinstance(entry, dict):
            return _reject_manifest('manifest_file_entry_invalid')
        try:
            normalized_path = canon.normalize_manifest_path(entry.get('path'))
        except canon.CanonicalError:
            return _reject_manifest('invalid_path')
        if not _has_hex64(entry.get('sha256')):
            return _reject_manifest('artifact_hash_format_invalid')
        normalized_entries.append((normalized_path, entry.get('sha256')))
        entry_paths.append(normalized_path)

    # Unique normalized identity + cross-platform case-insensitive collision.
    if len(set(entry_paths)) != len(entry_paths):
        return _reject_manifest('duplicate_artifact_identity')
    lowered = [path.lower() for path in entry_paths]
    if len(set(lowered)) != len(lowered):
        return _reject_manifest('duplicate_artifact_identity')

    try:
        normalized_actual_paths = list(
            _normalize_manifest_paths(list(actual_files.keys())))
        normalized_symlinks = [
            canon.normalize_manifest_path(item) for item in symlinks]
    except canon.CanonicalError:
        return _reject_manifest('invalid_path')
    if len(set(normalized_actual_paths)) != len(normalized_actual_paths):
        return _reject_manifest('duplicate_artifact_identity')

    for path in entry_paths + normalized_actual_paths + normalized_symlinks:
        if _path_is_symlinked(path, normalized_symlinks):
            return _reject_manifest('symlink_not_allowed')

    # Snapshot / learner / experimental identity.
    for field in ('snapshot_id', 'experiment_id', 'learner_id', 'run_id',
                  'arm_id', 'seed'):
        if manifest.get(field) != context.get(field):
            if field == 'learner_id':
                return _reject_manifest('learner_identity_mismatch')
            return _reject_manifest('identity_mismatch',
                                    {'mismatched_field': field})
    if manifest.get('session_id') != context.get('session_id'):
        return _reject_manifest('session_identity_mismatch')

    # Frozen-component identity and baseline binding.
    frozen_identity = manifest.get('frozen_component_identity')
    if not isinstance(frozen_identity, dict):
        return _reject_manifest('frozen_component_identity_mismatch')
    if (manifest.get('core_hash') != approved.get('core_hash')
            or frozen_identity.get('identifier') != approved.get('identifier')
            or frozen_identity.get('core_hash') != approved.get('core_hash')
            or frozen_identity.get('core_hashes') != approved.get('core_hashes')):
        return _reject_manifest('frozen_component_identity_mismatch')

    # Full manifest digest over canonical manifest object (excluding no fields
    # because digest is stored outside the manifest object).
    computed_manifest_digest = canon.domain_digest(
        'tril-snapshot-manifest-v1', manifest)
    if computed_manifest_digest != manifest_digest:
        return _reject_manifest('manifest_digest_mismatch')

    # Expected inventory is derived independently from requirements + enabled
    # components + approved baseline, never from the supplied manifest alone.
    required_frozen = [item['path'] for item in
                       requirements.get('required_frozen_artifacts') or []]
    enabled = list(context.get('enabled_components') or [])
    persistent_map = requirements.get(
        'persistent_cognitive_component_paths') or {}
    required_persistent = []
    for component in enabled:
        if component not in persistent_map:
            return _reject_manifest('unknown_enabled_component')
        required_persistent.extend(persistent_map[component])
    required_admin = list(
        requirements.get('required_administrative_artifacts') or [])
    required = set(required_frozen + required_persistent + required_admin)
    optional = set(requirements.get('optional_artifacts') or [])
    evaluator_owned = set(requirements.get('evaluator_owned_excluded') or [])

    entry_path_set = set(entry_paths)
    actual_path_set = set(normalized_actual_paths)

    if (entry_path_set & evaluator_owned) or (actual_path_set & evaluator_owned):
        return _reject_manifest('evaluator_owned_artifact_forbidden')

    missing_required = sorted(required - entry_path_set)
    if missing_required:
        return _reject_manifest('missing_required_artifact',
                                {'missing_required': missing_required[:5]})

    unexpected = sorted(entry_path_set - required - optional)
    if unexpected:
        return _reject_manifest('unexpected_artifact',
                                {'unexpected': unexpected[:5]})

    missing_actual = sorted(entry_path_set - actual_path_set)
    if missing_actual:
        return _reject_manifest('artifact_missing',
                                {'missing_actual': missing_actual[:5]})
    unlisted_actual = sorted(actual_path_set - entry_path_set)
    if unlisted_actual:
        return _reject_manifest('unlisted_actual_artifact',
                                {'unlisted_actual': unlisted_actual[:5]})

    actual_by_path = {}
    for raw_key, content in actual_files.items():
        actual_by_path[canon.normalize_manifest_path(raw_key)] = content
    entry_hash_by_path = dict(normalized_entries)

    # Raw artifact byte hashes (exact bytes, no canonicalization).
    for path in sorted(entry_path_set):
        content = actual_by_path[path]
        if isinstance(content, str):
            raw = content.encode('utf-8')
        else:
            raw = bytes(content)
        actual_digest = hashlib.sha256(raw).hexdigest()
        if actual_digest != entry_hash_by_path[path]:
            return _reject_manifest('artifact_byte_hash_mismatch',
                                    {'path': path})

    # Frozen file hashes must match the approved baseline manifest.
    approved_frozen_hashes = approved.get('file_hashes') or {}
    for path in required_frozen:
        if path not in approved_frozen_hashes:
            return _reject_manifest('approved_baseline_incomplete',
                                    {'path': path})
        if entry_hash_by_path.get(path) != approved_frozen_hashes[path]:
            return _reject_manifest('frozen_artifact_hash_mismatch',
                                    {'path': path})

    # Administrative ledger digest independently recomputed from saved admin
    # state, separate from persistent cognitive state.
    if 'admin_state' not in context or 'event_ledger_sha256' not in manifest:
        return _reject_manifest('event_ledger_digest_mismatch')
    expected_event_ledger = canon.domain_digest(
        'tril-admin-state-v1', context['admin_state'])
    if manifest.get('event_ledger_sha256') != expected_event_ledger:
        return _reject_manifest('event_ledger_digest_mismatch')

    # Per-component raw journal byte hashes.
    component_hashes = manifest.get('component_hashes')
    if not isinstance(component_hashes, dict):
        return _reject_manifest('component_hash_mismatch')
    if set(component_hashes.keys()) != set(enabled):
        return _reject_manifest('component_hash_set_mismatch')
    primary_paths = requirements.get('primary_component_journal_paths') or {}
    for component in enabled:
        primary = primary_paths.get(component)
        if primary not in entry_hash_by_path:
            return _reject_manifest('component_hash_mismatch')
        if component_hashes.get(component) != entry_hash_by_path[primary]:
            return _reject_manifest('component_hash_mismatch',
                                    {'component': component})

    # Persistent cognitive state digest separately recomputed from state only.
    if 'persistent_state' not in context:
        return _reject_manifest('state_hash_mismatch')
    expected_state_hash = canon.domain_digest(
        'tril-state-v1', context['persistent_state'])
    if manifest.get('state_hash') != expected_state_hash:
        return _reject_manifest('state_hash_mismatch')

    # Frozen component manifest digest from approved baseline.
    if 'frozen_component_manifest' not in approved:
        return _reject_manifest('approved_baseline_incomplete')
    expected_frozen_manifest = canon.domain_digest(
        'tril-manifest-v1', approved['frozen_component_manifest'])
    if manifest.get('frozen_component_manifest_sha256') != expected_frozen_manifest:
        return _reject_manifest('frozen_component_manifest_digest_mismatch')

    # Mutable manifest digest recomputed from manifest fields.
    expected_mutable_manifest = canon.domain_digest(
        'tril-mutable-state-v1', mutable_manifest_projection(manifest))
    if manifest.get('mutable_state_manifest_sha256') != expected_mutable_manifest:
        return _reject_manifest('mutable_state_manifest_digest_mismatch')

    return {
        'lifecycle_accept': True,
        'reason_code': 'manifest_complete_valid',
        'restoration_gate': 'ALLOWED',
        'simulated_restoration_performed': False,
        'blocked_before_restoration': False,
    }
