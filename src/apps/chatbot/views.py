from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json

from src.apps.chatbot.main import chatbot


@csrf_exempt
def chat_api(request):
    if request.method == "POST":
        data = json.loads(request.body.decode())
        user_message = data.get("message", "")
        chat_input = {"user_query": user_message}
        config = {"configurable": {"thread_id": "thread_1"}}
        response = chatbot.invoke(chat_input, config=config)
        reply = ""
        for msg in response["messages"]:
            if hasattr(msg, "content"):
                reply = msg.content
        return JsonResponse({"reply": reply})
    return JsonResponse({"error": "Invalid method"}, status=405)
