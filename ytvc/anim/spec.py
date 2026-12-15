"""What a scene's "anim" entry in story.json may contain. Kept free of cairo so story.json loads without it."""
from ..errors import PackError

BGS = ("sky", "plain", "city", "night")
MOODS = ("happy", "sad", "think", "surprised", "angry")
COLOR_NAMES = ("blue", "red", "green", "yellow", "purple", "orange", "navy", "grey")
ICON_NAMES = (
    "coin", "cash", "bank", "house", "car", "shop", "card", "phone", "person", "people", "chart_up", "chart_down",
    "clock", "piggy", "gold", "shield", "lock", "question", "idea", "globe", "factory", "briefcase", "school",
    "heart", "warning", "check", "cross", "cart", "gift", "plane", "document", "calendar", "percent", "fire",
    "tree", "star",
)

# type -> (required keys, optional keys, keys every item may have, item count range or None)
TYPES = {
    "title": (("text",), ("sub", "bg"), None, None),
    "icons": (("items",), ("title", "bg"), ("icon", "label", "at"), (1, 5)),
    "flow": (("items",), ("title", "bg"), ("icon", "label", "at"), (2, 5)),
    "compare": (("left", "right"), ("title", "bg"), ("icon", "label", "value", "at"), None),
    "bars": (("items",), ("title", "bg", "prefix", "suffix"), ("label", "value", "color", "at"), (1, 6)),
    "counter": (("value",), ("from", "prefix", "suffix", "label", "icon", "decimals", "bg"), None, None),
    "person": ((), ("say", "mood", "icon", "title", "bg", "at"), None, None),
    "pie": (("items",), ("title", "bg"), ("label", "value", "color", "at"), (2, 6)),
    "timeline": (("items",), ("title", "bg"), ("date", "label", "icon", "at"), (2, 6)),
    "place": (("icon",), ("title", "bg"), None, None),
}
ITEM_NEEDS = {"icons": ("icon",), "flow": ("icon",), "compare": ("label",), "bars": ("label", "value"),
              "pie": ("label", "value"), "timeline": ("label",)}


def _icon(name, where):
    if name not in ICON_NAMES:
        raise PackError(f"{where}: unknown icon \"{name}\" (use {', '.join(ICON_NAMES)}).")


def parts(spec):
    """The pieces of a scene that appear one after another (items, or left then right)."""
    if spec["type"] == "compare":
        return [spec["left"], spec["right"]]
    if spec["type"] == "person":
        return [spec] if spec.get("say") else []
    return list(spec.get("items", []))


def validate(spec, where):
    """
    Checks one "anim" entry and raises a plain-language PackError naming the problem.

    Parameters:
    spec (dict): The "anim" value of a scene in story.json.
    where (str): How to name the scene in messages, e.g. "Scene 4".
    """
    if not isinstance(spec, dict) or "type" not in spec:
        raise PackError(f"{where}: \"anim\" needs a \"type\" ({', '.join(TYPES)}).")
    kind = spec["type"]
    if kind not in TYPES:
        raise PackError(f"{where}: unknown animation type \"{kind}\" (use {', '.join(TYPES)}).")
    need, opt, item_keys, count = TYPES[kind]
    for k in need:
        if k not in spec:
            raise PackError(f"{where}: a \"{kind}\" animation needs \"{k}\".")
    extra = set(spec) - set(need) - set(opt) - {"type"}
    if extra:
        raise PackError(f"{where}: \"{kind}\" doesn't use {', '.join(sorted(extra))}.")
    if spec.get("bg", "sky") not in BGS:
        raise PackError(f"{where}: unknown bg \"{spec['bg']}\" (use {', '.join(BGS)}).")
    if kind == "person" and spec.get("mood", "happy") not in MOODS:
        raise PackError(f"{where}: unknown mood \"{spec['mood']}\" (use {', '.join(MOODS)}).")
    if "icon" in spec:
        _icon(spec["icon"], where)
    if kind == "counter" and not isinstance(spec["value"], (int, float)):
        raise PackError(f"{where}: counter \"value\" must be a number.")
    if item_keys is None:
        return
    items = parts(spec)
    if count and not count[0] <= len(items) <= count[1]:
        raise PackError(f"{where}: a \"{kind}\" animation takes {count[0]}-{count[1]} items, not {len(items)}.")
    for i, it in enumerate(items, 1):
        if not isinstance(it, dict):
            raise PackError(f"{where}: item {i} must be an object like {{\"label\": ...}}.")
        extra = set(it) - set(item_keys)
        if extra:
            raise PackError(f"{where}: item {i} doesn't use {', '.join(sorted(extra))}.")
        for k in ITEM_NEEDS.get(kind, ()):
            if k not in it:
                raise PackError(f"{where}: item {i} needs \"{k}\".")
        if "icon" in it:
            _icon(it["icon"], f"{where} item {i}")
        if "color" in it and it["color"] not in COLOR_NAMES:
            raise PackError(f"{where} item {i}: unknown color \"{it['color']}\" (use {', '.join(COLOR_NAMES)}).")
        if "value" in it and kind in ("bars", "pie") and not isinstance(it["value"], (int, float)):
            raise PackError(f"{where} item {i}: \"value\" must be a number.")


def validate_thumbnail(t):
    """Checks story.json "thumbnail": {"text", "highlight", "icon", "mood"} (all optional)."""
    if not isinstance(t, dict):
        raise PackError("story.json \"thumbnail\" must be an object like {\"text\": ..., \"icon\": ...}.")
    extra = set(t) - {"text", "highlight", "icon", "mood"}
    if extra:
        raise PackError(f"Thumbnail doesn't use {', '.join(sorted(extra))} (use text, highlight, icon, mood).")
    if "icon" in t:
        _icon(t["icon"], "Thumbnail")
    if t.get("mood", "happy") not in MOODS:
        raise PackError(f"Thumbnail: unknown mood \"{t['mood']}\" (use {', '.join(MOODS)}).")
