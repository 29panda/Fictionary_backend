'''from datetime import timedelta
from django.db.models import Model
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from .serializers import *
from .models import User, Question, Meta
from rest_framework.decorators import permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import generics, status
from knox.models import AuthToken
from rest_framework.response import Response
from django.contrib.auth import authenticate
import re
import hashlib

# @permission_classes([ AllowAny ])
# def social_generate_token(request):
#     if request.user.is_authenticated:
#         response = redirect('/')
#         response.set_cookie('token', AuthToken.objects.create(request.user)[1], expires=timezone.now() + timedelta(days=3))
#         return response
#     return HttpResponse('Not authenticated', status=status.HTTP_401_UNAUTHORIZED)


@permission_classes([AllowAny])
class sociallogin_get_token(generics.GenericAPIView):
    def post(self, request, *args, **kwargs):
        data = dict(request.data)
        if (
            (data.get("email") and
             data.get("email_verified") and
             data.get("family_name") and
             data.get("given_name") and
             data.get("name") and
             data.get("picture"))
                is None):
            return HttpResponse('Not authenticated', status=status.HTTP_401_UNAUTHORIZED)
        else:
            try:
                user = User.objects.get(email=data.get("email"))
            except User.DoesNotExist:
                user = User.objects.create(email=data.get(
                    "email"), first_name=data["given_name"], last_name=data["family_name"], picture=data["picture"], username=hashlib.md5(data["email"].encode()).hexdigest())
            return Response({
                "success": True,
                "token": AuthToken.objects.create(user)[1]
            })


@permission_classes([AllowAny])
def check_game_live(request):
    meta = Meta.objects.filter()[0]
    now = timezone.now()
    if now > meta.start_time:
        if now < meta.end_time:
            return JsonResponse({
                'game_live': True,
                'date': meta.end_time
            })
        return JsonResponse({
            'time_up': True,
            'game_live': False,
            'date': meta.end_time
        })

    return JsonResponse({
        'game_live': False,
        'date': meta.start_time
    })


@permission_classes(
    [AllowAny]
)
def leaderboard(request):
    # try:
    leaderboard = list(User.objects.filter().order_by('-points', 'time'))

    # Tie breaker in case of same points
    # for i in range(len(leaderboard)):
    #     for j in range(i, len(leaderboard)):
    #         if leaderboard[i].points == leaderboard[j].points:
    #             if leaderboard[i].time > leaderboard[j].time:
    #                 leaderboard[i], leaderboard[j] = leaderboard[j], leaderboard[i]
    board = []
    for user in leaderboard:
        try:
            if user.first_name and user.last_name and user.picture:
                board.append({'username': user.username, 'name': user.first_name +
                              ' ' + user.last_name, 'points': user.points, "avatar": user.picture})
        except:
            continue

    return JsonResponse({
        'leaderboard': board
    })
    # except:
    #     return JsonResponse({
    #         'message': 'Server failed to process the request'
    #     }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@permission_classes(
    [
        AllowAny,
    ]
)
class register(generics.GenericAPIView):
    serializer_class = UserSerializer

    def post(self, request, *args, **kwargs):
        if (
            request.data.get("username") != ""
            and request.data.get("password") != ""
        ):
            try:
                user = User.objects.create_user(
                    username=request.data.get("username"),
                    password=request.data.get("password")
                )
            except:
                return Response("Username already used!!", status=status.HTTP_400_BAD_REQUEST)
            return Response(
                {
                    "token": AuthToken.objects.create(user)[1],
                    "status": 200,
                }
            )
        return Response(
            "Username and password are required fields", status=status.HTTP_400_BAD_REQUEST
        )


@permission_classes(
    [
        AllowAny,
    ]
)
class login(generics.GenericAPIView):
    serializer_class = LoginSerializer

    def post(self, request):
        user = authenticate(
            username=request.data.get("username"), password=request.data.get("password")
        )
        if user is not None:
            return Response(
                {
                    "user": LoginSerializer(
                        user, context=self.get_serializer_context()
                    ).data,
                    "token": AuthToken.objects.create(user)[1],
                    "status": 200,
                }
            )
        else:
            return Response(
                "Wrong Credentials! Please try again.", status=status.HTTP_403_FORBIDDEN
            )


@permission_classes(
    [IsAuthenticated]
)
class question(generics.GenericAPIView):
    def get(self, request):
        cround = request.user.current_round
        try:
            if cround > Question.objects.filter().count():
                return JsonResponse({
                    'gameOver': True,
                    'message': 'Game is over'
                })
            question = Question.objects.get(round=cround)
            try:
                media = question.media.url
            except ValueError:
                media = ''

            # To make sure that the wait_time is not reset everytime a
            # user fetches the question, for example when refreshing the page
            if request.user.calc_wait_time_from is None:
                request.user.calc_wait_time_from = timezone.now()
                request.user.save()

            return JsonResponse({
                'text': question.text,
                'round': question.round,
                'media': media
            })
        except Model.DoesNotExist:
            return JsonResponse({
                'message': 'Question not found'
            }, status=status.HTTP_404_NOT_FOUND)


@permission_classes(
    [IsAuthenticated]
)
class clue(generics.GenericAPIView):
    def get(self, request):
        cround = request.user.current_round
        try:
            question = Question.objects.get(round=cround)
        except Question.DoesNotExist:
            return JsonResponse({
                'message': 'Question not found',
                'success': False
            }, status=status.HTTP_404_NOT_FOUND)

        # Make sure that enough time has passed for the user
        diff = timezone.now() - request.user.calc_wait_time_from
        print(timezone.now(), request.user.calc_wait_time_from, diff)
        if question.clue_wait_time < 0:
            return JsonResponse({
                'not-available': True,
                'success': True
            })
        if diff > timedelta(minutes=question.clue_wait_time):
            return JsonResponse({
                'clue': question.clue,
                'success': True
            })
        else:
            return JsonResponse({
                'message': f'Wait for {question.clue_wait_time * 60 - diff.seconds} more second(s) to view your clue.',
                'timeleft': question.clue_wait_time * 60 - diff.seconds,
                'success': False
            })


@permission_classes(
    [IsAuthenticated]
)
class checkClueAvailability(generics.GenericAPIView):
    def get(self, request):
        cround = request.user.current_round
        try:
            question = Question.objects.get(round=cround)
        except Question.DoesNotExist:
            return JsonResponse({
                'message': 'Question not found',
                'success': False
            }, status=status.HTTP_404_NOT_FOUND)

        # Make sure that enough time has passed for the user
        diff = timezone.now() - request.user.calc_wait_time_from
        if question.clue_wait_time < 0:
            return JsonResponse({
                'not-available': True,
                'success': True
            })
        if diff > timedelta(minutes=question.clue_wait_time):
            return JsonResponse({
                'available': True,
                'success': True
            })
        else:
            return JsonResponse({
                'available': False,
                'timeleft': question.clue_wait_time * 60 - diff.seconds,
                'success': True
            })


@permission_classes(
    [IsAuthenticated]
)
class answer(generics.GenericAPIView):
    def post(self, request):
        cround = request.user.current_round

        if 'answer' not in request.data.keys():
            return JsonResponse({'message': 'Empty answer not accepted'}, status=status.HTTP_400_BAD_REQUEST)

        answer = request.data.get('answer').lower().strip()
        answer = re.sub(' +', ' ', answer)

        try:
            question = Question.objects.get(round=cround)
            if (len(question.answer.split(',')) > 1):
                if answer in question.answer.split(','):
                    # Increment points
                    request.user.current_round = cround + 1
                    request.user.points += question.points
                    request.user.time = timezone.now()
                    request.user.calc_wait_time_from = None

                    request.user.save()
                    return JsonResponse({
                        'success': True
                    })
            if question.answer == answer:

                # Increment points
                request.user.current_round = cround + 1
                request.user.points += question.points
                request.user.time = timezone.now()
                request.user.calc_wait_time_from = None

                request.user.save()
                return JsonResponse({
                    'success': True
                })

            return JsonResponse({
                'success': False
            })
        except Model.DoesNotExist:
            return JsonResponse({
                'message': 'Question not found'
            }, status=status.HTTP_404_NOT_FOUND)'''

