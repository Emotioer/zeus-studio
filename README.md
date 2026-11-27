# استوديو زيوس (Zeus Studio)
© Ahmed Esmat — كل الحقوق محفوظة.

استوديو أوتوماتيكي مستقل بيعمل ريلز/شورتس رأسية (1080×1920، أقل من 16 ميجا) جاهزة للنشر.
**مش محتاج تعرف مونتاج. قول بالكلام انت عايز إيه.**

(اسم الاستوديو بيتغير من مكان واحد: `zeus_studio/brand.py`)

## التشغيل بجملة واحدة
```bash
python3 studio.py make --script scenes.json --describe "رعب، كابشن كاريوكي، زووم على الإيقاع، شاكة خفيفة"
python3 studio.py auto --input أي-فيديو.mp4          # مونتاج أوتوماتيك كامل
python3 studio.py edit --input raw.mp4 --describe "hormozi، زووم على الإيقاع"
python3 studio.py styles                             # معرض الستايلات
python3 studio.py demo                               # فيديو ديمو من الاستوديو نفسه
```

## أهم الحاجات اللي بيعملها
- **مونتاج أوتوماتيك كامل (auto):** ديله أي فيديو — يكتشف المشاهد، يختار أقوى اللقطات (طاقة الصوت)، يقصّها مونتاج، يكتب الكلام اللي اتقال (STT)، يحط كابشن كاريوكي بتوقيت حقيقي، موسيقى ومؤثرات، ويطلعلك ريل جاهز.
- **كتابة الكلام (STT):** faster-whisper بيحوّل صوت الفيديو لنص متوقت كلمة-كلمة (عربي وإنجليزي).
- **الترجمة أوتوماتيك:** عربي ↔ إنجليزي بضغطة واحدة، ويتركب على الكابشن فورًا (ستايل الترجمة الصفرا aswat_subs).
- **فصل الصوت (stems):** يفصل الصوت عن الموسيقى (demucs لو متاح، أو عزل ترددي سريع كبديل).
- **معرض ستايلات كابشن (11 ستايل):** hormozi, mrbeast, karaoke, cinematic, podcast, gold, minimal, pop, vhs, ghost (من اختراعنا)، وaswat_subs (ترجمة إنجليزي صفرا).
- **مونتاج على الإيقاع:** قصّ وزووم على إيقاع الصوت، punch-in، انتقالات، شاكة خفيفة، فيلم جرين.
- **مكتبة مؤثرات صوتية** متصنّعة محليًا وبتتشغل مع الكلمات المفتاحية في الكابشن.
- **عربي أولًا:** تشكيل واتجاه عربي صح (libraqm)، والتعليق الصوتي الافتراضي بصوت طبيعي مصري (Instinct Algenib)، وgTTS بديل أوفلاين فقط.
- **وضع سكريبت-لريل:** نص → مشاهد → خلفيات سينمائية → Ken Burns → تعليق صوتي → كابشن → mp4.
- **علامة المالك مدمجة:** ووترمارك "© Ahmed Esmat" أوتوماتيك (قابلة للقفل بـ"بدون علامة").

## مزايا التوقيع (من اختراع الاستوديو)
1. **مقياس الخطّاف (HookMeter):** يقيّم أول ٣ ثواني من ١٠٠ ويقولك بالعربي ليه المشاهد هيكمل أو هيعمل swipe.
2. **باليتة المزاج (MoodPalette):** كلمة واحدة — "رعب"، "حماس"، "فخم"، "سينمائي" — بتظبط كل حاجة.
3. **محرك التشويق (Cliffhanger Engine):** كارت نهاية أوتوماتيك بسؤال معلّق + دقات قلب + قطع للأسود.

## صيغة ملف السكريبت (scenes.json)
```json
{
  "question": "سؤال التشويق في الآخر؟",
  "scenes": [
    {"text": "جملة التعليق الصوتي", "caption_en": "English subtitle", "motif": "door"}
  ]
}
```

