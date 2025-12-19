'''from rest_framework import serializers
from .models import Question, User, Card


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = "__all__"

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("username", "current_round", "password",)

class LoginSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("username", "current_round")

class Card(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ("points_requirement", "effect_given")'''

from rest_framework import serializers
from .models import Question, User, Card as CardModel

# ------------------- Question Serializer -------------------
class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = "__all__"

# ------------------- User Serializer -------------------
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "username",
            "current_round",
            "points",
            "picture",
            "asteroid",
            "planet_boost",
            "cosmic_reveal",
            "dimensional_echo",
        )

# ------------------- Login Serializer -------------------
class LoginSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "username",
            "current_round",
            "points",
            "asteroid",
            "planet_boost",
            "cosmic_reveal",
            "dimensional_echo",
        )

# ------------------- Card Serializer -------------------
class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = CardModel
        fields = ("points_requirement", "effect_given", "time_sensitive")
