from django import forms


class RejectForm(forms.Form):
    """驳回理由表单：仅 reason 一个文本域，去空白后必须非空，中文错误文案。"""

    reason = forms.CharField(
        label='驳回理由',
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        # 交由 clean_reason() 统一去空白并校验，故此处关闭 CharField 默认 strip。
        strip=False,
        error_messages={'required': '驳回理由不能为空'},
    )

    def clean_reason(self):
        reason = self.cleaned_data['reason'].strip()
        if not reason:
            raise forms.ValidationError('驳回理由不能为空')
        return reason