from datetime import timedelta
import re
import hashlib
import random

from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from rest_framework.decorators import permission_classes,api_view
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import generics, status
from rest_framework.response import Response

from knox.models import AuthToken
from django.contrib.auth import authenticate

from .models import User, Question, Meta, Card
from .serializers import UserSerializer, LoginSerializer


'''
# ------------------- SOCIAL LOGIN -------------------
@permission_classes([AllowAny])
class sociallogin_get_token(generics.GenericAPIView):
    def post(self, request, *args, **kwargs):
        data = dict(request.data)
        required_fields = ["email", "email_verified", "family_name", "given_name", "name", "picture"]

        if not all(data.get(f) for f in required_fields):
            return HttpResponse("Not authenticated", status=401)

        try:
            user = User.objects.get(email=data.get("email"))
        except User.DoesNotExist:
            user = User.objects.create(
                email=data.get("email"),
                first_name=data["given_name"],
                last_name=data["family_name"],
                picture=data["picture"],
                username=hashlib.md5(data["email"].encode()).hexdigest()
            )

        return Response({
            "success": True,
            "token": AuthToken.objects.create(user)[1]
        })
'''
# ------------------- SOCIAL LOGIN -------------------
@permission_classes([AllowAny])
class sociallogin_get_token(generics.GenericAPIView):
    def post(self, request, *args, **kwargs):
        # DRF request.data is better than dict(request.data) for validation
        data = request.data
        
        # Only strictly require the email
        email = data.get("email")

        if not email:
            return HttpResponse("Email is required", status=401)

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # Use .get() with a default value "" so it doesn't fail if fields are missing
            user = User.objects.create(
                email=email,
                first_name=data.get("given_name", ""),
                last_name=data.get("family_name", ""),
                picture=data.get("picture", ""),
                username=hashlib.md5(email.encode()).hexdigest()
            )

        # Create the token using Knox
        token = AuthToken.objects.create(user)[1]
        
        return Response({
            "success": True,
            "token": token
        })

