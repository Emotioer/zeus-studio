# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Auto translation (الترجمة أوتوماتيك), Arabic <-> English.

Primary: Google Translate via deep-translator (needs internet, high quality).
Offline fallback: argostranslate if installed. Never crashes the pipeline:
on failure it returns the original text and flags engine='failed'.
"""
def translate_text(text, source="auto", target="en"):
    errs = []
    src = "ar" if source == "auto" else source
    try:
        from deep_translator import GoogleTranslator
        return {"text": GoogleTranslator(source=source, target=target).translate(text),
                "engine": "google"}
    except Exception as e:
        errs.append(str(e)[:120])
    try:
        from deep_translator import MyMemoryTranslator
        mm = {"ar": "ar-EG", "en": "en-US"}
        return {"text": MyMemoryTranslator(
                    source=mm.get(src, src), target=mm.get(target, target)).translate(text),
                "engine": "mymemory"}
    except Exception as e:
        errs.append(str(e)[:120])
    try:
        import argostranslate.translate
        return {"text": argostranslate.translate.translate(text, src, target),
                "engine": "argos-offline"}
    except Exception as e:
        errs.append(str(e)[:120])
    return {"text": text, "engine": "failed", "error": " | ".join(errs)}

def translate_segments(segments, target="en"):
    out = []
    for s in segments:
        t = translate_text(s["text"], target=target)
        out.append({**s, "translation": t["text"], "engine": t["engine"]})
    return out
