from django import forms


class EmployeeContactForm(forms.Form):
    """
    Contact form submitted by employees.
    Includes personal details, company information, and the message context.
    """

    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    company_name = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(required=True)
    subject = forms.ChoiceField(
        choices=[
            ("general", "General Inquiry"),
            ("support", "Support Request"),
            ("feedback", "Feedback"),
            ("billing", "Billing Issue"),
            ("other", "Other"),
        ],
        required=True,
    )
    message = forms.CharField(widget=forms.Textarea, required=True)


class CompanyContactForm(forms.Form):
    """
    Contact form submitted by company representatives.
    Used for support, billing, general inquiries, and feedback.
    """

    company_name = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(required=True)
    subject = forms.ChoiceField(
        choices=[
            ("general", "General Inquiry"),
            ("support", "Support Request"),
            ("feedback", "Feedback"),
            ("billing", "Billing Issue"),
            ("other", "Other"),
        ],
        required=True,
    )
    message = forms.CharField(widget=forms.Textarea, required=True)
