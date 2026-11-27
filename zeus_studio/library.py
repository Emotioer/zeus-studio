# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""The 100+ template registry: one place that counts and lists everything."""
from . import captions, cliffhangers, formats, hooks, templates, thumbnail

def inventory():
    n_hooks = len(hooks.GENERIC) + sum(len(v) for v in hooks.KEYWORD_HOOKS.values())
    n_cliffs = sum(len(v) for v in cliffhangers.CLIFFHANGERS.values())
    inv = {
        "caption_styles": sorted(captions.CAPTION_STYLES),
        "card_templates": sorted(templates.CARD_KINDS),
        "hook_templates": n_hooks,
        "cliffhanger_templates": n_cliffs,
        "reel_formats": sorted(formats.FORMATS),
        "thumbnail_themes": sorted(thumbnail.THEMES),
    }
    counts = {"caption_styles": len(inv["caption_styles"]),
              "card_templates": len(inv["card_templates"]),
              "hook_templates": n_hooks,
              "cliffhanger_templates": n_cliffs,
              "reel_formats": len(inv["reel_formats"]),
              "thumbnail_themes": len(inv["thumbnail_themes"])}
    counts["TOTAL"] = sum(counts.values())
    return inv, counts

if __name__ == "__main__":
    inv, counts = inventory()
    for k, v in counts.items():
        print("%-22s %s" % (k, v))
