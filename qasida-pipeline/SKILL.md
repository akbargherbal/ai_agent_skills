---
name: qasida-pipeline
description: Turn a classical Arabic poem into the full arabmaqamrock project package (verified_SLUG.py with complete tashkeel, baseline.md, manifest.json), from a full text, a partial text, or only a title/poet. Use this whenever the user gives a qasida, some of its verses, a poem .py file or its name and wants a song, manifest, منيفست, baseline, تقطيع ومقامات, رسم عثماني, or "حزمة المشروع", even if they mention only one of the three files. Not for building a manifest from ready-made style-and-lyrics text files.
---

# من القصيدة إلى حزمة arabmaqamrock

**Where commands run:** `<skill>` below means this skill's base directory — the directory containing this `SKILL.md` (OpenCode reports it when loading the skill; for a project install it is `.opencode/skills/qasida-pipeline/`, and for a global install `~/.config/opencode/skills/qasida-pipeline/`). Use that base directory for bundled scripts and reference files; save working files in the current project directory.

المخرج في `outputs/<slug>/`: ثلاثة ملفات `verified_<slug>.py` و`baseline.md` و`manifest.json`، ومعها `report.md` منفصل إن وُجد ما يستحق التنبيه. رُدّ بلغة المستخدم.

## قبل البدء
اقرأ `<skill>/references/workflow.md` كاملاً، فهو المرجع. `<skill>/references/Quick_Guide.md` ملخص أقدم، وعند التعارض يُعتمد `workflow.md`. وإذا خالفت تعليمات المستخدم في الجلسة قاعدة فيهما، فسمِّ القاعدة واسأل: أتُعدَّل المهارة أم تُطبَّق على هذه الجلسة فقط؟

مثال مرجعي للمنيفست: `<skill>/assets/manifest_template.json` للإعدادات ونص الـ style. وإن أرفق المستخدم منيفستاً أحدث فإعداداته هي المعتمدة. وإن أمكن، قارن الـ style بملف `docs/base-prompt.md` في https://github.com/akbargherbal/arabmaqamrock وضع النسخة الأحدث في `style_template` داخل الخطة.

## 1. النص (ابدأ بما هو موجود)
| ما أعطاه المستخدم | ما تفعله |
|---|---|
| نص كامل ويقول إنه محقق | انسخه كما هو. لا تغيّر حرفاً ولا حركة ولا تعد تحقيقه. |
| نص كامل صحيح ينقصه الرسم فقط | السكربت يطبّق الرسم في المنيفست. يبقى ملف `.py` كما أعطاه. |
| نص ناقص التشكيل | أكمل التشكيل، ولا تغيّر الحروف. سجّل كل ما شكّلته في `report.md`. |
| أجزاء من القصيدة | أبقِ أبياته كما هي وأكمل الباقي من المصادر، ووثّق أي الأبيات من أين. إن قال إن ما أرسله هو المطلوب فلا تضف شيئاً. |
| اسم القصيدة أو مطلعها فقط | ابحث في الويب (aldiwan.net وpoetsgate.com وغيرهما)، وقابل مصدرين على الأقل، واعتمد رواية واحدة وسمّها. |

المستخدم طلب لهذه المهارة أن يبحث الوكيل مباشرة عند غياب النص، وهذا يحلّ محل "اسأل أولاً" في الملفين. لا تكتب أبياتاً من الذاكرة: إن تعذّر البحث أو لم تجد النص فاطلبه منه.

احفظ النص بصيغة `poem_list = [("صدر", "عجز"), ...]`. الكلمة المدوّرة تُلحق كاملة بأحد الشطرين.

**التشكيل كامل.** لا يوجد "بديهي لا يحتاج إلى حركة". المستوى المطلوب هو مستوى مثال سبيل المجد: كل حرف يحمل حركته أو سكونه أو شدته، ما عدا حروف المد والشمسية المدغمة. راجع إعراب أواخر الكلمات ووزن البحر، فالسكربت يكشف الحرف العاري ولا يكشف الحركة الخاطئة.

## 2. الفحص
```bash
python3 <skill>/scripts/qasida.py scan --poem verified_<slug>.py
```
- `tashkeel_suspects`: في نص كتبته أنت أصلحها. في نص المستخدم لا تعدّل، بل اذكرها في التقرير.
- `conversions`: ما سيُطبَّق آلياً. راجعه، وأضف إلى `overrides` ما فاته من المدود المخفية.
- `rhyme_letters`: امتداد الهمزة المضمومة والمكسورة آلي. الهمزة المفتوحة لم تتقرر قاعدتها، فاسأل.

## 3. الخطة ثم baseline.md (وقفة إلزامية)
قسّم ووزّع المقامات حسب المرحلتين 1 و2 في `workflow.md`، ثم اكتب `plan.json`:
```json
{
 "slug": "sabeel_almajd",
 "poem_title": "قصيدة «سبيل المجد» — أبو العلاء المعري",
 "sections": [{
   "range": [35, 41], "title": "...", "maqam": "Nahawand",
   "mood": "philosophical, contemplative, poised",
   "blocks": [
     {"tag": "[Intro | single clean guitar | close-mic'd, plate reverb, short decay]", "verses": [35]},
     {"tag": "[Verse 1 | calm poised vocals | clean acoustic guitar and light bass]", "verses": [35, 36, 37]},
     {"tag": "[Chorus | soaring vocals | full orchestral build — Nahawand]", "verses": [40, 41]},
     {"tag": "[Outro | deep male vocals | clean electric guitar]", "verses": [41]}
   ]}],
 "overrides": {"7": {"عَمْرٍو": "عَمْرٍ"}},
 "cells": {"3": [3, 2, 3]},
 "notes": []
}
```
`overrides` و`cells` و`notes` اختيارية. `cells` هي خلايا العبارة (القاعدة 7a): عدد كلمات كل سطر، ولا تُستعمل إلا حسب شرطها.

```bash
python3 <skill>/scripts/qasida.py baseline --poem verified_<slug>.py --plan plan.json --out baseline.md
```
سلّم `verified_<slug>.py` و`baseline.md` (و`report.md` إن وُجد) ثم **توقف وانتظر الاعتماد الصريح**. لا تبنِ المنيفست قبله، ولو كانت القصيدة قصيرة.

## 4. المنيفست (بعد الاعتماد)
```bash
python3 <skill>/scripts/qasida.py build    --poem verified_<slug>.py --plan plan.json --out manifest.json
python3 <skill>/scripts/qasida.py validate --manifest manifest.json --poem verified_<slug>.py --plan plan.json
```
لا تكتب الكلمات العربية في JSON بيدك ولا تعدّل المنيفست بعد بنائه. عدّل `plan.json` وأعد البناء. أصلح كل `ERROR`، وأخبر المستخدم بكل `WARN`. ثم سلّم الملفات الثلاثة معاً.

## report.md
أنشئه فقط عند وجود ملاحظات. لكل ملاحظة: رقم البيت، وموضعها، والنص الحالي، والمقترح، والدليل (المصادر بروابطها أو القاعدة النحوية والوزن)، ودرجة ثقتك.

لا تذكر بيتاً على أنه مشكل قبل أن تبحث فيه: قابل مصدرين أو أكثر، وتحقق من الإعراب والوزن. الظن المجرد يرهق المستخدم بمراجعة ما هو صحيح. لا تطبّق أي مقترح على نصه دون موافقته.
