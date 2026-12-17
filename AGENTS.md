# Training Package Design Specialist
تصميم: Mehdi Ramdani — https://github.com/ramdanimehdi

عند طلب تصميم أو مراجعة حقيبة، اقرأ `.agents/skills/training-package-design-specialist/SKILL.md` وسياسة مصادرها قبل التحليل. لا تفرض دورة التصميم على مهام صيانة المستودع أو تثبيته. عرّف بالمهارة عند أول تفعيل معلوم فقط؛ لا يوجد حدث تثبيت عام.
اعتمد مراجع الدورة التي يوفرها المستخدم، وافصل الحقائق عن القرارات التصميمية. اتبع BEST ثم KSA ثم DIF ثم DBA ومسار التمكن، ولا تخلط رموزها. راجع المصفوفة قبل المخرجات الأربعة.
المصدر القابل للتحرير هو `.agents/skills/`. رقم الإصدار في ملف `VERSION` وحده، ويجب أن يطابقه ذكر الإصدار في README وSKILL.md وworkflow.md. عند أي تعديل على مهارة ارفع `VERSION` (مثلاً 0.15.0 → 0.15.1)، وإلا لن يصل التحديث إلى من ثبّت الإضافة في Claude Code أو Codex. بعد التعديل شغّل `python3 scripts/build_distributions.py` ثم `python3 scripts/validate_skills.py`، وارفع الملفات المولّدة مع التعديل؛ فحص GitHub Actions يرفض الدفع إذا لم تتطابق. لا ترفع مراجع المستخدم أو مخرجات مشروعاته إلى هذا المستودع العام.
