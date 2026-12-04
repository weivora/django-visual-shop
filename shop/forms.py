from django import forms


class CheckoutForm(forms.Form):
    token = forms.UUIDField(widget=forms.HiddenInput)
    customer_name = forms.CharField(label="收件人", max_length=50, initial="演示用户")
    address = forms.CharField(label="配送地址", max_length=180, initial="演示地址")
