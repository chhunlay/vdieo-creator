import subprocess

from PIL import Image

from ytvc import pack


def test_scene_number_from_generator_names():
    assert pack.scene_number("Scene_02_-_Option_1:_20261024225725.jpg") == 2
    assert pack.scene_number("Scene_31_–_Young_man_20261024225725.jpg") == 31
    assert pack.scene_number("Scene 083b.jpg") == 83
    assert pack.scene_number("Driver_turning_steering_wheel_2026.mp4") is None


def test_reference_files_are_never_scenes():
    assert pack.is_reference("Character_reference_sheet_illust…_20261024225725.jpg")
    assert pack.is_reference("Reference_Sheet_–_Main_Characters_2026.jpg")
    assert pack.is_reference("Cover_–_The_man_who_2026.jpg")
    assert not pack.is_reference("Scene_04_–_Exchanging_the_2026.jpg")


def test_chapter_number_with_or_without_space():
    assert pack.chapter_number("Chapter1.mp3") == 1
    assert pack.chapter_number("Chapter 5.mp3") == 5
    assert pack.chapter_number("Forest Lullabye.mp3") is None


def test_safe_name_drops_ampersand():
    assert pack.safe_name("Salt & Pepper") == "Salt and Pepper"


def test_majority_size_wins():
    assert pack.majority_size([(1376, 768), (1376, 768), (1920, 1080)]) == (1376, 768)


def test_check_accepts_chapters_made_by_ytvc_voice(tmp_path):
    out = tmp_path / "Pack Media"
    out.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "1",
                    str(out / "Chapter 1.wav")], check=True)
    Image.new("RGB", (1376, 768), "gray").save(tmp_path / "Scene 1.jpg")
    assert pack.check(tmp_path) == []
    assert (out / "Scene 001.jpg").exists()


def test_voice_file_picks_the_newest_take(tmp_path):
    for name in ("Chapter 1.mp3", "Chapter 1 - take 2.wav", "Chapter 1 - take 10.wav", "Chapter 12.wav", "Chapter 1 - notes.txt"):
        (tmp_path / name).write_bytes(b"x")
    assert pack.voice_file(tmp_path, 1).name == "Chapter 1 - take 10.wav"
    assert pack.voice_file(tmp_path, 12).name == "Chapter 12.wav"
    assert pack.voice_file(tmp_path, 3) is None