## المتطلبات
Python 3.10+, ffmpeg, `pip install -r requirements.txt`
(الاختياري للمميزات الإضافية: faster-whisper للـSTT، deep-translator للترجمة، demucs للفصل بالذكاء الاصطناعي)


## كروت جاهزة (templates)
```
python3 studio.py card --kind title --text "العنوان" --text2 "سطر تاني"
python3 studio.py card --kind intro     # مقدمة الاستوديو
python3 studio.py card --kind cta       # كارت تابعنا
python3 studio.py card --kind quote --text "اقتباس" --text2 "الكاتب"
python3 studio.py card --kind lower_third --text "الاسم" --text2 "الدور"
```

## ريلات متعددة من فيديو طويل
```
python3 studio.py auto --input long.mp4 --multi --reel-len 40
# يطلّع auto_reel_1.mp4 و auto_reel_2.mp4 ... كل لحظات القوة متقسمة على ريلات
```
الاستوديو بيسمع الفيديو، بيختار أقوى اللحظات (صوت + حركة)، وبيقسمها ريلات من غير ما لحظة تتكرر في ريلين.
كتابة الكلام (STT) شغالة بموديل whisper small افتراضيًا - أحسن للعربي.

## الإضافات الجديدة (v0.3)
```
python3 studio.py hook --text "نص القصة"        # هوك أول ٣ ثواني
python3 studio.py cliff                          # نهاية مشوّقة من المكتبة
python3 studio.py meta --text "نص القصة"         # عنوان + هاشتاجات + وصف جاهز
python3 studio.py story --seed 42                # قصة رعب قصيرة مولّدة
python3 studio.py series --script story.txt      # تقسيم لحلقات مرقمة
python3 studio.py voicefx --input vo.wav --preset deep    # صوت رعب: deep/whisper/demon
python3 studio.py thumbnail --input reel.mp4 --text "العنوان" --episode 1
```
وفي make: `--hook` يضيف هوك أوتوماتيك، `--bilingual` كابشن عربي + إنجليزي، `--voicefx deep` مؤثر على التعليق.

## مكتبة القوالب (v0.4): 120 قالب
`python3 -m zeus_studio.library` — 40 ستايل كابشن + 15 كارت + 32 هوك + 18 نهاية مشوّقة + 10 فورمات ريلز كاملة + 5 ثيمات غلاف.
فورمات جاهزة: `--format horror-karaoke|hormozi-ar|podcast-clip|motivation|quick-fact|storytime|news-break|gaming-hype|doc-cinematic|vaporwave-edit`
ثيمات الغلاف: `--theme classic|big|neon|gold|minimal`
تحقق كامل: `python3 verify.py` و `python3 verify.py --heavy`

## بوت تيليجرام (v0.5): @Zeus_ReelsBot
الاستوديو اتغلّف بوت تيليجرام عام: ابعتلهم موضوع، يرجعلك ريل جاهز.

```
export BOT_TOKEN="توكن البوت من @BotFather"   # سرّي - متتحطش في الكود أبدًا
python3 run_bot.py
```

الأوامر:
- `/start` و `/help` - ترحيب وشرح بالمصري
- `/story عمارة قديمة` أو أي رسالة نصية - يولّد قصة من الموضوع ويرندر ريل ويبعته فيديو + العنوان والهاشتاجات

إعدادات البيئة (كلها اختيارية):
- `BOT_TOKEN` (مطلوب) - توكن البوت
- `RENDER_PRESET` (افتراضي `ultrafast`) - سرعة الرندر للسيرفرات المجانية
- `RENDER_CRF` (افتراضي `26`) - جودة/حجم الفيديو
- `MAX_SCENES` (افتراضي `5`) - طول القصة
- `ZEUS_WORK` و `ZEUS_OUT` - مجلدات الشغل والمخرجات

البوت بيرندر ريل واحد في نفس الوقت لكل شات (طابور انتظار)، وبيعتذر لو مشغول. الريل بيطلع 1080x1920 أقل من 16 ميجا - جاهز للنشر على طول.
