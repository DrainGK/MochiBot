# CLAUDE.md — MochiBot

## Stack
Python 3.10+, Pygame, OpenCV, MediaPipe, Pillow

## Commandes
python main.py       # lancer l'app
pytest               # tests (optionnel)

## Comportement automatique
Au démarrage :
1. Lire ce fichier
2. Lire TASKS.md
3. Trouver la première tâche non cochée [ ]
4. La réaliser complètement
5. Tester que ça tourne
6. Cocher [x] dans TASKS.md
7. Commit + push sur feature/phase-X
8. S'arrêter si ✋ PAUSE, sinon continuer

## Règles
- Pas de cloud, pas de speech recognition en V1
- Donner le fichier complet après chaque modification
- Une phase à la fois, ne pas anticiper les phases suivantes
- Les assets manquants ne doivent pas faire crasher l'app
- Une phase à la fois
- Donner le fichier complet après chaque modification
- Les assets manquants ne doivent pas faire crasher l'app
- Pas de cloud, pas de speech recognition en V1
- Toujours travailler sur feature/phase-X, jamais sur main

## Git
- Créer branche feature/phase-X avant de coder
- Commit uniquement si le code tourne sans erreur
- Message : "feat: phase X - description courte"
- Push après commit

## Checkpoints
Quand tu vois ✋ PAUSE dans TASKS.md :
1. Arrête-toi
2. Dis : "Phase X terminée — lance python main.py pour valider"
3. Attends mon OK avant de continuer