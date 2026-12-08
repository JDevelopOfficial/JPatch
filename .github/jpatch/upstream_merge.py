"""Fail-closed, per-file three-way integration of upstream source snapshots.

Use Git's textual merge after normalizing line endings. Treat shared deletions
as already applied, and never resurrect a fork-deleted file modified upstream.
Only explicitly listed resource values receive the fork's branding transform.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile


class ImportConflict(ValueError):
    pass


def git_failure(args, error):
    """Never echo raw stderr, command arguments, remote URLs or credentials."""
    verbs = {'fetch', 'ls-tree', 'cat-file', 'merge-file', 'add', 'update-index',
             'rev-parse', 'merge-base', 'worktree', 'commit', 'merge', 'diff',
             'status', 'tag', 'for-each-ref'}
    operation = next((a for a in args if a in verbs), 'operation')
    stderr = (error.stderr or b'').decode('utf-8', errors='replace').lower()
    causes = [('could not resolve host', 'DNS lookup failed'),
              ('authentication failed', 'authentication failed'),
              ('permission denied', 'permission denied'),
              ('unable to auto-detect email', 'Git author identity is missing'),
              ('does not exist in index', 'patch references a file absent from the index'),
              ('conflict', 'unresolved merge conflict'),
              ('not a valid object', 'required Git object is missing'),
              ('bad object', 'required Git object is missing'),
              ('unable to access', 'remote access failed')]
    cause = next((label for marker, label in causes if marker in stderr),
                 'inspect the reported phase and reproduce locally; raw output withheld')
    return f'Git {operation} failed (exit {error.returncode}): {cause}'


def run(*args, cwd=None, data=None):
    try:
        return subprocess.run(['git', *args], cwd=cwd, input=data,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout
    except subprocess.CalledProcessError as error:
        raise ValueError(git_failure(args, error)) from None


def tree(ref, cwd):
    result = {}
    for record in run('ls-tree', '-rz', ref, cwd=cwd).split(b'\0'):
        if record:
            info, path = record.split(b'\t', 1)
            mode, kind, oid = info.decode().split()
            result[path.decode('utf-8')] = (mode, kind, oid)
    return result


def blobs(oids, cwd):
    oids = sorted(set(oids))
    raw = run('cat-file', '--batch', cwd=cwd, data=('\n'.join(oids)+'\n').encode())
    result, offset = {}, 0
    for oid in oids:
        end = raw.index(b'\n', offset)
        returned, kind, size = raw[offset:end].decode().split()
        if returned != oid or kind != 'blob':
            raise ValueError('Unsupported upstream tree object')
        size = int(size)
        result[oid] = raw[end+1:end+1+size]
        offset = end+size+2
    return result


STRING = re.compile(r'(<string\b[^>]*\bname="([^"]+)"[^>]*>)(.*?)(</string>)', re.S)
XML_COMMENT = re.compile(r'<!--.*?-->', re.S)


def actual_string_matches(text):
    """Find string tags outside XML comments without changing source offsets."""
    masked = XML_COMMENT.sub(lambda m: re.sub(r'[^\r\n]', ' ', m[0]), text)
    return list(STRING.finditer(masked))


def substitute_strings(text, callback):
    for match in reversed(actual_string_matches(text)):
        text = text[:match.start()] + callback(match) + text[match.end():]
    return text


def string_entries(data):
    """Return resource entries by key, rejecting malformed/ambiguous input."""
    text = data.decode('utf-8')
    entries = {}
    for match in actual_string_matches(text):
        key = match[2]
        if key in entries:
            raise ValueError(f'duplicate Android string resource: {key}')
        entries[key] = text[match.start():match.end()]
    return text, entries


def merge_string_resources(path, base, local, upstream, policy):
    """Three-way merge Android strings by resource name while keeping XML layout."""
    base = branded(path, base, policy)
    upstream = branded(path, upstream, policy)
    base_text, base_entries = string_entries(base)
    local_text, local_entries = string_entries(local)
    upstream_text, upstream_entries = string_entries(upstream)
    conflicts, replacements, additions = [], {}, []

    for key in sorted(base_entries.keys() | local_entries.keys() | upstream_entries.keys()):
        b, o, t = base_entries.get(key), local_entries.get(key), upstream_entries.get(key)
        if o == b:
            continue  # take upstream's edit, addition, or deletion
        if t == b:
            if o is None:
                replacements[key] = None
            elif t is not None:
                replacements[key] = o
            else:
                additions.append(o)
            continue
        if o == t:
            continue
        if b is None and o is not None and t is None:
            additions.append(o)
            continue
        conflicts.append(key)

    if conflicts:
        raise ImportConflict('Android string conflict: ' + json.dumps({'path': path, 'keys': conflicts}))

    # Start from the upstream document so upstream grouping, comments and order
    # remain intact. Apply only explicit local-only edits by their string key.
    if replacements:
        def replace_entry(match):
            key = match[2]
            if key not in replacements:
                return match[0]
            replacement = replacements.pop(key)
            return replacement or ''
        upstream_text = substitute_strings(upstream_text, replace_entry)
    if replacements:
        raise ImportConflict('Android string merge lost a resource key: ' + json.dumps({'path': path, 'keys': sorted(replacements)}))
    if additions:
        closing = re.search(r'</resources\s*>', upstream_text)
        if not closing:
            raise ImportConflict('Android string resource has no closing resources tag: ' + json.dumps({'path': path}))
        payload = ''.join('\n    ' + entry.replace('\n', '\n    ') for entry in additions) + '\n'
        upstream_text = upstream_text[:closing.start()] + payload + upstream_text[closing.start():]
    return upstream_text.encode('utf-8')


def branded(path, data, policy):
    if not (path.startswith('patches/src/main/resources/addresources/') and path.endswith('/strings.xml')):
        return data
    text = data.decode('utf-8')
    keys = set(policy.get('replace_morphe', []))
    overrides = policy.get('overrides', {})
    removed = set(policy.get('remove', []))
    return substitute_strings(text, lambda m: '' if m[2] in removed else m[1] + (overrides.get(m[2], m[3].replace('Morphe', 'JPatch') if m[2] in keys else m[3])) + m[4]).encode('utf-8')


def merge_sources(previous, target, work, excludes):
    work = Path(work)
    base, ours, theirs = (tree(ref, work) for ref in (previous, 'HEAD', target))
    excluded = lambda p: any(p == x or p.startswith(x + '/') for x in excludes)
    paths = sorted(p for p in base.keys() | theirs.keys() if base.get(p) != theirs.get(p) and not excluded(p))
    policy = work / '.github/jpatch/branding-strings.json'
    keys = json.loads(policy.read_text(encoding='utf-8')) if policy.exists() else {}
    review_file = work / '.github/jpatch/import-resolutions' / (target + '.json')
    reviews = json.loads(review_file.read_text(encoding='utf-8')) if review_file.exists() else {}
    compatibility = reviews.get('compatibility', {})
    compatibility_oids = []
    for path in compatibility:
        if Path(path).is_absolute() or '..' in Path(path).parts:
            raise ValueError('Invalid reviewed compatibility path')
        compatibility_oids.extend(tree.get(path)[2] for tree in (base, ours, theirs) if tree.get(path))
    all_blobs = blobs([t[p][2] for p in paths for t in (base, ours, theirs) if p in t]
                      + compatibility_oids, work)
    conflicts, updates = [], {}
    for path in paths:
        entries = [t.get(path) for t in (base, ours, theirs)]
        if any(e and (e[0] not in ('100644', '100755') or e[1] != 'blob') for e in entries):
            conflicts.append((path, 'unsupported file mode')); continue
        b, o, t = [all_blobs[e[2]] if e else None for e in entries]
        # Shared removal is a genuine three-way merge result, not a conflict bypass.
        if o == t:
            continue
        if o is None and b is not None and t is not None:
            conflicts.append((path, 'deleted locally, modified upstream')); continue
        if t is None:
            if o == b:
                updates[path] = (None, None)
            else:
                conflicts.append((path, 'modified locally, deleted upstream'))
            continue
        mode_b, mode_o, mode_t = [e[0] if e else None for e in entries]
        if mode_o != mode_b and mode_t != mode_b and mode_o != mode_t:
            conflicts.append((path, 'file mode conflict')); continue
        mode = mode_t if mode_o == mode_b else mode_o
        if o == b:
            updates[path] = (branded(path, t, keys), mode_t); continue
        if b is None or o is None or any(b'\0' in v for v in (b, o, t)):
            conflicts.append((path, 'add/add or binary conflict')); continue
        # Apply only the reviewed display-string policy to both ancestor and
        # incoming text. Local custom strings still participate in the merge.
        ancestor = branded(path, b.replace(b'\r\n', b'\n'), keys)
        incoming = branded(path, t.replace(b'\r\n', b'\n'), keys)
        local = o.replace(b'\r\n', b'\n')
        if path.startswith('patches/src/main/resources/addresources/') and path.endswith('/strings.xml'):
            try:
                updates[path] = (merge_string_resources(path, b, o, t, keys), mode)
            except ImportConflict as error:
                conflicts.append((path, str(error)))
            except (UnicodeDecodeError, ValueError) as error:
                conflicts.append((path, 'invalid Android string resource: ' + str(error)))
            continue
        with tempfile.TemporaryDirectory(prefix='jpatch-merge-') as directory:
            files = [Path(directory)/n for n in ('local', 'base', 'upstream')]
            for f, data in zip(files, (local, ancestor, incoming)):
                f.write_bytes(data)
            merged = subprocess.run(['git', 'merge-file', '-p', '--diff3', *map(str, files)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if merged.returncode == 0:
            updates[path] = (merged.stdout, mode)
        elif 0 < merged.returncode < 128:
            review = reviews.get(path)
            digests = [hashlib.sha256(v).hexdigest() for v in (b, o, t)]
            if review and review['inputs'] == digests:
                resolved = work / '.github/jpatch/import-resolutions' / review['file']
                if resolved.parent.resolve() != (work / '.github/jpatch/import-resolutions').resolve():
                    raise ValueError('Invalid reviewed resolution path')
                result = resolved.read_bytes().replace(b'\r\n', b'\n')
                if hashlib.sha256(result).hexdigest() != review['sha256']:
                    raise ValueError('Reviewed resolution checksum mismatch')
                updates[path] = (result, mode)
            else:
                conflicts.append((path, 'text conflict; explicit review required'))
        else:
            conflicts.append((path, 'text merge execution failed'))
    # Some fork-owned files are not touched by the upstream diff, yet use APIs
    # whose package or visibility changed. Apply only a reviewed, target-pinned
    # full-file resolution when every base/local/upstream input hash matches.
    for path, review in compatibility.items():
        entries = [tree.get(path) for tree in (base, ours, theirs)]
        if not entries[1] or any(entry and (entry[0] not in ('100644', '100755') or entry[1] != 'blob')
                                 for entry in entries):
            conflicts.append((path, 'reviewed compatibility file missing or unsupported'))
            continue
        contents = [all_blobs[entry[2]] if entry else None for entry in entries]
        digests = [hashlib.sha256(content).hexdigest() if content is not None else None
                   for content in contents]
        if review.get('inputs') != digests:
            conflicts.append((path, 'reviewed compatibility input hash mismatch'))
            continue
        resolved = work / '.github/jpatch/import-resolutions' / review['file']
        if resolved.parent.resolve() != (work / '.github/jpatch/import-resolutions').resolve():
            raise ValueError('Invalid reviewed compatibility resolution path')
        result = resolved.read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(result).hexdigest() != review['sha256']:
            raise ValueError('Reviewed compatibility resolution checksum mismatch')
        updates[path] = (result, entries[1][0])
    if conflicts:
        # JSON escaping prevents filenames injecting workflow commands or controls.
        for path, reason in conflicts:
            print('Import conflict: ' + json.dumps({'path': path, 'reason': reason}), flush=True)
        raise ImportConflict(f'{len(conflicts)} unresolved upstream conflicts; checkout unchanged')
    for path, (data, mode) in updates.items():
        output = work / path
        if data is None:
            output.unlink()
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(data)
    run('add', '--all', cwd=work)
    # Git on Windows does not infer executable bits from the filesystem.
    for path, (data, mode) in updates.items():
        if data is not None and mode == '100755':
            run('update-index', '--chmod=+x', '--', path, cwd=work)
    print(f'Merged {len(updates)} upstream files; protected fork paths retained', flush=True)
