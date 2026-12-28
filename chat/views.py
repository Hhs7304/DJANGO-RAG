"""Page views."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from openai import OpenAIError

from . import llm, rag
from .forms import AskForm, UploadForm
from .models import Document, Message


def signup(request):
    """Create an account and log in."""
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "auth.html", {"form": form, "title": "Create account"})


@login_required
def home(request, document_id=None):
    """Show documents, saved history and the question box."""
    documents = Document.objects.filter(user=request.user).order_by("-created")
    document = get_object_or_404(documents, pk=document_id) if document_id else None
    ask_form = AskForm(request.POST or None)
    if document and request.method == "POST" and ask_form.is_valid():
        try:
            _save_answer(request.user, document, ask_form.cleaned_data)
            return redirect("document", document_id=document.pk)
        except OpenAIError as error:
            messages.error(request, f"The model request failed. Check .env. ({error})")
    return render(request, "chat.html", {
        "documents": documents, "document": document,
        "ask_form": ask_form, "upload_form": UploadForm()})


def _save_answer(user, document, options):
    """Run the RAG pipeline and store the result."""
    history = list(document.messages.order_by("-created")[:3])[::-1]
    query = llm.standalone_question(history, options["question"])
    adapter = None
    if options["adapter"]:
        rated = Message.objects.filter(document__user=user).exclude(feedback=0)
        adapter = rag.train_adapter(
            [(m.search_query, m.sources, m.feedback) for m in rated if m.sources])
    queries = llm.expand_query(query, options["expansion"])
    contexts = rag.retrieve(document.pk, queries, options, adapter)
    answer = llm.answer_question(query, contexts)
    used = [options["method"], options["expansion"]]
    used += [name for name in ("mmr", "rerank", "adapter") if options[name]]
    Message.objects.create(
        document=document, question=options["question"], search_query=query,
        answer=answer, sources=contexts, settings_used=", ".join(filter(None, used)),
        scores=llm.rag_triad(query, contexts, answer) if options["evaluate"] else {})


@login_required
@require_POST
def upload(request):
    """Save and index a new PDF."""
    form = UploadForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, "Choose a PDF smaller than 10 MB.")
        return redirect("home")
    pdf = form.cleaned_data["pdf"]
    document = Document.objects.create(user=request.user, name=pdf.name[:200])
    try:
        rag.index_pdf(document.pk, pdf)
    except Exception as error:  # pylint: disable=broad-exception-caught
        document.delete()
        messages.error(request, f"Could not read that PDF: {error}")
        return redirect("home")
    return redirect("document", document_id=document.pk)


@login_required
@require_POST
def feedback(request, message_id):
    """Record whether an answer was useful."""
    message = get_object_or_404(Message, pk=message_id, document__user=request.user)
    message.feedback = 1 if request.POST.get("rating") == "good" else -1
    message.save(update_fields=["feedback"])
    return redirect("document", document_id=message.document.pk)
