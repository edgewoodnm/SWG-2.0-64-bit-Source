"""Build missing title labels using the target client's own language table."""


def mapping():
    for phase in range(1, 5):
        suffix = f"phase{phase}_master"
        yield "old_flurry_elder_level_" + suffix, "class_forcesensitive_" + suffix, "Classic "
    for rank in range(1, 5):
        source = f"force_title_jedi_rank_{rank:02d}"
        yield "old_flurry_elder_archive_" + source, source, "Force-Sensitive "
    for rank in ("padawan", "light_side_journeyman", "light_side_master",
                 "dark_side_journeyman", "dark_side_master"):
        for ability in ("force_manipulation", "force_power", "healing", "saber"):
            source = f"jedi_{rank}_{ability}_04"
            yield "old_flurry_elder_archive_" + source, source, "Legacy "
    for name, source, branches in (
        ("brawler", "combat_brawler", ("1handmelee", "2handmelee", "polearm", "unarmed")),
        ("teras_kasi", "combat_unarmed", ("ability", "accuracy", "speed", "support")),
    ):
        for suffix in ("novice", "master", *(branch + "_04" for branch in branches)):
            yield f"old_flurry_{name}_{suffix}", f"{source}_{suffix}", "Classic "


def additions(labels, enabled_titles):
    """Return only missing enabled keys. Fail before modifying any existing labels."""
    enabled = set(enabled_titles)
    result = {}
    for target, source, prefix in mapping():
        if target in enabled and target not in labels:
            value = labels.get(source)
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Missing source label " + source)
            result[target] = prefix + value
    return result
