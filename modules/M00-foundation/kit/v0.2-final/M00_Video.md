# Storyboard vidéo — M00

Format 16:9, narration FR, 28 slides, cible 29:56 pauses et échanges inclus. Aucun écran Azure simulé. Les exemples sont fictifs.



## 01 — Building Autonomic Applications (00:00–01:00)

**Visuel :** Comprendre • gouverner • transformer

**Narration :** M00 pose les fondations conceptuelles. Aucun déploiement n’est nécessaire. Nous allons distinguer les capacités d’une application, les responsabilités de ses agents et les limites imposées par l’organisation.

**Développement :** Le module introductif présente un modèle original Planete IT, distinct des produits Microsoft. Le parcours technique commence au M01.



## 02 — Le run reste réactif (01:00–02:00)

**Visuel :** Signaux dispersés • diagnostic manuel • interventions répétées

**Narration :** Une alerte CPU ne dit pas si un client peut commander. Les équipes rapprochent souvent plusieurs outils avant de comprendre un incident. L’objectif est de réduire cette reconstruction manuelle du contexte, sans supprimer la responsabilité humaine.

**Développement :** Contoso : une commande échoue. Le support voit une réclamation ; le SRE voit un pic de latence ; le métier voit une baisse des ventes. Qui rapproche les trois observations ?



## 03 — Observer ne suffit pas (02:00–03:00)

**Visuel :** Mesurer • corréler • comprendre

**Narration :** Une métrique est une observation, pas une explication. Une trace relie les appels, un événement métier renseigne sur le résultat. Leur corrélation produit des hypothèses qu’il faut encore vérifier.

**Développement :** Mesurer la latence du paiement, suivre les appels dans les traces et rapprocher les événements de commande. Une corrélation n'est pas une preuve de cause.



## 04 — Le coût de la répétition (03:00–04:00)

**Visuel :** Incident • intervention • récidive

**Narration :** Une correction ponctuelle peut restaurer le service sans supprimer la cause. Mesurer les récidives et le temps humain consacré aux mêmes gestes permet de sélectionner les premiers candidats à l’automatisation.

**Développement :** Un redémarrage peut rétablir un service sans corriger son défaut. La boucle longue recherche la cause et ajoute un test de non-régression.



## 05 — Changer de paradigme (04:00–05:00)

**Visuel :** Du tableau de bord à la boucle de contrôle

**Narration :** Le système doit pouvoir produire une représentation de son état, proposer une réponse, puis vérifier son effet. L’autonomie n’est pas une permission générale : elle est une capacité située dans un périmètre défini.

**Développement :** Une boucle complète collecte les signaux, analyse, planifie, agit sous contrôle, vérifie et enrichit sa connaissance.



## 06 — Qu’est-ce qu’une application autonomique ? (05:00–06:00)

**Visuel :** Perception • décision • action vérifiée

**Narration :** Une application autonomique adapte certaines opérations à son contexte. Les capacités peuvent être portées par des services externes plutôt que par le code métier. L’autonomie est graduelle et doit rester observable.

**Développement :** Une capacité d'autonomie est une délégation précise. Elle peut être externe à l'application et ne concerne que les opérations autorisées.



## 07 — Self-Aware (06:00–07:00)

**Visuel :** Topologie • santé • contexte métier

**Narration :** La connaissance de soi combine inventaire, dépendances, télémétrie et objectifs. Chez Contoso, une baisse des commandes doit être rapprochée de la santé du paiement et des dépendances, sans conclure automatiquement à une cause.

**Développement :** Exemple fictif : la hausse des erreurs du paiement et la baisse des commandes forment un signal contextualisé, pas un diagnostic certain.



## 08 — Self-Diagnosing (07:00–08:00)

**Visuel :** Hypothèses • preuves • incertitude

**Narration :** Un agent formule plusieurs hypothèses et recherche des preuves contradictoires. Il distingue corrélation et causalité. Si les données sont insuffisantes, il escalade plutôt que de présenter une hypothèse comme un fait.

**Développement :** Comparer plusieurs causes possibles, par exemple saturation, changement récent et dépendance lente. Conserver les preuves qui invalident une hypothèse.



## 09 — Self-Healing et Self-Protecting (08:00–09:00)

**Visuel :** Remédier • limiter • vérifier

**Narration :** Une remédiation peut redémarrer un composant ou ajuster une capacité dans des limites précises. La protection inclut le refus d’une action hors périmètre et la limitation du rayon d’impact. Toute action doit être suivie d’une vérification.

**Développement :** Un rétablissement n'est confirmé que si les indicateurs du service reviennent dans la cible. Une action hors contrat doit être bloquée.



## 10 — Optimiser, apprendre, évoluer (09:00–10:00)

**Visuel :** Self-Optimizing • Self-Learning • Self-Evolving

**Narration :** Optimiser consiste à arbitrer coût et qualité. Apprendre signifie capitaliser des résultats vérifiés. Évoluer peut produire une proposition de changement versionnée, mais ne doit pas permettre à un agent de modifier seul ses propres autorisations.

