from importlib.resources import files
from importlib.util import find_spec
from functools import lru_cache


def _resolve_styles_package() -> str:
    """Находит импортируемое имя пакета со стилями (UI или src.UI)."""
    for candidate in ("UI.resources.styles", "src.UI.resources.styles"):
        if find_spec(candidate) is not None:
            return candidate
    raise ImportError(
        "Не найден пакет со стилями. Ожидался "
        "'UI.resources.styles' (или 'src.UI.resources.styles')."
    )


@lru_cache(maxsize=None)
def _load_qss(name: str) -> str:
    return (
        files(_resolve_styles_package())
        .joinpath(f"{name}.qss")
        .read_text(encoding="utf-8")
    )


def get_css(is_linux: bool) -> str:
    parts = []
    if is_linux:
        parts.append(_load_qss("linux_font"))
    parts.append(_load_qss("base"))
    return "\n".join(parts)