### Voiture autonome

#Un agent se place dans un environnement ou il apprend à suivre un chemin par defaut...
#Tout au long, on mettra des obstacles sur son chemin et il apprendra à les contourner pour arriver à la destination

#### Importation des libraries

import numpy as np
from random import random, randint
import matplotlib.pyplot as plt
import time

#### Importation du packet kivy
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.graphics import Color, Ellipse, Line
from kivy.config import Config
from kivy.properties import NumericProperty, ReferenceListProperty, ObjectProperty
from kivy.vector import Vector
from kivy.clock import Clock

#### Importation de dqn
from ai import Dqn

#si on ne veut pas que le clic droit mette un point rouge
Config.set('input', 'mouse', 'mouse,multitouch_on_demand')

# last_x and last_y, pour garder le dernier point en memoire quand on dessine le sable sur la carte
last_x = 0
last_y = 0
n_points = 0 # Nombre total des points du dernier dessin
length = 0 # longueur du dernier tracage

#notre reseau de neurone qui represente Q-function
brain = Dqn(5,3,0.9) # 5 sensors, 3 actions, gama = 0.9
action2rotation = [0,20,-20] # action = 0 => no rotation, action = 1 => rotate 20 degres, action = 2 => rotate -20 degres
last_reward = 0 # initialisation du dernier reward
scores = [] # mean score curve par rapport au temps

# Initialisation de map
first_update = True 
def init():
    global sand #un tableau avec des cellules que notre interface graphique a de pixels. Chaque cellule a un 1 s'il y a du sable, 0 sinon
    global goal_x # x-coordinate of the goal (la voiture doit aller)
    global goal_y # y-coordinate of the goal (ou la voiture doit aller)
    sand = np.zeros((longueur,largeur)) 
    goal_x = 20 #le but à atteindre est en haut à gauche de la carte(la x-coordinate est 20 et non 0 car la voiture reçoit une mauvaise récompense si elle touche le mur)
    goal_y = largeur - 20 # le but à atteindre est en haut à gauche de la carte (y-coordinate)
    first_update = False # pour initialiser la carte une seule fois
    
# Initialisation du dernier distance
last_distance = 0

## Creation de la classe car
class Car(Widget):

    angle = NumericProperty(0) #angle du car(angle entre l'axe x de la carte et l'axe de la voiture)
    rotation = NumericProperty(0) # initialisation de la dernière rotation de la voiture (après avoir joué l'action, la voiture fait une rotation de 0, 20 ou -20 degrés)
    velocity_x = NumericProperty(0) # initialisation x-coordinate du vecteur vitesse
    velocity_y = NumericProperty(0) # initialisation y-coordinate du vecteur vitesse
    velocity = ReferenceListProperty(velocity_x, velocity_y) # vecteur vitesse 
    sensor1_x = NumericProperty(0) # initialisation x-coordinate du premier capteur
    sensor1_y = NumericProperty(0) # initialisation y-coordinate du premier capteur
    sensor1 = ReferenceListProperty(sensor1_x, sensor1_y) # vecteur premier capteur
    sensor2_x = NumericProperty(0) # initialisation x-coordinate du deuxieme capteur (30 degré à gauche)
    sensor2_y = NumericProperty(0) # initialisation y-coordinate du deuxieme capteur (30 degré à gauche)
    sensor2 = ReferenceListProperty(sensor2_x, sensor2_y) # vecteur deuxieme capteur
    sensor3_x = NumericProperty(0) # initialisation x-coordinate du troisieme capteur (30 degré à droite)
    sensor3_y = NumericProperty(0) # initialisation y-coordinate du troisieme capteur (30 degré à droite)
    sensor3 = ReferenceListProperty(sensor3_x, sensor3_y) # vecteur troisieme capteur
    signal1 = NumericProperty(0) # initialisation du signal reçu par sensor 1
    signal2 = NumericProperty(0) # initialisation du signal reçu par sensor 2
    signal3 = NumericProperty(0) # initialisation du signal reçu par sensor 3

    def move(self, rotation):
        self.pos = Vector(*self.velocity) + self.pos # position de la voiture en fonction de sa dernière position et vitesse
        self.rotation = rotation # rotation du voiture
        self.angle = self.angle + self.rotation # mis à jour de l'angle
        self.sensor1 = Vector(30, 0).rotate(self.angle) + self.pos # position de sensor 1
        self.sensor2 = Vector(30, 0).rotate((self.angle+30)%360) + self.pos # position de sensor 2
        self.sensor3 = Vector(30, 0).rotate((self.angle-30)%360) + self.pos # position de sensor 3
        self.signal1 = int(np.sum(sand[int(self.sensor1_x)-10:int(self.sensor1_x)+10, int(self.sensor1_y)-10:int(self.sensor1_y)+10]))/400. # signal reçu par sensor 1 (densité de sable autour du sensor 1)
        self.signal2 = int(np.sum(sand[int(self.sensor2_x)-10:int(self.sensor2_x)+10, int(self.sensor2_y)-10:int(self.sensor2_y)+10]))/400. # signal reçu par sensor 2 (densité de sable autour du sensor 2)
        self.signal3 = int(np.sum(sand[int(self.sensor3_x)-10:int(self.sensor3_x)+10, int(self.sensor3_y)-10:int(self.sensor3_y)+10]))/400. # signal reçu par sensor 3 (densité de sable autour du sensor 3)
        if self.sensor1_x > longueur-10 or self.sensor1_x<10 or self.sensor1_y>largeur-10 or self.sensor1_y<10: # si le capteur 1 est hors carte (la voiture fait face à un bord de la carte)
            self.signal1 = 1. # sensor 1 détecte le sable plein
        if self.sensor2_x > longueur-10 or self.sensor2_x<10 or self.sensor2_y>largeur-10 or self.sensor2_y<10: # si le capteur 2 est hors carte (la voiture fait face à un bord de la carte)
            self.signal2 = 1. # sensor 2 détecte le sable plein
        if self.sensor3_x > longueur-10 or self.sensor3_x<10 or self.sensor3_y>largeur-10 or self.sensor3_y<10: # si le capteur 3 est hors carte (la voiture fait face à un bord de la carte)
            self.signal3 = 1. # sensor 3 détecte le sable plein
            
