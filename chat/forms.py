"""Input forms."""
from django import forms


class UploadForm(forms.Form):
    """Document upload (PDF or DOCX)."""

    pdf = forms.FileField(label="Document (PDF or DOCX)")

    def clean_pdf(self):
        """Allow only PDF or DOCX files up to 10 MB."""
        doc = self.cleaned_data["pdf"]
        if not doc.name.lower().endswith((".pdf", ".docx")) or doc.size > 10 * 1024 * 1024:
            raise forms.ValidationError("Choose a PDF or DOCX smaller than 10 MB.")
        return doc


class AskForm(forms.Form):
    """A question for the document."""

    question = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), max_length=2000)
