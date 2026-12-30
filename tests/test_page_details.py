"""分類ページの説明文と、本文の画像の寸法（2026-12-29）"""
from affteam import build

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + (640).to_bytes(4, "big") + (480).to_bytes(4, "big") + b"\x00" * 8
JPG = (b"\xff\xd8\xff\xe0\x00\x04\x00\x00" b"\xff\xc0\x00\x11\x08" + (300).to_bytes(2, "big") + (200).to_bytes(2, "big") + b"\x00" * 12)


def test_image_size_and_attributes(tmp_path):
    (tmp_path / "a.png").write_bytes(PNG)
    (tmp_path / "b.jpg").write_bytes(JPG)
    assert build._image_size(tmp_path / "a.png") == (640, 480)
    assert build._image_size(tmp_path / "b.jpg") == (200, 300)
    out = build._size_images('<img alt="x" src="../images/b.jpg" />', tmp_path)
    assert 'width="200" height="300"' in out
    assert build._size_images(out, tmp_path) == out                          # 2回かけても増えない
    missing = '<img alt="x" src="../images/none.jpg" />'
    assert build._size_images(missing, tmp_path) == missing                  # ない画像では止まらない


def test_topic_desc_uses_titles_within_limit():
    d = build._topic_desc("サイト", "分類", ["題その一｜副題", "題" * 40, "題" * 40])
    assert "「題その一」" in d and "副題" not in d and len(d) <= 120
    assert build._topic_desc("サイト", "分類", ["題" * 200]) == "サイトの「分類」の記事一覧です。"
