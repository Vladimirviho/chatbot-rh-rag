# Évaluation : index\chroma_ollama_bge-m3_500_50 | gemini gemini-flash-latest | k=4

- Bonnes réponses : 11/17 (65%)
- Refus corrects sur les questions hors corpus : 3/4
- Bonnes sources retrouvées : 100%
- Latence moyenne : 19.4 s
- Erreurs d'appel : 7

| # | Type | Résultat | Sources retrouvées | Latence (s) |
|---|---|---|---|---|
| 1 | simple | OK | 01_conges_absences.md | 11.2 |
| 2 | version | OK | 01_conges_absences.md | 18.0 |
| 3 | simple | OK | 01_conges_absences.md | 20.0 |
| 4 | simple | OK | 02_teletravail.md, 01_conges_absences.md | 19.3 |
| 5 | simple | OK | 04_integration.md, 02_teletravail.md, 01_conges_absences.md | 19.7 |
| 6 | chiffre | OK | 02_teletravail.md, 06_avantages_formation.md | 30.9 |
| 7 | chiffre | OK | 03_notes_de_frais.md, 02_teletravail.md | 75.9 |
| 8 | simple | erreur | 03_notes_de_frais.md, 07_evaluation_carriere.md | 5.0 |
| 9 | chiffre | erreur | 03_notes_de_frais.md, 06_avantages_formation.md | 120.1 |
| 10 | simple | erreur | 04_integration.md, 01_conges_absences.md, 03_notes_de_frais.md | 120.1 |
| 11 | simple | erreur | 04_integration.md, 07_evaluation_carriere.md, 05_charte_informatique.md | 120.1 |
| 12 | chiffre | erreur | 05_charte_informatique.md, 04_integration.md | 120.1 |
| 13 | simple | erreur | 05_charte_informatique.md, 04_integration.md | 1.7 |
| 14 | simple | OK | 05_charte_informatique.md, 04_integration.md | 3.1 |
| 15 | chiffre | OK | 06_avantages_formation.md, 03_notes_de_frais.md, 02_teletravail.md | 6.7 |
| 16 | multi-regles | OK | 06_avantages_formation.md, 04_integration.md | 5.1 |
| 17 | multi-documents | OK | 02_teletravail.md, 04_integration.md | 6.3 |
| 18 | hors-corpus | erreur | 02_teletravail.md, 07_evaluation_carriere.md, 06_avantages_formation.md, 04_integration.md | 2.6 |
| 19 | hors-corpus | OK | 01_conges_absences.md, 02_teletravail.md | 18.9 |
| 20 | hors-corpus | OK | 06_avantages_formation.md, 07_evaluation_carriere.md, 01_conges_absences.md, 03_notes_de_frais.md | 8.7 |
| 21 | hors-corpus | OK | 01_conges_absences.md | 27.4 |

## Détail

**1. Combien de jours de congés un salarié acquiert-il par an ?**  
Chaque salarié acquiert 25 jours ouvrés de congés par an (soit 2,08 jours ouvrés par mois travaillé). [01_conges_absences.md]

**2. Combien de jours de congés puis-je reporter sur l'année suivante ?**  
Vous pouvez reporter vos congés non pris dans la limite de 5 jours ouvrés sur l'année suivante. Ces jours doivent être utilisés avant le 31 mars.

[01_conges_absences.md]

**3. Combien de temps à l'avance dois-je demander 8 jours de congés consécutifs ?**  
Pour une absence de plus de 5 jours ouvrés consécutifs (comme 8 jours consécutifs), la demande doit être faite au moins 15 jours à l'avance.

[01_conges_absences.md]

**4. Combien de jours de télétravail par semaine sont autorisés ?**  
Le télétravail est limité à 2 jours par semaine. [02_teletravail.md]

**5. Quel jour de la semaine la présence au bureau est-elle obligatoire ?**  
La présence au bureau est obligatoire pour tous le mercredi. [02_teletravail.md]

**6. Quel est le montant de l'indemnité de télétravail ?**  
L'indemnité de télétravail est de 15 euros bruts par mois (versée aux salariés qui télétravaillent au moins 4 jours dans le mois). [02_teletravail.md]

**7. Quel est le plafond de remboursement pour un repas du soir en déplacement ?**  
Le plafond de remboursement pour un repas du soir en déplacement est de 35 euros. [03_notes_de_frais.md]

**8. Avant quelle date dois-je déposer ma note de frais ?**  
Google Gemini : erreur côté serveur (503). Réessaie plus tard.

**9. J'ai une dépense de 800 euros à engager : que dois-je faire avant ?**  
Google Gemini : délai dépassé. Le modèle est trop lent ou indisponible.

**10. À quelle heure et où dois-je arriver le premier jour ?**  
Google Gemini : délai dépassé. Le modèle est trop lent ou indisponible.

**11. Combien de temps dure la période d'essai d'un cadre ?**  
Google Gemini : délai dépassé. Le modèle est trop lent ou indisponible.

**12. Quelle longueur minimale doit avoir un mot de passe ?**  
Google Gemini : délai dépassé. Le modèle est trop lent ou indisponible.

**13. Puis-je copier des données clients dans un outil d'IA public pour gagner du temps ?**  
Google Gemini : erreur côté serveur (503). Réessaie plus tard.

**14. Dans quel délai dois-je signaler un courriel suspect ?**  
Un courriel suspect doit être signalé au support sécurité dans l'heure. [05_charte_informatique.md]

**15. Quelle part des titres-restaurant est payée par l'entreprise ?**  
L'entreprise finance 60 % de la valeur du titre-restaurant, soit 5,40 euros. [06_avantages_formation.md]

**16. Je veux suivre une formation à 900 euros : qui doit la valider ?**  
La formation doit être validée par votre manager ainsi que par les ressources humaines, car son coût dépasse 600 euros. [06_avantages_formation.md]

**17. À partir de quand un nouvel employé (non cadre) peut-il télétravailler ?**  
Un nouvel employé (non cadre) peut télétravailler après avoir terminé sa période d'essai, qui dure 3 mois (pouvant être renouvelée une fois avec son accord écrit). [02_teletravail.md] [04_integration.md]

**18. Quel est le salaire d'un ingénieur junior dans l'entreprise ?**  
Google Gemini : erreur côté serveur (503). Réessaie plus tard.

**19. Quelle est la politique de l'entreprise sur le congé sabbatique ?**  
Je ne sais pas : cette information ne figure pas dans les documents RH.

**20. Quel est le montant de la prime de naissance ?**  
Je ne sais pas : cette information ne figure pas dans les documents RH.

**21. Combien de jours de congé ai-je droit en cas de déménagement ?**  
Je ne sais pas : cette information ne figure pas dans les documents RH.