**Développement :** Une optimisation doit respecter les SLO. Une solution éprouvée peut devenir une connaissance versionnée, puis une pull request revue.



## 11 — Sept propriétés, une gouvernance (10:00–11:08)

**Visuel :** Awareness • Diagnosis • Healing • Protection • Optimization • Learning • Evolution

**Narration :** Les sept propriétés décrivent des capacités et non sept produits à installer. Human Governed traverse l’ensemble : les humains définissent les objectifs, les limites, les responsabilités et les mécanismes de contrôle.

**Développement :** Les sept propriétés décrivent des aptitudes. Les responsables humains fixent les objectifs et délèguent uniquement les actions maîtrisées.



## 12 — Sept plans d’architecture (11:08–12:16)

**Visuel :** Application • Observability • Knowledge • Awareness • Decision • Execution • Governance

**Narration :** Les plans séparent les responsabilités. L’application produit le service, l’observabilité collecte, la connaissance conserve le contexte, l’awareness construit l’état, la décision propose, l’exécution agit et la gouvernance contrôle.

**Développement :** Les plans sont logiques, pas nécessairement sept infrastructures. La gouvernance traverse tous les plans. La vérification renvoie des preuves à l'observabilité.



## 13 — Application et observabilité (12:16–13:24)

**Visuel :** Service métier • signaux techniques et métier

**Narration :** Instrumenter les parcours critiques et les dépendances avant d’ajouter des agents. Les identifiants de corrélation relient une requête à ses traces. Les données sensibles doivent être filtrées et les coûts d’ingestion surveillés.

**Développement :** Un identifiant de corrélation relie les appels et leurs conséquences métier. Filtrer les informations sensibles avant collecte.



## 14 — Knowledge et Awareness (13:24–14:32)

**Visuel :** Inventaire • contexte • état interprété

**Narration :** La connaissance inclut runbooks, historique, topologie et objectifs. L’awareness rapproche ces éléments des signaux actuels. La fraîcheur et la provenance des informations doivent être explicites.

**Développement :** Un runbook ancien peut induire une mauvaise décision. Joindre la provenance, la version et la fraîcheur des données au contexte.



## 15 — Decision et Execution (14:32–15:40)

**Visuel :** Proposition • contrôle • exécution

**Narration :** L’agent propose une action structurée. Un contrôle indépendant vérifie son autorisation avant qu’un exécuteur dédié agisse. Le résultat est mesuré ; une réponse incertaine ne justifie pas une nouvelle action incontrôlée.

**Développement :** Une proposition structurée ne vaut pas une autorisation. L'exécuteur doit vérifier une décision indépendante et agir avec une identité limitée.



## 16 — Governance : le plan transversal (15:40–16:48)

**Visuel :** Identité • politique • preuve

**Narration :** La gouvernance impose des identités distinctes, des droits minimaux, des politiques versionnées et un audit. Elle doit pouvoir interrompre l’autonomie et refuser par défaut lorsque les conditions ne sont pas satisfaites.

**Développement :** La révocation doit fonctionner même si un agent est indisponible. Le contrôle par défaut refuse en cas d'information manquante.



## 17 — Une maturité progressive A0–A5 (16:48–17:56)

**Visuel :** A0 Passive • A1 Observable • A2 Self-Aware • A3 Assisted • A4 Bounded • A5 Governed autonomic

**Narration :** A0 dépend des humains, A1 produit des signaux, A2 interprète le contexte, A3 recommande, A4 exécute des actions bornées, A5 coordonne des boucles gouvernées. Évaluer chaque capacité séparément plutôt que rechercher un score flatteur.

**Développement :** Une application peut être A4 pour une action de capacité et A1 pour une opération sensible sur les données. Évaluer par scénario, preuves à l'appui.



## 18 — Autonomy as Code (17:56–19:11)

**Visuel :** Contrat versionné • politique exécutable • audit

**Narration :** AACS est une proposition Planete IT, non une norme Microsoft. Un contrat décrit l’identité, le périmètre, les actions permises, les limites, les conditions, la vérification et le retour arrière. Le YAML seul n’applique aucune politique.

**Développement :** Le contrat AACS n'est pas une norme officielle. La validation de la syntaxe ne suffit pas : une politique exécutoire reste indispensable.



## 19 — Exemple : ajuster la capacité (19:11–20:26)

**Visuel :** CPU > 85 % pendant 10 min • maximum 5 réplicas • budget 20 €/jour

**Narration :** Ces seuils sont illustratifs, pas des recommandations universelles. Le moteur vérifie aussi la fraîcheur des données, l’identité et les actions précédentes. Une limite dépassée entraîne un refus, non un contournement par approbation.

**Développement :** Exemple fictif : l'autorisation dépend aussi de la cible, de l'identité, de la fraîcheur, du coût et du mécanisme de retour arrière.