class Ball1(Widget): # sensor 1
    pass
class Ball2(Widget): # sensor 2 
    pass
class Ball3(Widget): # sensor 3 
    pass

## Creation classe game
class Game(Widget):

    car = ObjectProperty(None) # recuperer objet car du fichier kivy
    ball1 = ObjectProperty(None) # recuperer sensor 1 du fichier kivy
    ball2 = ObjectProperty(None) # recuperer sensor 2 du fichier kivy
    ball3 = ObjectProperty(None) # recuperer sensor 3 du fichier kivy

    def serve_car(self): # démarrer la voiture quand on lance l'application
        self.car.center = self.center # voiture commence au centre de la carte
        self.car.velocity = Vector(6, 0) #voiture commence à aller horizentalement à droite avec une vitesse 6

    def update(self, dt): # ce qui doit être mis à jour à chaque instant discret t lors de l'atteinte d'un nouvel état (obtention de nouveaux signaux des capteurs)

        global brain # en spécifiant les variables globales (cerveau du car)
        global last_reward # en spécifiant les variables globales (dernier reward)
        global scores # en spécifiant les variables globales (moyenne de reward)
        global last_distance # en spécifiant les variables globales (dernier distance entre car et but)
        global goal_x # en spécifiant les variables globales (x-coordinate du but)
        global goal_y # en spécifiant les variables globales (y-coordinate du but)
        global longueur # en spécifiant les variables globales (longueur de la carte)
        global largeur # en spécifiant les variables globales (largeur de la carte)

        longueur = self.width # longueur de la carte(bord horizental)
        largeur = self.height # largeur de la carte(bord vertical)
        if first_update: # initialiser la carte une seule fois
            init()

        xx = goal_x - self.car.x # difference de x-coordinates entre but et car
        yy = goal_y - self.car.y # difference de y-coordinates entre but et car
        orientation = Vector(*self.car.velocity).angle((xx,yy))/180. # direction de car en respectant le but(si la voiture se dirige parfaitement vers le but, alors orientation = 0)
        last_signal = [self.car.signal1, self.car.signal2, self.car.signal3, orientation, -orientation] # vector input composé des trois signaux reçus par les trois capteurs , + orientation,-orientation
        action = brain.update(last_reward, last_signal) # action du ai(objet brain of the dqn class)
        scores.append(brain.score()) # ajouter le score (moyenne de 100 derniers rewards à la fenêtre reward)
        rotation = action2rotation[action] # convertier l'action jouer (0, 1 or 2) en rotation angle (0°, 20° or -20°)
        self.car.move(rotation) # deplacer car selon le dernier angle de rotation
        distance = np.sqrt((self.car.x - goal_x)**2 + (self.car.y - goal_y)**2) # obtenir la nouvelle distance entre la voiture et le but juste après le déplacement de la voiture
        self.ball1.pos = self.car.sensor1 #position du sensor1 (ball1) juste après le déplacement de la voiture
        self.ball2.pos = self.car.sensor2 #position du sensor2 (ball2) juste après le déplacement de la voiture
        self.ball3.pos = self.car.sensor3 #position du sensor3 (ball3) juste après le déplacement de la voiture

        if sand[int(self.car.x),int(self.car.y)] > 0: # si le car est sur le territoire
            self.car.velocity = Vector(1, 0).rotate(self.car.angle) #il est ralenti (vitesse = 1)
            last_reward = -1 # reward = -1
        else: 
            self.car.velocity = Vector(6, 0).rotate(self.car.angle) # sinon en vitesse normal (speed = 6)
            last_reward = -0.2 #il obtient une mauvaise récompense (-0,2)
            if distance < last_distance: # s'il se rapproche du but
                last_reward = 0.1 # il obtient une récompense 0.1

        if self.car.x < 10: # si la voiture est dans le bord gauche du cadre
            self.car.x = 10 # il n'est pas ralenti
            last_reward = -1 # mais avec mauvais reward -1
        if self.car.x > self.width-10: # si la voiture est dans le bord droite du cadre
            self.car.x = self.width-10 # il n'est pas ralenti
            last_reward = -1 # mais avec mauvais reward -1
        if self.car.y < 10: # si la voiture est dans le bord inférieur du cadre
            self.car.y = 10 # il n'est pas ralenti
            last_reward = -1 # mais avec mauvais reward -1
        if self.car.y > self.height-10: # si la voiture est dans le bord supérieur du cadre
            self.car.y = self.height-10 # il n'est pas ralenti
            last_reward = -1 # mais avec mauvais reward -1

        if distance < 100: # quand car atteint le but
            goal_x = self.width - goal_x  #le but devient le coin inférieur droit de la carte (le centre-ville), et inversement (mise à jour de l'abscisse du but)
            goal_y = self.height - goal_y# le but devient le coin inférieur droit de la carte (le centre-ville), et inversement (mise à jour de l'ordonnée du but)

        # Mise à jour de la dernière distance de la voiture au but
        last_distance = distance
        
 ## Peinture pour interface graphique
 class MyPaintWidget(Widget):

    def on_touch_down(self, touch): # mettre sable quand on fait un clique droit
        global length,n_points,last_x,last_y
        with self.canvas:
            Color(0.8,0.7,0)
            d=10.
            touch.ud['line'] = Line(points = (touch.x, touch.y), width = 10)
            last_x = int(touch.x)
            last_y = int(touch.y)
            n_points = 0
            length = 0
            sand[int(touch.x),int(touch.y)] = 1

    def on_touch_move(self, touch): # mettre du sable quand on bouge la souris en appuyant à gauche
        global length,n_points,last_x,last_y
        if touch.button=='left':
            touch.ud['line'].points += [touch.x, touch.y]
            x = int(touch.x)
            y = int(touch.y)
            length += np.sqrt(max((x - last_x)**2 + (y - last_y)**2, 2))
            n_points += 1.
            density = n_points/(length)
            touch.ud['line'].width = int(20*density + 1)
            sand[int(touch.x) - 10 : int(touch.x) + 10, int(touch.y) - 10 : int(touch.y) + 10] = 1
            last_x = x
            last_y = y
            
### API et switches interface 
class CarApp(App):

    def build(self): # build app
        parent = Game()
        parent.serve_car()
        Clock.schedule_interval(parent.update, 1.0 / 60.0)
        self.painter = MyPaintWidget()
        clearbtn = Button(text='clear')
        savebtn = Button(text='save',pos=(parent.width,0))
        loadbtn = Button(text='load',pos=(2*parent.width,0))
        clearbtn.bind(on_release=self.clear_canvas)
        savebtn.bind(on_release=self.save)
        loadbtn.bind(on_release=self.load)
        parent.add_widget(self.painter)
        parent.add_widget(clearbtn)
        parent.add_widget(savebtn)
        parent.add_widget(loadbtn)
        return parent

    def clear_canvas(self, obj): # supprimer button
        global sand
        self.painter.canvas.clear()
        sand = np.zeros((longueur,largeur))

    def save(self, obj): # sauver button
        print("saving brain...")
        brain.save()
        plt.plot(scores)
        plt.show()

    def load(self, obj): # load button
        print("loading last saved brain...")
        brain.load()
        
# Run app
if __name__ == '__main__':
    CarApp().run()



