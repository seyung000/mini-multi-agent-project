from django.urls import path

from chatbot.views import chat, chat_ui, history


urlpatterns = [
    path("ui/", chat_ui, name="chat_ui"),
    path("chat/", chat, name="chat"),
    path("history/<str:session_id>/", history, name="history"),
]
