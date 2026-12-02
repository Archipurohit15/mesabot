from django.shortcuts import render

# Create your views here.
import json
import time
from collections import defaultdict, deque
import traceback
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import HttpResponse

def health(request):
    return HttpResponse("ok")

from mesabot import answer_query   # model aur index yahan ek baar load honge

# simple rate limit: ek IP se 10 sawaal / minute
HITS = defaultdict(deque)
LIMIT, WINDOW = 10, 60


def client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "")


def index(request):
    return render(request, "index.html")


@csrf_exempt
@require_POST
def chat(request):
    # 1. rate limit
    ip, now = client_ip(request), time.time()
    q = HITS[ip]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= LIMIT:
        return JsonResponse({"error": "Too many requests"}, status=429)
    q.append(now)

    # 2. input padho aur saaf karo
    try:
        data = json.loads(request.body)
    except ValueError:
        return JsonResponse({"error": "Bad JSON"}, status=400)

    message = str(data.get("message", "")).strip()[:500]
    if not message:
        return JsonResponse({"error": "Empty message"}, status=400)

    history = []
    for item in data.get("history", [])[-6:]:
        if isinstance(item, (list, tuple)) and len(item) == 2:
            history.append((str(item[0]), str(item[1])[:2000]))

    # 3. bot chalao
    
    try:
        reply, sources = answer_query(message, history)
    except Exception:
        traceback.print_exc()
        return JsonResponse({"error": "Server error"}, status=500)

    return JsonResponse({"reply": reply, "sources": sources})