# EST AI Chatbot

## Description
The EST AI Chatbot is a virtual assistant designed for the École Supérieure de Technologie de Béni Mellal (ESTBM). It provides students and users with information about the university, its programs, and admission requirements. The chatbot integrates advanced AI capabilities to interact naturally with users and answer their queries effectively.

## Features
- **Database Integration**: Connects to the ESTBM database to fetch real-time information.
- **AI-Powered Responses**: Utilizes the Gemini 2.0 model for generating natural and informative responses.
- **Multilingual Support**: Responds in English, French, or Arabic based on the user's input.
- **Admission Assistance**: Guides users through the admission process, including eligibility checks and requirements.
- **Dynamic Query Handling**: Generates SQL queries dynamically based on user questions.
- **Session Management**: Maintains conversation history for a seamless user experience.

## Technologies Used
- **Streamlit**: For building the web interface.
- **LangChain**: For managing prompts and AI interactions.
- **Google Generative AI**: For natural language processing.
- **MySQL**: For database management.
- **Python**: Core programming language.

## How It Works
1. **User Interaction**: Users interact with the chatbot through a Streamlit-based interface.
2. **Query Processing**: The chatbot processes user queries, generates SQL queries if needed, and fetches data from the database.
3. **AI Response**: The AI model generates a natural language response, combining database information and predefined templates.
4. **Dynamic Updates**: The chatbot dynamically updates the conversation history and displays responses in real-time.

## Setup Instructions
1. Clone the repository:
   ```bash
   git clone https://github.com/BouremahIlyas/EST_AI_Chatbot.git
   ```
2. Navigate to the project directory:
   ```bash
   cd EST_AI_Chatbot
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up environment variables in a `.env` file:
   ```env
   DB_USER=your_database_user
   DB_PASS=your_database_password
   DB_HOST=your_database_host
   DB_PORT=your_database_port
   DB_NAME=your_database_name
   ```
5. Run the application:
   ```bash
   streamlit run src/app.py
   ```

## Contribution
Feel free to contribute to this project by submitting issues or pull requests. For major changes, please open an issue first to discuss what you would like to change.

## License
This project is licensed under the MIT License. See the LICENSE file for details.
