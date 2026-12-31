# chatbot/views.py
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import chat_with_tools


class ChatbotView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_message = request.data.get("message", "").strip()
        if not user_message:
            return Response({"error": "message is required"}, status=400)

        reply = chat_with_tools(user_message, request)
        return Response({"reply": reply})