# ------------------- GAME LIVE -------------------
@permission_classes([AllowAny])
def check_game_live(request):
    meta = Meta.objects.first()
    print('xyz')
    if not meta:
        return JsonResponse({"live": True})
    

    now = timezone.now()
    return JsonResponse({"live": meta.start_time <= now <= meta.end_time})


# ------------------- LEADERBOARD -------------------
@permission_classes([AllowAny])
def leaderboard(request):
    users = User.objects.all().order_by("-points", "time")
    board = []

    for u in users:
        if u.first_name and u.last_name:
            board.append({
                "username": u.username,
                "name": f"{u.first_name} {u.last_name}",
                "points": u.points,
                "avatar": u.picture
            })

    return JsonResponse({"leaderboard": board})


# ------------------- REGISTER -------------------
@permission_classes([AllowAny])
class register(generics.GenericAPIView):
    serializer_class = UserSerializer

    def post(self, request):
        if not request.data.get("username") or not request.data.get("password"):
            return Response("Username and password required", status=400)

        try:
            user = User.objects.create_user(
                username=request.data.get("username"),
                password=request.data.get("password")
            )
        except:
            return Response("Username already used", status=400)

        return Response({
            "token": AuthToken.objects.create(user)[1],
            "status": 200
        })


# ------------------- LOGIN -------------------
@permission_classes([AllowAny])
class login(generics.GenericAPIView):
    serializer_class = LoginSerializer

    def post(self, request):
        user = authenticate(
            username=request.data.get("username"),
            password=request.data.get("password")
        )

        if not user:
            return Response("Wrong credentials", status=403)

        return Response({
            "user": LoginSerializer(user).data,
            "token": AuthToken.objects.create(user)[1],
            "status": 200
        })


# ------------------- QUESTION -------------------
@permission_classes([IsAuthenticated])
class question(generics.GenericAPIView):
    def get(self, request):
        cround = request.user.current_round

        if cround > Question.objects.count():
            return JsonResponse({"gameOver": True})

        q = Question.objects.get(round=cround)

        if request.user.calc_wait_time_from is None:
            request.user.calc_wait_time_from = timezone.now()
            request.user.save()

        return JsonResponse({
            "text": q.text,
            "round": q.round,
            "media": q.media.url if q.media else ""
        })


# ------------------- CLUE -------------------
@permission_classes([IsAuthenticated])
class clue(generics.GenericAPIView):
    def get(self, request):
        q = Question.objects.get(round=request.user.current_round)
        diff = timezone.now() - request.user.calc_wait_time_from

        if diff > timedelta(minutes=q.clue_wait_time):
            return JsonResponse({"clue": q.clue, "success": True})

        return JsonResponse({
            "success": False,
            "timeleft": q.clue_wait_time * 60 - diff.seconds
        })


# ------------------- ANSWER -------------------
@permission_classes([IsAuthenticated])
class answer(generics.GenericAPIView):
    def post(self, request):
        user = request.user
        q = Question.objects.get(round=user.current_round)

        ans = re.sub(" +", " ", request.data.get("answer", "").lower().strip())
        if ans not in q.answer.split(","):
            return JsonResponse({"success": False})

        user.current_round += 1
        user.points += q.points
        user.time = timezone.now()
        user.calc_wait_time_from = None

        user.asteroid = False
        user.planet_boost = False
        user.cosmic_reveal = False
        user.dimensional_echo = False

        user.save()
        return JsonResponse({"success": True})

