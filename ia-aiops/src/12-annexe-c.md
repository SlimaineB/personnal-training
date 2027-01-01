# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Les sources primaires (référentiels, articles fondateurs, documentations officielles) priment sur les tutoriels et les articles de blog, souvent simplifiés ou datés. Vérifiez la version et la date de chaque source, ainsi que l'état du droit applicable avant toute décision. - **OWASP** : *Top 10 for LLM Applications 2025* (`genai.owasp.org/llm-top-10/`) et *Top 10 for Agentic Applications 2026* (publié en décembre 2025) ; OWASP ASVS, Cheat Sheet Series et guides sur les agents, les serveurs MCP et le *least agency*.
- **MITRE ATLAS** (`atlas.mitre.org`) : matrice des techniques adversariales contre les systèmes d'IA, avec études de cas et contre-mesures ; à relier à MITRE ATT&CK pour l'infrastructure.
- **NIST** : *AI Risk Management Framework (AI RMF 1.0)*, NIST AI 100-1, et *Generative AI Profile*, NIST AI 600-1 ; NIST SP 800-61 pour la réponse à incident (révision en vigueur) ; NIST SP 800-207 (zéro confiance).
- **ISO/IEC** : ISO/IEC 42001:2023 (système de management de l'IA), ISO/IEC 23894:2023 (gestion des risques IA), ISO/IEC 27001 pour la sécurité de l'information. Les textes sont payants ; les guides d'utilisation publics aident à s'orienter.
- **Union européenne** : règlement (UE) 2024/1689, dit **AI Act**, et actes d'exécution ; **AI Omnibus** et textes modificatifs publiés ou en cours d'adoption : vérifier le statut exact et le calendrier d'application en vigueur. **RGPD** (règlement (UE) 2016/679), lignes directrices de l'EDPB (dont l'avis sur les modèles d'IA et les recommandations aux utiliser avec prudence) et recommandations de la CNIL sur l'IA.
- **Collèges professionnels** : guides de l'ANSSI sur l'IA et la sécurité, publications ENISA sur la sécurité de l'IA, recommandations sectorielles (santé, finance) selon le contexte.

## Parcours du chapitre

- Cadres de sécurité, risques et conformité
- SRE, observabilité, MLOps et FinOps
- LLM, RAG, agents et évaluation
- Sécurité des LLM, vie privée et prompt injection
- Outils du cours et laboratoires
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les sources primaires (référentiels, articles fondateurs, documentations officielles) priment sur les tutoriels et les articles de blog, souvent simplifiés ou datés. Vérifiez la version et la date de chaque source, ainsi que l'état du droit applicable avant toute décision.

## Cadres de sécurité, risques et conformité

- **OWASP** : *Top 10 for LLM Applications 2025* (`genai.owasp.org/llm-top-10/`) et *Top 10 for Agentic Applications 2026* (publié en décembre 2025) ; OWASP ASVS, Cheat Sheet Series et guides sur les agents, les serveurs MCP et le *least agency*.
- **MITRE ATLAS** (`atlas.mitre.org`) : matrice des techniques adversariales contre les systèmes d'IA, avec études de cas et contre-mesures ; à relier à MITRE ATT&CK pour l'infrastructure.
- **NIST** : *AI Risk Management Framework (AI RMF 1.0)*, NIST AI 100-1, et *Generative AI Profile*, NIST AI 600-1 ; NIST SP 800-61 pour la réponse à incident (révision en vigueur) ; NIST SP 800-207 (zéro confiance).
- **ISO/IEC** : ISO/IEC 42001:2023 (système de management de l'IA), ISO/IEC 23894:2023 (gestion des risques IA), ISO/IEC 27001 pour la sécurité de l'information. Les textes sont payants ; les guides d'utilisation publics aident à s'orienter.
- **Union européenne** : règlement (UE) 2024/1689, dit **AI Act**, et actes d'exécution ; **AI Omnibus** et textes modificatifs publiés ou en cours d'adoption : vérifier le statut exact et le calendrier d'application en vigueur. **RGPD** (règlement (UE) 2016/679), lignes directrices de l'EDPB (dont l'avis sur les modèles d'IA et les recommandations aux utiliser avec prudence) et recommandations de la CNIL sur l'IA.
- **Collèges professionnels** : guides de l'ANSSI sur l'IA et la sécurité, publications ENISA sur la sécurité de l'IA, recommandations sectorielles (santé, finance) selon le contexte.

## SRE, observabilité, MLOps et FinOps

- **Google** : *Site Reliability Engineering* (2016) et *The Site Reliability Workbook* (2018), en libre accès (`sre.google/books/`) ; chapitres sur SLI/SLO, gestion du budget d'erreur, alerting multi-fenêtres, postmortem sans blâme.
- **OpenTelemetry** (`opentelemetry.io/docs/`) : spécification, collecteur, instrumentation, conventions sémantiques, en particulier les conventions GenAI, encore évolutives ; vérifier la version. **Prometheus** (`prometheus.io/docs/`) pour PromQL, histogrammes et alerting.
- **Brendan Gregg**, *Systems Performance* (2e éd., 2020) et *BPF Performance Tools* (2019) : méthode USE, mesure système appliquée aux charges d'inférence et aux collecteurs.
- **Sculley et al.**, *Hidden Technical Debt in Machine Learning Systems* (NeurIPS 2015) : dette technique, glue code, dette de données et de configuration.
- **Breck et al.**, *The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction* (IEEE Big Data 2017) : tests de données, modèles, infrastructure et monitoring.
- **Mitchell et al.**, *Model Cards for Model Reporting* (FAT* 2019) et **Gebru et al.**, *Datasheets for Datasets* (2021) : documentation du modèle et des données.
- **FinOps Foundation** (`finops.org`) : cadre FinOps, bonnes pratiques et ressources sur le coût de l'IA à vérifier selon leur actualité ; appliquer les principes (coût unitaire, prévision, responsabilisation) plutôt que des prix de liste volatils.

## LLM, RAG, agents et évaluation

- **Lewis et al.**, *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* (NeurIPS 2020) : article fondateur du RAG.
- **Gao et al.**, *Retrieval-Augmented Generation for Large Language Models: A Survey* (2023) : panorama des architectures et des défis (récupération, génération, évaluation).
- **Yao et al.**, *ReAct: Synergizing Reasoning and Acting in Language Models* (2022/2023) : boucle raisonnement-action, base des agents outillés.
- **Zheng et al.**, *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (NeurIPS 2023) : potentiel et biais des juges LLM ; lire aussi les travaux sur les biais de position, de longueur et d'auto-préférence.
- **Liu et al.**, *Lost in the Middle: How Language Models Use Long Contexts* (2023) et travaux sur la fenêtre de contexte : le contexte pertinent et sa position comptent.
- **Documentation des fournisseurs et moteurs** : guides sur les sorties structurées, la mise en cache des prompts, les quotas et la sécurité (OpenAI, Anthropic, Google, Mistral, etc.) ; **Ollama** (`ollama.com`) et **vLLM** pour l'inférence locale ; **Hugging Face** pour les modèles, tokenizers et évaluations. Les API et prix changent : épinglez les versions et testez.
- **Repères sur les benchmarks** : préférez des évaluations sur vos propres cas ; les benchmarks publics peuvent être contaminés ou saturés (voir les travaux sur la contamination des benchmarks et sur la reproductibilité).

## Sécurité des LLM, vie privée et prompt injection

- **Greshake et al.**, *Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection* (2023) : injection indirecte via documents, pages et outils.
- **Perez et Ribeiro**, *Ignore Previous Prompt: Attack Techniques for Language Models* (2022) : attaques directes et jailbreaks.
- **Carlini et al.**, *Extracting Training Data from Large Language Models* (2021) : mémorisation et extraction de données d'entraînement.
- **Morris et al.**, *Text Embeddings Reveal (Almost) As Much As Text* (2023) : inversion d'embeddings ; implications pour la protection des index vectoriels.
- **Weidinger et al.**, *Ethical and Social Risks of Harm from Language Models* (2021) et travaux sur les risques de déploiement : cadres utiles pour la taxonomie des impacts.
- **NIST** et **ENISA** sur la supply chain logicielle et l'IA ; guides sur les AI-BOM et la provenance (SLSA, Sigstore) à relier au parcours DevSecOps de cette plateforme.

## Outils du cours et laboratoires

- **Python 3** : bibliothèque standard (`json`, `math`, `random`, `statistics`, `datetime`, `re`, `collections`, `pathlib`) suffisante pour les TP ; `numpy`, `pandas`, `scikit-learn` pour des expérimentations locales, en vérifiant les versions et la licence.
- **Standards et protocoles** : OpenTelemetry (OTLP, W3C Trace Context), HTTP/JSON (RFC 9110, RFC 8259), MCP (*Model Context Protocol*, spécification et guide de sécurité), OAuth 2.1/OpenID Connect pour les identités non humaines à examiner selon le fournisseur.
- **Conteneurs et systèmes** : documentation Kubernetes (RBAC, NetworkPolicy, Pod Security), documentation Linux (`systemd`, `cgroups`, `nftables`) pour relier les contrôles applicatifs aux contrôles d'exploitation.
- **Cours liés dans ce dépôt** : module IA du parcours **DevSecOps** (OWASP, agents, MCP, AI-BOM, cadre réglementaire), **Linux & réseau en pratique** (réseau, TLS, journalisation, audit), **CPU & HFT** et **Mémoire Linux & cgroups** (performance, isolation, dimensionnement des charges d'inférence).
<!-- DETAIL:FIN -->
