import subprocess as sp

import pytest

from codefable_export.services.media import BIN


@pytest.fixture(scope="session")
def sources(tmp_path_factory):
    folder = tmp_path_factory.mktemp("mídia local")
    paths = []
    for name, video, audio in [
        ("Horizonte azul [abcdefghijk]", True, True),
        ("Sem áudio", True, False),
        ("Silêncio", False, True),
    ]:
        path = folder / (name + (".mp4" if video else ".wav"))
        args = [BIN / "ffmpeg.exe", "-v", "error"]
        if video:
            args += ["-f", "lavfi", "-i", "testsrc2=s=640x360:d=4"]
        if audio:
            args += ["-f", "lavfi", "-i", "anullsrc=d=4"]
        sp.run([*args, path], check=True)
        paths.append(str(path))
    return paths
