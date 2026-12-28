"""Input forms."""
from django import forms


class UploadForm(forms.Form):
    """PDF upload."""

    pdf = forms.FileField(label="PDF file")

    def clean_pdf(self):
        """Allow only PDFs up to 10 MB."""
        pdf = self.cleaned_data["pdf"]
        if not pdf.name.lower().endswith(".pdf") or pdf.size > 10 * 1024 * 1024:
            raise forms.ValidationError("Choose a PDF smaller than 10 MB.")
        return pdf


class AskForm(forms.Form):
    """A question plus retrieval options."""

    question = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), max_length=2000)
    method = forms.ChoiceField(label="Retrieval", choices=[
        ("basic", "Basic"), ("sentence", "Sentence window"), ("merge", "Auto-merging")])
    expansion = forms.ChoiceField(label="Query expansion", required=False, choices=[
        ("", "None"), ("guess", "Guessed answer"), ("multi", "More questions")])
    mmr = forms.BooleanField(label="MMR", required=False, initial=True)
    rerank = forms.BooleanField(label="Re-rank", required=False)
    adapter = forms.BooleanField(label="Use my feedback", required=False)
    evaluate = forms.BooleanField(label="Score answer", required=False)
