"""كلاس أساسي لجميع التبويبات — يوفر الواجهة المشتركة (build, refresh)."""


class BaseTab:
    """كلاس أساسي لكل تبويب في واجهة التطبيق.
    
    يضمن أن لكل تبويب دالة build() لإنشاء الواجهة ودالة refresh() لتحديث البيانات.
    """

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب (Frame)."""
        self.app = app
        self.parent = parent

    def build(self):
        """إنشاء عناصر واجهة التبويب — يجب توفيرها في الكلاسات الوريثة."""
        raise NotImplementedError

    def refresh(self):
        """تحديث بيانات التبويب — يجب توفيرها في الكلاسات الوريثة."""
        raise NotImplementedError