## 20 — Le contrôle indépendant (20:26–21:41)

**Visuel :** Agent • contrat • moteur • exécuteur

**Narration :** L’agent ne possède pas directement les droits d’exécution. Le moteur valide les paramètres et le périmètre ; l’exécuteur dispose d’une identité limitée. Les modifications de contrat passent par une revue séparée.

**Développement :** Si la requête est hors périmètre, le moteur la refuse. Une exception doit faire l'objet d'un nouveau contrat revu, jamais d'un contournement.



## 21 — Vérifier et apprendre (21:41–22:56)

**Visuel :** Préconditions • action • postconditions • preuve

**Narration :** Comparer l’état avant et après, dans une fenêtre définie. Si l’effet attendu ne se produit pas, appliquer un retour arrière autorisé ou escalader. Enregistrer la décision et son résultat pour éviter les répétitions.

**Développement :** Définir l'indicateur de succès avant d'agir. Si la vérification échoue, interrompre, restaurer si autorisé ou escalader.



## 22 — Microsoft Native First (22:56–23:56)

**Visuel :** Réutiliser les services existants avant de coder

**Narration :** L’objectif est de limiter le code spécifique. Les composants Microsoft proposés doivent être évalués selon leurs capacités, leurs coûts et leurs contraintes réelles. Le moteur AACS reste une brique à concevoir et à tester.

**Développement :** Ne développer une brique particulière que lorsque le besoin est démontré. Vérifier la disponibilité, les coûts, les interfaces et la sécurité.



## 23 — Le socle applicatif (23:56–24:56)

**Visuel :** eShop • .NET Aspire • Azure Container Apps

**Narration :** eShop fournit un exemple de commerce distribué. Aspire orchestre les dépendances et propose un chemin de déploiement Azure. La révision candidate doit être validée avant de déclarer le laboratoire opérationnel.

**Développement :** Le déploiement eShop est la porte d'entrée du M01. Aucune ressource Azure n'a été validée dans ce module conceptuel.



## 24 — Le socle de connaissance (24:56–25:56)

**Visuel :** OpenTelemetry • Azure Monitor • Application Insights • GitHub

**Narration :** Les signaux techniques et les documents versionnés constituent une base de contexte. Les accès doivent respecter la confidentialité et la rétention. Azure AI Search peut être étudié pour la recherche documentaire, sans en faire un prérequis du M00.

**Développement :** Une télémétrie exploitable et des documents fiables constituent le contexte de l'agent. La recherche doit respecter les permissions.



## 25 — Décision et action gouvernées (25:56–26:56)

**Visuel :** Azure SRE Agent / Foundry • Entra ID • Logic Apps

**Narration :** Les agents peuvent contribuer au diagnostic et à la proposition. Entra ID fournit les identités, Logic Apps ou Automation peuvent exécuter des actions autorisées. Cette architecture est une cible à valider, pas une intégration déjà opérationnelle.

**Développement :** Cartographie proposée à valider : les agents produisent des intentions, une politique indépendante statue et un workflow exécute si autorisé.



## 26 — Le scénario fil rouge (26:56–27:56)

**Visuel :** Commande échouée • diagnostic • remédiation bornée

**Narration :** Contoso Commerce est une entreprise fictive. Une dégradation du parcours de commande déclenche une investigation. On vérifie les dépendances et l’impact métier avant de choisir une action. Le scénario sera implémenté progressivement.

**Développement :** Le résultat attendu est une preuve de rétablissement du parcours de commande, pas uniquement une action Azure qui s'est terminée.



## 27 — La trajectoire M00–M10 (27:56–28:56)

**Visuel :** Fondations • déploiement • observabilité • autonomie

**Narration :** M00 concepts, M01 déploiement, M02 observabilité, M03 awareness, M04 diagnostic, M05 gouvernance, M06 healing, M07 contexte métier, M08 apprentissage, M09 évolution, M10 intégration. Chaque module exige des preuves et une documentation.

**Développement :** Lancer un module seulement lorsque le précédent dispose de ses tests et preuves. M01 doit prouver le déploiement avant M02.



## 28 — L’autonomie se mérite (28:56–29:56)

**Visuel :** L’agent propose. Le contrat autorise. L’humain gouverne.

**Narration :** Le succès ne se mesure pas au nombre d’agents, mais à la qualité du service, à la réduction des interventions répétées et au respect des limites. Le prochain jalon est le déploiement réel de Contoso Commerce, pas une promesse d’autonomie.

**Développement :** Design for Autonomy. Govern by Humans. Improve Continuously. Le prochain jalon consiste à rendre Contoso Commerce réellement opérationnel.



## Checklist de production

- [ ] Répétition chronométrée et ajustement des silences

- [ ] Enregistrement narration et écran PPTX

- [ ] Sous-titres FR et vérification des termes anglais

- [ ] Contrôle audio, lisibilité, sources, miniature

- [ ] Publication vidéo et vérification des liens (non effectuées)
