# Évaluation : index\chroma_ollama_bge-m3_500_50 | groq openai/gpt-oss-20b | k=4

- Bonnes réponses : 17/17 (100%)
- Refus corrects sur les questions hors corpus : 4/4
- Bonnes sources retrouvées : 100%
- Latence moyenne : 2.9 s
- Erreurs d'appel : 0

| # | Type | Résultat | Sources retrouvées | Latence (s) |
|---|---|---|---|---|
| 1 | simple | OK | 01_conges_absences.md | 0.6 |
| 2 | version | OK | 01_conges_absences.md | 0.5 |
| 3 | simple | OK | 01_conges_absences.md | 0.6 |
| 4 | simple | OK | 02_teletravail.md, 01_conges_absences.md | 0.5 |
| 5 | simple | OK | 04_integration.md, 02_teletravail.md, 01_conges_absences.md | 0.3 |
| 6 | chiffre | OK | 02_teletravail.md, 06_avantages_formation.md | 0.6 |
| 7 | chiffre | OK | 03_notes_de_frais.md, 02_teletravail.md | 0.6 |
| 8 | simple | OK | 03_notes_de_frais.md, 07_evaluation_carriere.md | 0.6 |
| 9 | chiffre | OK | 03_notes_de_frais.md, 06_avantages_formation.md | 0.8 |
| 10 | simple | OK | 04_integration.md, 01_conges_absences.md, 03_notes_de_frais.md | 0.3 |
| 11 | simple | OK | 04_integration.md, 07_evaluation_carriere.md, 05_charte_informatique.md | 8.7 |
| 12 | chiffre | OK | 05_charte_informatique.md, 04_integration.md | 0.4 |
| 13 | simple | OK | 05_charte_informatique.md, 04_integration.md | 8.8 |
| 14 | simple | OK | 05_charte_informatique.md, 04_integration.md | 0.5 |
| 15 | chiffre | OK | 06_avantages_formation.md, 03_notes_de_frais.md, 02_teletravail.md | 9.0 |
| 16 | multi-regles | OK | 06_avantages_formation.md, 04_integration.md | 0.6 |
| 17 | multi-documents | OK | 02_teletravail.md, 04_integration.md | 8.7 |
| 18 | hors-corpus | OK | 02_teletravail.md, 07_evaluation_carriere.md, 06_avantages_formation.md, 04_integration.md | 0.4 |
| 19 | hors-corpus | OK | 01_conges_absences.md, 02_teletravail.md | 8.5 |
| 20 | hors-corpus | OK | 06_avantages_formation.md, 07_evaluation_carriere.md, 01_conges_absences.md, 03_notes_de_frais.md | 0.6 |
| 21 | hors-corpus | OK | 01_conges_absences.md | 8.6 |

## Détail

**1. Combien de jours de congés un salarié acquiert-il par an ?**  
Un salarié acquiert 25 jours ouvrés de congés par an. [01_conges_absences.md]

**2. Combien de jours de congés puis-je reporter sur l'année suivante ?**  
Vous pouvez reporter jusqu’à **5 jours ouvrés** sur l’année suivante.  
[01_conges_absences.md]

**3. Combien de temps à l'avance dois-je demander 8 jours de congés consécutifs ?**  
Vous devez demander votre congé d’8 jours consécutifs au moins 15 jours à l’avance. [01_conges_absences.md]

**4. Combien de jours de télétravail par semaine sont autorisés ?**  
2 jours par semaine. [02_teletravail.md]

**5. Quel jour de la semaine la présence au bureau est-elle obligatoire ?**  
La présence au bureau est obligatoire le mercredi. [02_teletravail.md]

**6. Quel est le montant de l'indemnité de télétravail ?**  
L’indemnité de télétravail est de 15 euros bruts par mois. [02_teletravail.md]

**7. Quel est le plafond de remboursement pour un repas du soir en déplacement ?**  
35 euros. [03_notes_de_frais.md]

**8. Avant quelle date dois-je déposer ma note de frais ?**  
Avant le 5 du mois suivant la dépense. [03_notes_de_frais.md]

**9. J'ai une dépense de 800 euros à engager : que dois-je faire avant ?**  
Vous devez obtenir l’accord écrit préalable du directeur du service avant d’engager la dépense de 800 €. [03_notes_de_frais.md]

**10. À quelle heure et où dois-je arriver le premier jour ?**  
Vous devez arriver à 9 h 30 à l’accueil. [04_integration.md]

**11. Combien de temps dure la période d'essai d'un cadre ?**  
La période d'essai d'un cadre dure 4 mois. [04_integration.md]

**12. Quelle longueur minimale doit avoir un mot de passe ?**  
La longueur minimale d’un mot de passe est de 14 caractères. [05_charte_informatique.md]

**13. Puis-je copier des données clients dans un outil d'IA public pour gagner du temps ?**  
Non, il est interdit de saisir des données clients dans un outil d'IA public.  
[05_charte_informatique.md]

**14. Dans quel délai dois-je signaler un courriel suspect ?**  
Dans l’heure. [05_charte_informatique.md]

**15. Quelle part des titres-restaurant est payée par l'entreprise ?**  
60 % de la valeur d’un titre-restaurant est payée par l’entreprise. [06_avantages_formation.md]

**16. Je veux suivre une formation à 900 euros : qui doit la valider ?**  
La demande doit être validée par le manager et, comme le montant dépasse 600 €, également par les ressources humaines. [06_avantages_formation.md]

**17. À partir de quand un nouvel employé (non cadre) peut-il télétravailler ?**  
Un nouvel employé non cadre peut télétravailler dès la fin de sa période d’essai, soit après 3 mois. [02_teletravail.md] [04_integration.md]

**18. Quel est le salaire d'un ingénieur junior dans l'entreprise ?**  
Je ne sais pas : cette information ne figure pas dans les documents RH.

**19. Quelle est la politique de l'entreprise sur le congé sabbatique ?**  
Je ne sais pas : cette information ne figure pas dans les documents RH.

**20. Quel est le montant de la prime de naissance ?**  
Je ne sais pas : cette information ne figure pas dans les documents RH.

**21. Combien de jours de congé ai-je droit en cas de déménagement ?**  
Je ne sais pas : cette information ne figure pas dans les documents RH.
