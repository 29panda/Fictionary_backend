'''from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.
class Question(models.Model):
    text = models.TextField()
    clue = models.TextField(default='', blank=True, null=True)
    clue_wait_time = models.IntegerField(default=5)
    round = models.IntegerField(primary_key=True)
    answer = models.CharField(max_length=100)
    media = models.FileField(upload_to="questions/", blank=True, null=True)
    points = models.IntegerField(default=10)


class User(AbstractUser):
    current_round = models.IntegerField(default=1)
    points = models.IntegerField(default=0)
    time = models.DateTimeField(auto_now_add=True)
    calc_wait_time_from = models.DateTimeField(blank=True, null=True)
    picture = models.URLField(verbose_name="Avatar of the user: ", default=None, null=True)

class Meta(models.Model):
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

class Card(models.Model):
    time_sensitive = models.BooleanField()
    points_requirement = models.IntegerField()
    effect_given = models.IntegerField()'''

from django.db import models
from django.contrib.auth.models import AbstractUser

# ------------------- Question -------------------
class Question(models.Model):
    text = models.TextField()
    clue = models.TextField(default='', blank=True, null=True)
    clue_wait_time = models.IntegerField(default=5)
    round = models.IntegerField(primary_key=True)
    answer = models.CharField(max_length=100)
    media = models.FileField(upload_to="questions/", blank=True, null=True)
    points = models.IntegerField(default=10)

# ------------------- User -------------------
class User(AbstractUser):
    current_round = models.IntegerField(default=1)
    points = models.IntegerField(default=0)
    time = models.DateTimeField(auto_now_add=True)
    calc_wait_time_from = models.DateTimeField(blank=True, null=True)
    picture = models.URLField(verbose_name="Avatar of the user: ", default=None, null=True)

    # ------------------- Power Cards -------------------
    asteroid = models.BooleanField(default=False)        # +10 points
    planet_boost = models.BooleanField(default=False)    # +20 points
    cosmic_reveal = models.BooleanField(default=False)   # random hint
    dimensional_echo = models.BooleanField(default=False) # country of origin

# ------------------- Meta -------------------
class Meta(models.Model):
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

# ------------------- Card -------------------
class Card(models.Model):
    time_sensitive = models.BooleanField(default=False)
    points_requirement = models.IntegerField(default=0)
    effect_given = models.IntegerField(default=0)
    CARD_TYPES = [
        ("ASTEROID", "Asteroid"),
        ("COSMIC_REVEAL", "Cosmic Reveal"),
        ("PLANET_BOOST", "Planet Boost"),
        ("DIMENSIONAL_ECHO", "Dimensional Echo"),
    ]

    
    
    type = models.CharField(max_length=50, choices=CARD_TYPES, default="ASTEROID")
    text = models.CharField(max_length=100, default="New Card")
    desc = models.TextField(blank=True, null=True) # Allows it to be empty
    index = models.IntegerField(default=0)
    
    coins = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.text} ({self.type})"
