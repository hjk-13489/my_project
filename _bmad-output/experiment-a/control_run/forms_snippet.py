# ---------------------------------------------------------------------------
# 退款申请表单 —— 追加到 orders/forms.py
# ---------------------------------------------------------------------------
from django import forms

from .models import RefundRequest


class RefundApplyForm(forms.ModelForm):
    class Meta:
        model = RefundRequest
        fields = ["reason", "amount"]
        widgets = {
            "reason": forms.Textarea(
                attrs={"rows": 4, "placeholder": "请说明退款原因，方便卖家判断"}
            ),
        }

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0:
            raise forms.ValidationError("退款金额必须大于 0")
        return amount
