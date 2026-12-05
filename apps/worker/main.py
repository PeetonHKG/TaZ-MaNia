# ============================================================
# Taz-Mania : worker de workflows pour le depot github.com/PeetonHKGPoint
# Projet MLS Agency : prospection autonome photographie de luxe
# Doc de reference :
# - Workflows SDK : https://docs.mistral.ai/studio-api/workflows/building-workflows/workflows
# - Quickstart workflow : https://docs.mistral.ai/getting-started/quickstarts/developer/build-a-workflow
# - Scheduling : https://docs.mistral.ai/studio/workflows/building-workflows/scheduling
# - Connecteurs + approbations : https://docs.mistral.ai/studio/agents/learn/connectors-and-mcp
# ============================================================
#
# Arborescence prevue dans le depot PeetonHKGPoint :
#   pyproject.toml          (dependances : mistralai, mistralai-workflows)
#   .env.example            (MISTRAL_API_KEY=...  -> ne JAMAIS committer .env)
#   apps/worker/main.py     (ce fichier)
#   README.md               (procedure de deploiement managed)
#
# Libraries Studio a connecter aux agents (IDs crees le 2026-12-03) :
#   regles   : 01a23a86-a015-7781-a648-48f567f3ca6b
#   hongkong : 01a23a86-9ee3-7312-a0cf-8e234e617f4f
#   asie-mo  : 01a23a86-9eea-758e-9b84-5cbf02ca60f0
# ============================================================

import asyncio
from datetime import timedelta

import mistralai.workflows as workflows
from mistralai.workflows import workflow

# ------------------------------------------------------------
# Constantes
# ------------------------------------------------------------

MODEL = "mistral-large-latest"  # modele adapte a la redaction/prospection
TEMPERATURE = 0.15  # bas, pour des rapports constants (doc : 0.15-0.2 recommande)

LIBRARY_REGLES = "01a23a86-a015-7781-a648-48f567f3ca6b"
LIBRARY_HONGKONG = "01a23a86-9ee3-7312-a0cf-8e234e617f4f"
LIBRARY_ASIE_MO = "01a23a86-9eea-758e-9b84-5cbf02ca60f0"
LIBRARY_FRANCE = "01a24449-c80a-7531-8dcb-e3cb2efc0400"

# Nombre de propositions exigees par tornade
NB_REPONSES = 20

# Connecteur Gmail de la boite dediee mateo@mls-agency.com.
# Regle absolue : envoi, reponse et suppression soumis a approbation humaine.
GMAIL_CONNECTOR_ID = "gmail"
GMAIL_TOOLS_SOUMIS_A_VALIDATION = ["send_email", "send_draft", "delete_message"]

# Triptyque de decision de Martin
TRIPTYQUE = ["Interesse", "A_la_poubelle", "Plus_tard"]


# ------------------------------------------------------------
# Etape agent (activity) : une tornade = une session de recherche
# ------------------------------------------------------------

