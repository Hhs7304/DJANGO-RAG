"""Page views."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from google.genai.errors import ClientError, ServerError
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
            _save_answer(document, ask_form.cleaned_data)
            return redirect("document", document_id=document.pk)
        except ValueError as error:
            messages.error(request, str(error))
        except ClientError as error:
            if "API_KEY_INVALID" in str(error) or "API key not valid" in str(error):
                messages.error(request, "Failed to fetch API key.")
            else:
                messages.error(request, f"The model request failed. Check .env. ({error})")
        except ServerError:
            messages.error(request, "High traffic in the API right now. Please try again later.")
        except OpenAIError as error:
            messages.error(request, f"The model request failed. Check .env. ({error})")
    return render(request, "chat.html", {
        "documents": documents, "document": document,
        "ask_form": ask_form, "upload_form": UploadForm()})


def _save_answer(document, options):
    """Run the RAG pipeline and store the result."""
    history = list(document.messages.order_by("-created")[:3])[::-1]
    query = llm.standalone_question(history, options["question"])
    contexts = rag.retrieve(
        document.pk, [query], {"method": "basic", "mmr": False, "rerank": False}, None)
    answer = llm.answer_question(query, contexts)
    Message.objects.create(
        document=document, question=options["question"], search_query=query,
        answer=answer, sources=contexts, settings_used="basic", scores={})


@login_required
@require_POST
def upload(request):
    """Save and index a new PDF or DOCX."""
    form = UploadForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, "Choose a PDF or DOCX smaller than 10 MB.")
        return redirect("home")
    doc = form.cleaned_data["pdf"]
    document = Document.objects.create(user=request.user, name=doc.name[:200])
    try:
        rag.index_document(document.pk, doc)
    except Exception as error:  # pylint: disable=broad-exception-caught
        document.delete()
        messages.error(request, f"Could not read that document: {error}")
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
