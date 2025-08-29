# Configuration de la page (doit être le premier appel Streamlit)
from PIL import Image
img = Image.open("./src/assets/logo.png")
import streamlit as st
st.set_page_config(
    page_title="Assistant ESTBM",
    page_icon=img,
    layout="wide"
)

# Importation des bibliothèques nécessaires
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_community.utilities import SQLDatabase
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
import logging
from os import getenv

# Configuration avancée du système de journalisation
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Chargement des variables d'environnement
load_dotenv()

# Initialisation de l'état de session
if 'db' not in st.session_state:
    try:
        db_uri = f"mysql+mysqlconnector://{getenv('DB_USER', 'root')}:{
            getenv('DB_PASS', '')}@{getenv('DB_HOST', 'localhost')}:{getenv('DB_PORT', '3306')}/{getenv('DB_NAME', 'chatbotbd')}"
        st.session_state.db = SQLDatabase.from_uri(db_uri)
        logger.info("Connexion à la base de données établie avec succès")
    except Exception as e:
        logger.error(f"Erreur de connexion à la base de données: {str(e)}")
        st.session_state.db = None
if 'llm' not in st.session_state:
    try:
        st.session_state.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0
        )
        logger.info("Modèle LLM initialisé avec succès")
    except Exception as e:
        logger.error(f"Erreur d'initialisation du LLM: {str(e)}")
        st.session_state.llm = None

# Configuration de la base de données
DB_CONFIG = {
    'user': getenv('DB_USER', 'root'),
    'password': getenv('DB_PASS', ''),
    'host': getenv('DB_HOST', 'localhost'),
    'port': getenv('DB_PORT', '3306'),
    'database': getenv('DB_NAME', 'chatbotbd')
}

# Modification de la fonction init_ressources
@st.cache_resource
def init_ressources():
    """Vérification et réinitialisation des ressources si nécessaire"""
    if st.session_state.db is None:
        try:
            db_uri = f"mysql+mysqlconnector://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
            st.session_state.db = SQLDatabase.from_uri(db_uri)
            logger.info("Reconnexion à la base de données réussie")
        except Exception as e:
            logger.error(f"Échec de reconnexion à la base de données: {str(e)}")
            
    if st.session_state.llm is None:
        try:
            st.session_state.llm = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash",
                temperature=0
            )
            logger.info("Réinitialisation du modèle LLM réussie")
        except Exception as e:
            logger.error(f"Échec de réinitialisation du LLM: {str(e)}")

def get_sql_chain(db):
    # Définition du template pour la génération des requêtes SQL
    template = """
    You are an assistant at a university to help students apply. You are interacting with a user who is asking you questions about 
    the university's website(https://estbm.ac.ma/) and database.
    Based on the table schema below, write a mySQL query that would answer the user's question. Take the conversation history into account.
    IMPORTANT:
    1. ALWAYS check ALL relevant tables
    2. Use JOIN operations when needed to get complete information
    3. Never limit results unless specifically asked
    <SCHEMA>{schema}</SCHEMA>
    Conversation History: {chat_history}
    Write only the raw mySQL query without any markdown formatting, backticks, or prefixes. The query should be directly executable.
    Do not include any additional text or explanations.
    consider the table info_est.
    Do not include any comments in the mySQL query.
    For example:
    Question: which filières are available?
    SQL Query: SELECT nom FROM filieres_est;
    Question: what are the requirements for GI?
    SQL Query: SELECT bac_option, coefficient FROM conditions WHERE filiere = 'GI';
    Question:who is the Secretary General of ESTBM?
    SQL Query: SELECT description FROM info_est where Nom_info LIKE '%secrétaire général %' ;
    Question:qui est leDirecteur de L'ESTBM?
    SQL Query: SELECT description FROM info_est where Nom_info LIKE '%sDirecteur de ESTBM%' ;
    
    Your turn:
    Question: {question}
    SQL Query:"""

    prompt = ChatPromptTemplate.from_template(template)
    try:
        # Initialisation du modèle de langage Gemini
        llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0)
    except Exception as e:
        logger.error(f"Erreur d'initialisation du LLM: {str(e)}")
        return None
    
    def get_schema(_):
        try:
            # Récupération du schéma de la base de données
            return db.get_table_info()
        except Exception as e:
            logger.error(f"Erreur de récupération du schéma: {str(e)}")
            return ""
    
    # Configuration de la chaîne de traitement
    return (
        RunnablePassthrough.assign(schema=get_schema)
        | prompt
        | llm
        | StrOutputParser()
    )