@workflows.activity(start_to_close_timeout=timedelta(hours=12))
async def run_tornade(tornade: str, library_id: str) -> dict:
    """Lance une recherche approfondie (tornade) et renvoie un rapport structure.

    L'agent dispose de :
    - l'outil web_search (recherche web poussee, le temps n'est pas compte)
    - la library Studio passee en contexte (criteres, exclusions, ton MLS Agency)
    - le connecteur gmail en LECTURE seule + brouillons (create_draft),
      car send_email / send_draft / delete_message exigent requires_confirmation.
    """
    from mistralai.client import Mistral

    client = Mistral()  # lit MISTRAL_API_KEY dans l'environnement

    instructions = (
        "Tu es Taz-Mania, moteur de prospection de MLS Agency "
        "(photographie de luxe, Hong Kong). "
        "Objectif : trouver des cibles et opportunites de prise de contact "
        "par courriel et reseaux sociaux pour la tornade : " + tornade + ". "
        "Le temps de recherche n'est pas limite : vise la qualite, cite tes sources. "
        "Ne JAMAIS envoyer de courriel toi-meme : redige uniquement des brouillons. "
        "\n\nCRITERIERS DE SELECTION v2 (filtres affines, a appliquer STRICTEMENT) :\n"
        "EXCLUSIONS : hotels, palaces, restaurants et gastronomie ; groupes de luxe "
        "cotés ou adosses a un grand groupe (LVMH, Chanel, Hermes, Kering, Richemont, "
        "Swatch...) ; portails immobiliers grand public ; e-commerce B2C de masse ; "
        "immobilier residentiel de promotion ; entites sous sanctions internationales ; "
        "toute cible sans contact professionnel public.\n"
        "ADN DE MARQUE RECHERCHE (tous les points doivent etre verifiables) :\n"
        "1) Independance ou pseudo-independance : la marque n'appartient a aucun grand groupe.\n"
        "2) Auteur fondateur visible : une personne ou un duo porte la signature creative.\n"
        "3) Recit culturel comme produit : la marque vend un monde (heritage, litterature, "
        "musique, territoire), pas un catalogue de SKU.\n"
        "4) Distribution confidentielle : concept stores, galeries, TEFAF, Christie's, "
        "showrooms sur invitation, quelques boutiques propres ; ZERO grand retail.\n"
        "5) Prix d'entree accessible mais collection profonde : pyramide inversee, peu de "
        "clients, forte valeur lifetime.\n"
        "6) Esthetique sculpturale : forme, matiere, volume plutot que logo ou ornement "
        "(criteres determinant en joaillerie).\n"
        "SECTEURS AUTORISES (avec exemples de reference) :\n"
        "- Mode indie/underground : AMI Paris, A.P.C., Auralee, Studio Nicholson, Maison Kitsune.\n"
        "- Cosmetiques independants : Officine Universelle Buly 1803, Grown Alchemist, Marie-Stella-Maris.\n"
        "- Joaillerie independante sculpturale, HORS Place Vendome : Sophie Buhai, Agmes, Alighieri.\n"
        "- Haute joaillerie sphere auteur (ecosysteme Taipei inclus) : Wallace Chan, Anna Hu, "
        "Carnet by Michelle Ong, Edmond Chin, Feng J, JAR, Hemmerle, Nikos Koulis, Ana Khouri, "
        "Silvia Furmanovich, Cindy Chao The Art Jewel.\n"
        "- Agences photo/marketing/digital luxe jeunes et modernes en Asie : production "
        "(Propaganda Studio, Telescope Studios, Sielu Studio, CXA), creatives/marketing "
        "(Saint-Tran, The Secret Little Agency, Treacle HK, Digital Business Lab HK, "
        "W+K Tokyo, Utsubo).\n"
        "- Maroquinerie de luxe independante (ex : brands auteur en cuir, bespoke).\n"
        "- Epicerie fine et boissons de luxe (ex : Saicho, thes de luxe japonais, "
        " maisons de the/ceremonie, boissons premium artisanales).\n"
        "SIGNAUX AUTORISES : datedans les 90 derniers jours (ouverture boutique/showroom, "
        "lancement collection ou edition limitee, recrutement directeur artistique, vernissage, "
        "presence TEFAF/Christie's/autre salon, collaboration artiste, prix ou distinction).\n"
        "CONTACT : decideur nomme (nom + fonction) requis, canal pro identifie (email pro ou LinkedIn).\n"
        "SOURCES : minimum 2 sources par proposition dont 1 primaire (communique officiel, "
        "rapport annuel, presse reconnue), URL obligatoires.\n"
        "SCORE (0-100) pondere : fraicheur du signal 30%, adequation ADN de marque 30%, "
        "budget marketing visible 20%, contactabilite 20%. Seuil minimum 60. Tri decroissant.\n"
        "\n\nFORMAT DU RAPPORT : JSON structure avec EXACTEMENT " + str(NB_REPONSES) + " propositions, "
        "chacune avec : cible, secteur, pays, signal detecte (avec date), sources (URL), "
        "canal de contact recommande, email_trouve (adresse pro explicite si trouvee, sinon null), "
        "linkedin_trouve (URL du profil LinkedIn du decideur si trouve, sinon null), "
        "site_web (URL du site officiel de la marque/agence, sinon null), "
        "instagram (URL du compte Instagram pro, sinon null), "
        "score de pertinence, et la categorie proposee "
        "du triptyque (Interesse / A_la_poubelle / Plus_tard)."
    )

    response = client.beta.conversations.start(
        model=MODEL,
        instructions=instructions,
        tools=[
            {"type": "web_search"},
            {
                "type": "connector",
                "connector_id": GMAIL_CONNECTOR_ID,
                "tool_configuration": {
                    # human-in-the-loop : ces appels attendent la validation de Martin
                    "requires_confirmation": GMAIL_TOOLS_SOUMIS_A_VALIDATION
                },
            },
        ],
        inputs=(
            "Recherche la tornade '" + tornade + "'. "
            "Contexte fourni par la library (RAG) : criteres de recherche, exclusions, "
            "identite MLS Agency, triptyque de decision " + str(TRIPTYQUE) + ". "
            "Library de reference : " + library_id + "."
        ),
    )
    return {"tornade": tornade, "rapport": response}


