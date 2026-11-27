# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Reel format presets (قوالب ريلز كاملة): named end-to-end configs.
--format NAME merges these over the director's parsed config."""

FORMATS = {
    "horror-karaoke": dict(caption_style="ghost", grade="horror", transition="fade",
                           shake="subtle", grain=12, flicker=True, music="drone",
                           cliffhanger=True, keyword_sfx=True, sfx=["riser"]),
    "hormozi-ar": dict(caption_style="hormozi", grade="punchy", transition="cut",
                       shake=None, grain=0, music="drone", keyword_sfx=True),
    "podcast-clip": dict(caption_style="podcast", grade="none", transition="cut",
                         music=None, keyword_sfx=False),
    "motivation": dict(caption_style="motivation", grade="golden", transition="fade",
                       music="drone", keyword_sfx=False),
    "quick-fact": dict(caption_style="facts", grade="punchy", transition="cut",
                       music=None, keyword_sfx=False),
    "storytime": dict(caption_style="karaoke", grade="none", transition="fade",
                      music="drone", cliffhanger=True),
    "news-break": dict(caption_style="breaking", grade="none", transition="cut",
                       music=None, keyword_sfx=False),
    "gaming-hype": dict(caption_style="gaming", grade="punchy", transition="cut",
                        shake="hard", grain=0, music="drone", keyword_sfx=True),
    "doc-cinematic": dict(caption_style="cinematic", grade="film", transition="fade",
                          music="drone", keyword_sfx=False),
    "vaporwave-edit": dict(caption_style="vaporwave", grade="neon", transition="fade",
                           grain=8, music="drone", keyword_sfx=False),
}