'''
# ------------------- POWER CARD USE -------------------
@permission_classes([IsAuthenticated])
class use_power_card(generics.GenericAPIView):
    def post(self, request):
        card = request.data.get("card")
        user = request.user

        if card not in ["asteroid", "planet_boost", "cosmic_reveal", "dimensional_echo"]:
            return JsonResponse({"success": False})

        if getattr(user, card):
            return JsonResponse({"success": False, "used": True})

        response = {"success": True}

        if card == "asteroid":
            user.points += 10
        elif card == "planet_boost":
            user.points += 20
        elif card == "cosmic_reveal":
            q = Question.objects.get(round=user.current_round)
            response["hint"] = random.choice(q.answer.split(","))[:3] + "..."
        elif card == "dimensional_echo":
            response["country"] = "India"

        setattr(user, card, True)
        user.save()
        return JsonResponse(response)


# ------------------- POWER SHOP -------------------
@require_GET
@permission_classes([IsAuthenticated])
def get_cards(request):
    cards = Card.objects.all()
    data = []

    for i, c in enumerate(cards):
        data.append({
            "index": c.index,
            "type": c.type,
            "text": c.text,
            "desc": c.desc,
            "coins": c.coins,
            "aval_cards": "1111"
        })

    return JsonResponse({"cards": data})


@require_GET
@permission_classes([IsAuthenticated])
def get_user_coins(request):
    return JsonResponse({"coins": request.user.points})

...@api_view(['GET'])
#@permission_classes([IsAuthenticated])
def get_user_coins(request):
    user_points = getattr(request.user, 'points', 0)
    return JsonResponse({"coins": user_points})...


@require_POST
@permission_classes([IsAuthenticated])
def change_card_status(request):
    return JsonResponse({"success": True})'''
# ------------------- POWER CARD USE -------------------
@permission_classes([IsAuthenticated])
class use_power_card(generics.GenericAPIView):
    def post(self, request):
        card = request.data.get("card")
        user = request.user
        if not card:
            return JsonResponse({"success": False, "error": "Card type missing"})

        card_type = card.upper()

        try:
            card_obj = Card.objects.get(type=card_type, is_active=True)
        except Card.DoesNotExist:
            return JsonResponse({"success": False, "error": "Invalid card"})

        user_flag = card_type.lower()
        if hasattr(user, user_flag) and getattr(user, user_flag):
            return JsonResponse({"success": False, "used": True})

        if user.points < card_obj.points_requirement:
            return JsonResponse({"success": False, "error": "Not enough points"})

        if user.points < card_obj.coins:
            return JsonResponse({"success": False, "error": "Not enough coins"})

        response = {"success": True}

        if card_obj.type in ["ASTEROID", "PLANET_BOOST"]:
            user.points += card_obj.effect_given

        elif card_obj.type == "COSMIC_REVEAL":
            q = Question.objects.get(round=user.current_round)
            response["hint"] = random.choice(q.answer.split(","))[:3] + "..."

        elif card_obj.type == "DIMENSIONAL_ECHO":
            response["country"] = "India"

        user.points -= card_obj.coins

        if hasattr(user, user_flag):
            setattr(user, user_flag, True)

        user.save()
        return JsonResponse(response)

# ------------------- POWER SHOP -------------------

@api_view(['GET'])
@permission_classes([AllowAny]) # Changed from IsAuthenticated to remove login requirement
def get_cards(request):
    cards = Card.objects.all()
    data = []

    for c in cards:
        # We use the exact attribute names from your models.py
        data.append({
            "index": c.index,       #
            "type": c.type,         # Fixed from c.name
            "text": c.text,         # Fixed from c.display_name
            "desc": c.desc,         # Fixed from c.description
            "coins": c.coins,       # Fixed from c.points_requirement
            "aval_cards": "1111"
        })

    return JsonResponse({"cards": data})


@api_view(['GET'])
@permission_classes([AllowAny]) # Allows anyone to see coin status (usually 0 if not logged in)
def get_user_coins(request):
    # If a user is logged in, show their points; otherwise, show 0
    if request.user.is_authenticated:
        user_points = getattr(request.user, 'points', 0) or 0
    else:
        user_points = 0
    
    return JsonResponse({"coins": user_points})


@api_view(['POST'])
@permission_classes([AllowAny])
def change_card_status(request):
    return JsonResponse({"success": True})


# ------------------- CLUE AVAILABILITY -------------------
@permission_classes([IsAuthenticated])
class checkClueAvailability(generics.GenericAPIView):
    def get(self, request):
        q = Question.objects.get(round=request.user.current_round)
        diff = timezone.now() - request.user.calc_wait_time_from

        return JsonResponse({
            "available": diff > timedelta(minutes=q.clue_wait_time)
        })