# ------------------------------------------------------------
# Workflow 1 : tornade Hong Kong
# ------------------------------------------------------------

@workflow.define(
    name="tornade-hong-kong",
    execution_timeout=timedelta(hours=12),  # recherche longue autorisee
)
class TornadeHongKong:
    @workflow.entrypoint
    async def run(self) -> dict:
        rapport = await run_tornade("Hong Kong", LIBRARY_HONGKONG)
        return {"tornade": "Hong Kong", "propositions": rapport}


# ------------------------------------------------------------
# Workflow 2 : tornade Asie + Moyen-Orient (hors pays en guerre, hors Chine)
# ------------------------------------------------------------

@workflow.define(
    name="tornade-asie-moyen-orient",
    execution_timeout=timedelta(hours=12),
)
class TornadeAsieMoyenOrient:
    @workflow.entrypoint
    async def run(self) -> dict:
        rapport = await run_tornade("Asie et Moyen-Orient", LIBRARY_ASIE_MO)
        return {"tornade": "Asie-Moyen-Orient", "propositions": rapport}


# ------------------------------------------------------------
# Workflow 3 : tornade France
# ------------------------------------------------------------

@workflow.define(
    name="tornade-france",
    execution_timeout=timedelta(hours=12),
)
class TornadeFrance:
    @workflow.entrypoint
    async def run(self) -> dict:
        rapport = await run_tornade("France", LIBRARY_FRANCE)
        return {"tornade": "France", "propositions": rapport}


# ------------------------------------------------------------
# Workflow parent : lance les trois tornades et agrege les rapports
# ------------------------------------------------------------

@workflow.define(
    name="tazmania-rapport-quotidien",
    execution_timeout=timedelta(hours=13),
)
class TazManiaRapportQuotidien:
    @workflow.entrypoint
    async def run(self) -> dict:
        # Appels sequentiels : deterministe et sûr pour le moteur de workflows.
        hk = await run_tornade("Hong Kong", LIBRARY_HONGKONG)
        asie = await run_tornade("Asie et Moyen-Orient", LIBRARY_ASIE_MO)
        france = await run_tornade("France", LIBRARY_FRANCE)
        return {
            "rapport_hong_kong": hk,
            "rapport_asie_moyen_orient": asie,
            "rapport_france": france,
            "triptyque_decision": TRIPTYQUE,
            "rappel": "Aucune action d'envoi sans validation explicite de Martin.",
        }


# ------------------------------------------------------------
# Point d'entree du worker : enregistre les workflows et poll les taches
# (pattern officiel : https://docs.mistral.ai/studio/workflows/getting-started/core_concepts/workers)
# MISTRAL_API_KEY et DEPLOYMENT_NAME sont fournis par l'environnement du deploiement.
# ------------------------------------------------------------

async def main() -> None:
    await workflows.run_worker(
        [TornadeHongKong, TornadeAsieMoyenOrient, TornadeFrance, TazManiaRapportQuotidien]
    )


if __name__ == "__main__":
    asyncio.run(main())
