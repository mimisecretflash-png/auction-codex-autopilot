"""Minimal trusted write broker for the WF04 file-whitelist control.

The trusted controller supplies the exact allowlist and the isolated staging root. Proposed file
contents from the read-only implementation model are untrusted data: they are only checked and
written as bytes, never parsed, imported or executed.

Behaviour: every proposal is validated before anything is written, and any rejection leaves the
staging tree unchanged. Accepted content is first written to temporary files, then swapped into
place. If a swap fails, files already swapped are restored and created directories are removed.

NOT an OS sandbox. This module does not isolate processes, accounts, ACLs, network or credentials,
and it cannot stop another process with write access to the staging root from changing the tree
(time-of-check to time-of-use races remain). WF04 still needs OS-level account/ACL separation and
tool restrictions; this is only the trusted file-level control. Offline, standard library only.
"""
from __future__ import annotations

import os
import re
import stat
import tempfile
from pathlib import Path, PureWindowsPath
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Union

FILE_ATTRIBUTE_REPARSE_POINT = 0x400  # Windows junctions and other reparse points
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_RESERVED_NAMES = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?$", re.IGNORECASE)

Proposal = Tuple[str, Union[str, bytes]]


class BrokerRejected(Exception):
    """Raised before any write. `reasons` is a list of (path, reason) pairs."""

    def __init__(self, reasons: Iterable[Tuple[str, str]]) -> None:
        self.reasons = list(reasons)
        super().__init__("; ".join(f"{path}: {why}" for path, why in self.reasons))


class BrokerCommitError(Exception):
    """Raised when the swap phase fails. `incomplete` lists paths that could not be restored."""

    def __init__(self, message: str, incomplete: Sequence[str] = ()) -> None:
        self.incomplete = list(incomplete)
        super().__init__(message)


def path_problem(path: object) -> Optional[str]:
    """Return why a relative POSIX path is unsafe, or None. Used for trusted and untrusted paths alike."""
    if not isinstance(path, str) or not path:
        return "path must be a non-empty string"
    if _CONTROL_CHARS.search(path):
        return "control character in path"
    if "\\" in path:
        return "backslash not allowed; use '/'"
    if path.startswith("/"):
        return "absolute path"
    win = PureWindowsPath(path)
    if win.drive or win.root:
        return "drive or UNC path"
    for part in path.split("/"):
        if part in ("", ".", ".."):
            return "empty, '.' or '..' component"
        if ":" in part:
            return "colon not allowed (drive or stream syntax)"
        if part[-1] in ". ":
            return "trailing dot or space"
        if _RESERVED_NAMES.match(part):
            return "Windows reserved device name"
    return None


def _is_link(st: os.stat_result) -> bool:
    """True for a symlink, a junction or any other reparse point."""
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT)


