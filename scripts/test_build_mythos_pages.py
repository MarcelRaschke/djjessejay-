import tempfile
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
from build_mythos_pages import build, verify, expected, OUTPUT, PINS, audit

SOURCE = Path(__file__).resolve().parents[1]

class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.src = self.base / "src"; self.src.mkdir()
        for name in PINS:
            shutil.copyfile(SOURCE / name, self.src / name)
        self.output = self.base / "output"
    def test_actual_four_pages_and_only_six_outputs(self):
        # Harmless decoys represent excluded files; never read actual historic data.
        for name in ("guestbook.sql","djjessejay.sql","RadioStudio.mov","contact.php"):
            (self.src / name).write_text("excluded")
        (self.src/"workers").mkdir()
        (self.src/"workers"/"script.js").write_text("excluded")
        report=build(self.src,self.output)
        self.assertEqual({p.name for p in self.output.iterdir()}, OUTPUT)
        self.assertEqual(len(report["files"]),6)
        for name in PINS:
            if name != "mythos.html":
                self.assertEqual((self.src/name).read_bytes(),(self.output/name).read_bytes())
        self.assertIn("https://djjessejay.ch/BDSN/booking.html",(self.output/"mythos.html").read_text())
        self.assertIn("https://djjessejay.ch/BDSN/music.html",(self.output/"mythos.html").read_text())
    def test_source_tamper_rejects_without_partial_output(self):
        (self.src/"mythos.html").write_text("<p>changed</p>")
        with self.assertRaises(ValueError): build(self.src,self.output)
        self.assertFalse(self.output.exists())
    def test_source_symlink_rejects(self):
        name="mythos.html"
        (self.src/name).unlink()
        (self.src/name).symlink_to(SOURCE/name)
        with self.assertRaises(OSError): build(self.src,self.output)
        self.assertFalse(self.output.exists())
    def test_existing_output_refused(self):
        self.output.mkdir()
        with self.assertRaises(ValueError): build(self.src,self.output)
    def test_artifact_tamper_rejected(self):
        build(self.src,self.output)
        (self.output/"home.html").write_text("tampered")
        with self.assertRaises(ValueError): verify(self.src,self.output)
    def test_extra_artifact_file_rejected(self):
        build(self.src,self.output)
        (self.output/"guestbook.sql").write_text("excluded")
        with self.assertRaises(ValueError): verify(self.src,self.output)
    def test_artifact_symlink_rejected(self):
        build(self.src,self.output)
        (self.output/"home.html").unlink()
        (self.output/"home.html").symlink_to(self.output/"index.html")
        with self.assertRaises(OSError): verify(self.src,self.output)
    def test_prohibited_markup_rejected(self):
        for payload in ('<script>1</script>','<a href="javascript:alert(1)">x</a>','<img src="x">','<p style="background:url(x)">x</p>','<meta http-equiv="refresh" content="0">'):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError): audit(payload)
