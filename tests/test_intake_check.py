"""Synthetic fixtures only; no actual private credentials or third-party assets."""
import hashlib
import json
from pathlib import Path
import stat
import tempfile
import unittest
import warnings
import zipfile
from unittest.mock import patch

from tools.intake_check import MANIFEST, check, normalized_path


def manifest(files):
    return json.dumps({
        "format_version": 1,
        "summary": "Synthetic contribution",
        "files": [
            {"path": path, "sha256": hashlib.sha256(data).hexdigest(),
             "origin": "Original test fixture", "license": "MIT"}
            for path, data in files.items()
        ],
    }).encode()


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def folder(self, files):
        stage = self.root / "stage"
        stage.mkdir()
        for name, value in {**files, MANIFEST: manifest(files)}.items():
            location = stage / name
            location.parent.mkdir(parents=True, exist_ok=True)
            location.write_bytes(value)
        return stage

    def archive(self, files, extra=()):
        path = self.root / "contribution.zip"
        with zipfile.ZipFile(path, "w") as archive:
            for name, data in {**files, MANIFEST: manifest(files)}.items():
                archive.writestr(name, data)
            for name, data in extra:
                archive.writestr(name, data)
        return path

    def test_valid_folder(self):
        report = check(self.folder({"render/mesh.py": b"print('mesh')\n"}))
        self.assertEqual(report["status"], "PASS_PREFLIGHT_ONLY")
        self.assertEqual(report["files"], 2)

    def test_valid_zip(self):
        report = check(self.archive({"math.py": b"return_value = 1\n"}))
        self.assertEqual(report["status"], "PASS_PREFLIGHT_ONLY")

    def test_zip_traversal(self):
        report = check(self.archive({}, [("../escape", b"x")]))
        self.assertEqual(report["status"], "REJECT")
        self.assertFalse((self.root / "escape").exists())

    def test_zip_case_collides(self):
        report = check(self.archive({"Scene.py": b"a"}, [("scene.py", b"b")]))
        self.assertEqual(report["status"], "REJECT")
        self.assertTrue(any("colliding" in e for e in report["errors"]))

    def test_zip_file_directory_conflict(self):
        report = check(self.archive({"foo": b"a"}, [("foo/bar", b"b")]))
        self.assertEqual(report["status"], "REJECT")
        self.assertTrue(any("parent path" in e for e in report["errors"]))

    def test_zip_symlink(self):
        entry = zipfile.ZipInfo("link")
        entry.create_system = 3
        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
        report = check(self.archive({}, [(entry, b"../somewhere")]))
        self.assertTrue(any("symlink" in e for e in report["errors"]))

    def test_folder_symlink(self):
        root = self.folder({})
        target = self.root / "external"
        target.write_text("synthetic fixture")
        try:
            (root / "link").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        self.assertEqual(check(root)["status"], "REJECT")

    def test_duplicate_zip_member(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=UserWarning)
            report = check(self.archive({"file.py": b"x"}, [("file.py", b"y")]))
        self.assertTrue(any("duplicate" in e for e in report["errors"]))

    def test_private_path(self):
        self.assertEqual(check(self.archive({}, [(".env", b"x")]))["status"], "REJECT")

    def test_potential_secret_value_withheld(self):
        value = b"gh" + b"p_" + b"Z" * 36
        report = check(self.folder({"code.txt": value}))
        self.assertEqual(report["status"], "REJECT")
        self.assertTrue(any("github-token" in e for e in report["errors"]))
        self.assertNotIn(value.decode(), json.dumps(report))

    def test_integrity_mismatch(self):
        root = self.folder({"math.py": b"x"})
        (root / "math.py").write_bytes(b"y")
        self.assertTrue(any("SHA-256 mismatch" in e for e in check(root)["errors"]))

    def test_duplicate_manifest_key(self):
        root = self.folder({})
        content = b'{"format_version":1,"format_version":1,"summary":"test","files":[]}'
        (root / MANIFEST).write_bytes(content)
        self.assertTrue(any("duplicate JSON" in e for e in check(root)["errors"]))

    def test_archive_limit(self):
        archive = self.archive({"small.txt": b"x"})
        with patch("tools.intake_check.MAX_ARCHIVE", 1):
            self.assertTrue(any("compressed archive" in e for e in check(archive)["errors"]))

    def test_manifest_missing(self):
        self.assertTrue(any("missing root" in e for e in check(self.root)["errors"]))

    def test_missing_licensing(self):
        root = self.folder({"math.py": b"x"})
        data = json.loads((root / MANIFEST).read_bytes())
        data["files"][0]["license"] = "NOASSERTION"
        (root / MANIFEST).write_text(json.dumps(data))
        self.assertEqual(check(root)["status"], "REJECT")

    def test_size_limit(self):
        archive = self.archive({"huge.txt": b"x" * 5000})
        with patch("tools.intake_check.MAX_FILE", 1024):
            self.assertTrue(any("file-size" in e for e in check(archive)["errors"]))

    def test_binary_requires_manual_review(self):
        report = check(self.folder({"mesh.glb": b"glTF\0\xff"}))
        self.assertEqual(report["status"], "PASS_PREFLIGHT_ONLY")
        self.assertEqual(len(report["manual_review"]), 1)

    def test_bad_paths(self):
        for path in ("/a", "C:/a", "a\\b", "a/../b", ".ssh/id_rsa", "a/COM1", "a/\uff0e\uff0e/b", "a.tar.gz", "a\x00b"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                normalized_path(path)


if __name__ == "__main__":
    unittest.main()