class WriteBroker:
    def __init__(self, staging_root: Union[str, os.PathLike], allowlist: Iterable[str]) -> None:
        self._root_path = Path(staging_root)
        if not self._root_ok():
            raise ValueError("staging root must be an existing real directory (not a link)")
        self.root = self._root_path.resolve(strict=True)
        entries = list(allowlist)
        for entry in entries:
            problem = path_problem(entry)
            if problem:
                raise ValueError(f"invalid allowlist entry {entry!r}: {problem}")
        self.allowlist = frozenset(entries)

    def apply(self, proposals: Iterable[Proposal]) -> List[str]:
        """Validate every proposal, then write all of them or none. Returns the written paths."""
        plan = self._validate(list(proposals))
        self._commit(plan)
        return sorted(plan)

    def _root_ok(self) -> bool:
        try:
            st = os.lstat(self._root_path)
        except OSError:
            return False
        return stat.S_ISDIR(st.st_mode) and not _is_link(st)

    def _validate(self, proposals: List[object]) -> Dict[str, bytes]:
        reasons: List[Tuple[str, str]] = []
        plan: Dict[str, bytes] = {}
        seen: Dict[str, str] = {}  # casefolded path -> first spelling, catches duplicates and case variants
        if not self._root_ok():
            reasons.append(("<staging root>", "no longer an existing real directory"))
        for item in proposals:
            if not (isinstance(item, tuple) and len(item) == 2):
                reasons.append(("<malformed>", "proposal must be a (path, content) tuple"))
                continue
            path, content = item
            problem = path_problem(path)
            if problem:
                reasons.append((str(path)[:200], problem))
                continue
            folded = path.casefold()
            if folded in seen:
                reasons.append((path, f"duplicate of {seen[folded]!r}"))
                continue
            seen[folded] = path
            if path not in self.allowlist:
                reasons.append((path, "not in the exact allowlist"))
                continue
            if isinstance(content, bytes):
                data = content
            elif isinstance(content, str):
                try:
                    data = content.encode("utf-8")
                except UnicodeEncodeError:
                    reasons.append((path, "content is not valid UTF-8 text"))
                    continue
            else:
                reasons.append((path, "content must be str or bytes"))
                continue
            plan[path] = data
        for path in plan:
            problem = self._target_problem(path)
            if problem:
                reasons.append((path, problem))
        if reasons:
            raise BrokerRejected(reasons)
        return plan

    def _target_problem(self, path: str) -> Optional[str]:
        parts = path.split("/")
        current = self.root
        for depth, part in enumerate(parts):
            current = current / part
            shown = "/".join(parts[: depth + 1])
            try:
                st = os.lstat(current)
            except FileNotFoundError:
                return None  # nothing below here exists yet; creation stays inside the validated root
            except OSError as exc:
                return f"cannot inspect: {exc.strerror or exc}"
            if _is_link(st):
                return f"link or reparse point at {shown!r}"
            if depth < len(parts) - 1:
                if not stat.S_ISDIR(st.st_mode):
                    return f"{shown!r} is not a directory"
                continue
            if stat.S_ISDIR(st.st_mode):
                return "target is a directory"
            if not stat.S_ISREG(st.st_mode):
                return "target is not a regular file"
            if st.st_nlink > 1:
                return "target is hard-linked elsewhere"
        return None

    def _missing_dirs(self, directory: Path) -> List[Path]:
        missing = []
        while not os.path.lexists(directory):
            missing.append(directory)
            directory = directory.parent
        return list(reversed(missing))  # top-down, so creation order is valid

    def _commit(self, plan: Dict[str, bytes]) -> None:
        staged: List[Tuple[str, Path]] = []  # (temp file, final path)
        originals: Dict[Path, Tuple[bytes, int]] = {}  # final path -> (previous bytes, previous mode), for restore
        created: List[Path] = []  # directories created by this write
        try:
            # Phase 1: stage every file. No target path is changed here.
            for rel in sorted(plan):
                final = self.root.joinpath(*rel.split("/"))
                for directory in self._missing_dirs(final.parent):
                    os.mkdir(directory)
                    created.append(directory)
                fd, tmp = tempfile.mkstemp(dir=final.parent, prefix=".broker-", suffix=".tmp")
                staged.append((tmp, final))
                with os.fdopen(fd, "wb") as handle:
                    handle.write(plan[rel])
                    handle.flush()
                    os.fsync(handle.fileno())
                if os.path.lexists(final):
                    originals[final] = (final.read_bytes(), stat.S_IMODE(os.stat(final).st_mode))
                    os.chmod(tmp, originals[final][1])  # mkstemp creates 0600; keep the existing mode on swap
            # Phase 2: swap in. Only this step changes target paths.
            for tmp, final in staged:
                os.replace(tmp, final)
        except Exception as exc:
            incomplete = self._rollback(staged, originals, created)
            if incomplete:
                raise BrokerCommitError(f"write failed and rollback incomplete: {exc}", incomplete) from exc
            raise BrokerCommitError(f"write failed; all changes rolled back: {exc}") from exc
        except BaseException:
            self._rollback(staged, originals, created)
            raise

    def _rollback(self, staged: List[Tuple[str, Path]], originals: Dict[Path, Tuple[bytes, int]],
                  created: List[Path]) -> List[str]:
        failed: List[str] = []
        for tmp, final in staged:
            try:
                if os.path.lexists(tmp):  # swap never happened for this file
                    os.remove(tmp)
                    continue
                if final in originals:
                    data, mode = originals[final]
                    # The swapped-in inode may be read-only, so restore through a fresh writable temp file.
                    fd, restore_tmp = tempfile.mkstemp(dir=final.parent, prefix=".broker-", suffix=".tmp")
                    try:
                        with os.fdopen(fd, "wb") as handle:
                            handle.write(data)
                            handle.flush()
                            os.fsync(handle.fileno())
                        os.chmod(restore_tmp, mode)
                        os.replace(restore_tmp, final)
                    except BaseException:
                        if os.path.lexists(restore_tmp):
                            os.remove(restore_tmp)
                        raise
                else:
                    os.remove(final)
            except OSError:
                failed.append(str(final))
        for directory in reversed(created):
            try:
                os.rmdir(directory)
            except OSError:
                failed.append(str(directory))
        return failed
