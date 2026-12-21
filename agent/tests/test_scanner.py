from pathlib import Path

from app.scanner.scanner import hash_file, is_excluded, scan_folder


def test_hash_file_deterministic(tmp_path: Path):
    f = tmp_path / "a.txt"
    f.write_text("hello")
    assert hash_file(f) == hash_file(f)
    f.write_text("world")
    first = hash_file(tmp_path / "a.txt")
    g = tmp_path / "b.txt"
    g.write_text("hello")
    assert hash_file(g) != first


def test_is_excluded_dotfiles_and_dirs(tmp_path: Path):
    assert is_excluded(tmp_path / "repo" / ".git" / "config", set())
    assert is_excluded(tmp_path / "x" / "node_modules" / "y.js", {"node_modules"})
    assert not is_excluded(tmp_path / "x" / "y.txt", {"node_modules"})


def test_scan_folder_filters_supported(tmp_path: Path):
    (tmp_path / "ok.md").write_text("hi")
    (tmp_path / "ok.txt").write_text("hi")
    (tmp_path / "skip.bin").write_bytes(b"\x00")
    (tmp_path / ".hidden.txt").write_text("hidden")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "dep.md").write_text("dep")

    entries, skipped = scan_folder(tmp_path)
    names = {e.file_name for e in entries}
    assert names == {"ok.md", "ok.txt"}
    assert any("skip.bin" in s for s in skipped)


def test_scan_folder_computes_hash_and_size(tmp_path: Path):
    f = tmp_path / "doc.txt"
    f.write_text("some content")
    entries, _ = scan_folder(tmp_path)
    assert len(entries) == 1
    e = entries[0]
    assert e.content_hash == hash_file(f)
    assert e.size_bytes == len("some content")
    assert e.extension == ".txt"
