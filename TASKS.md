# MochiBot — Phases

## Phase 1 : visage Pygame
- [x] 1.1 fenêtre Pygame plein écran
- [x] 1.2 visage avec yeux et bouche
- [x] 1.3 clignement automatique
- [x] 1.4 contrôles clavier (1-7 expressions, Q quitter)
- [x] ✋ PAUSE — valider le rendu visuel

## Phase 2 : state machine
- [x] 2.1 créer robot_state.py
- [x] 2.2 transitions idle → greeting → game → qr
- [x] ✋ PAUSE — tester les transitions manuellement

## Phase 3 : webcam
- [x] 3.1 ouvrir webcam avec OpenCV
- [x] 3.2 détecter visage avec MediaPipe
- [x] 3.3 retourner position x/y entre 0.0 et 1.0
- [x] ✋ PAUSE — vérifier la détection sur ton visage

## Phase 4 : eye tracking
- [x] 4.1 connecter vision.py à face_renderer.py
- [x] 4.2 yeux suivent le visage détecté
- [x] 4.3 idle lent si pas de visage
- [ ] ✋ PAUSE — valider le feeling du suivi

## Phase 5 : audio
- [ ] 5.1 jouer fichiers WAV/MP3
- [ ] 5.2 pas de crash si fichier manquant
- [ ] ✋ PAUSE — tester les sons

## Phase 6 : jankenpon
- [ ] 6.1 choix R/S/P au clavier
- [ ] 6.2 robot choisit aléatoirement
- [ ] 6.3 afficher résultat + changer expression
- [ ] ✋ PAUSE — jouer 10 parties pour valider

## Phase 7 : QR code
- [ ] 7.1 afficher image assets/qr/company_qr.png
- [ ] 7.2 afficher texte japonais
- [ ] ✋ PAUSE — validation finale avant expo