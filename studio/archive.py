"""Unpacks downloaded archives without trusting them."""
import shutil
import stat
import tarfile
import zipfile
from pathlib import Path

MAX_FILES = 60_000
MAX_BYTES = 1_500_000_000


class ArchiveError(Exception):
    """The message is shown to the user."""


def is_archive(path):
    return zipfile.is_zipfile(path) or tarfile.is_tarfile(path)


def unpack(path, folder):
    """Nothing can land outside the folder, and nothing in it is executable."""
    if zipfile.is_zipfile(path):
        _unpack_zip(path, Path(folder))
    elif tarfile.is_tarfile(path):
        _unpack_tar(path, Path(folder))
    else:
        raise ArchiveError('ما قدرت أفتح الملف المضغوط. بدعم zip وtar بأنواعه.')


def _check_size(count, total):
    if count > MAX_FILES or total > MAX_BYTES:
        raise ArchiveError('الملف المضغوط أكبر من المعقول، فوقفت.')


def _unpack_zip(path, folder):
    root = folder.resolve()
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        _check_size(len(entries), sum(entry.file_size for entry in entries))
        for entry in entries:
            target = (folder / entry.filename).resolve()
            if not target.is_relative_to(root):
                raise ArchiveError('الملف المضغوط بيحاول يكتب برا مجلده، فرفضته.')
            if entry.is_dir() or stat.S_ISLNK(entry.external_attr >> 16):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, open(target, 'wb') as out:
                shutil.copyfileobj(source, out)


def _unpack_tar(path, folder):
    with tarfile.open(path) as archive:
        members, total = [], 0
        for member in archive:
            members.append(member)
            total += member.size
            _check_size(len(members), total)
            if member.isfile():
                member.mode = 0o644
        try:
            # The 'data' filter refuses links and paths that leave the folder, and device files.
            archive.extractall(folder, members, filter='data')
        except tarfile.FilterError as error:
            raise ArchiveError('الملف المضغوط بيحاول يكتب برا مجلده، فرفضته.') from error