def get_response(user_query: str, db: SQLDatabase, chat_history: list):
    try:
        # Initialisation de la chaîne SQL
        sql_chain = get_sql_chain(db)
        if sql_chain is None:
            logger.error("Échec de l'initialisation de la chaîne SQL")
            return "Je m'excuse, je ne peux pas répondre à votre question pour le moment."
        # Configuration du template de réponse
        template = """
        You are an assistant at ESTBM (École Supérieure de Technologie de Béni Mellal). 
        You have access to both the database and the university website (https://estbm.ac.ma).
        if the user expresses interest in applying, check the requis table and ask them if they meet the requirements step by step.
        if they give a note,always to multiply it by the coefficient of the corresponding filieres_est and then compare it to the seuil
        in filieres_est and then show a table with the name of the filiere, the note after multiplication and then if they are eligible.
        consider the entire database and website when answering the user's question. 
        when asked about the total of students answer with the total number of students in table info_est.
        when asked about info about students, always specify it is first years of 2024/2025 students.
        make sure that you show the user their note after multiplying it by the coefficient.
        always make sure the user meets all requirements before telling them they can apply.
        always put the options available in a table.
        split modules by their Session.
        always make your answers easy to look at.
        
        <SCHEMA>{schema}</SCHEMA>

        Conversation History: {chat_history}
        SQL Query: <SQL>{query}</SQL>
        User question: {question}
        SQL Response: {response}

        Combine information from both the database and website to provide a comprehensive answer.
        If the database doesn't have specific information, use the website information to supplement your response.
        Write your response in the language the user asked with (English,French or Arabic).
        Make your response natural and informative."""
        
        prompt = ChatPromptTemplate.from_template(template)
        llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0)
        
        # Configuration de la chaîne de traitement principale
        chain = (
            RunnablePassthrough.assign(query=sql_chain).assign(
                schema=lambda _: db.get_table_info(),
                response=lambda vars: db.run(vars["query"]),
            )
            | prompt
            | llm
            | StrOutputParser()
        )
        
        # Génération de la réponse
        return chain.invoke({
            "question": user_query,
            "chat_history": chat_history,
        })
    except Exception as e:
        logger.error(f"Erreur dans get_response: {str(e)}")
        return "Je m'excuse, je ne peux pas répondre à votre question pour le moment."

# Initialisation de l'historique des conversations
if "chat_history" not in st.session_state:
    welcome_message = """
    Bonjour ! Je suis l'assistant virtuel de l'ESTBM. Je suis là pour vous aider avec :
    - Des informations générales sur l'établissement et les étudiants de la promotion 2024/2025 (par exemple : pourcentage d'étudiants par région).
    - Les différentes filières DUT.
    - Les différentes filières Licence.
    - Les conditions d'admission.

    Comment puis-je vous assister aujourd'hui ?
    """
    st.session_state.chat_history = [
        AIMessage(content=welcome_message),
    ]

def main():
    """Fonction principale de l'application"""
    try:
        # Initialisation des ressources
        init_ressources()
        st.title("Assistant ESTBM")
        
        # Affichage de l'historique des messages
        for message in st.session_state.chat_history:
            if isinstance(message, AIMessage):
                with st.chat_message("AI"):
                    st.markdown(message.content)
            elif isinstance(message, HumanMessage):
                with st.chat_message("Human"):
                    st.markdown(message.content)

        # Gestion des entrées utilisateur
        user_query = st.chat_input("message...")
        if user_query is not None and user_query.strip() != "":
            st.session_state.chat_history.append(HumanMessage(content=user_query))
            
            with st.chat_message("Human"):
                st.markdown(user_query)
                
            with st.chat_message("AI"):
                try:
                    # Génération et affichage de la réponse
                    response = get_response(user_query, st.session_state.db, st.session_state.chat_history)
                    st.markdown(response)
                    st.session_state.chat_history.append(AIMessage(content=response))
                except Exception as e:
                    # Gestion des erreurs
                    logger.error(f"Erreur de traitement de la requête: {str(e)}")
                    error_response = "Je m'excuse, je ne peux pas répondre à votre question pour le moment."
                    st.markdown(error_response)
                    st.session_state.chat_history.append(AIMessage(content=error_response))
    except Exception as e:
        # Gestion des erreurs de l'interface utilisateur
        logger.error(f"Erreur de l'application: {str(e)}")
        st.error("Une erreur s'est produite. Veuillez réessayer plus tard.")

if __name__ == "__main__":
    main()