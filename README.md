# 🎙️ AI Meeting Assistant

An AI-powered meeting assistant built with Python that transforms audio, video, and YouTube meeting sources into structured meeting insights. It transcribes conversations, generates summaries, extracts action items and decisions, and lets users ask questions about their meeting transcripts.

**[Live Demo](https://ai-meeting-assistant-aujzpfmjehn5q8wedoifyr.streamlit.app/) · [GitHub Repository](https://github.com/AnujMishra-coder/ai-meeting-assistant)**

---

## ✨ Features

- **Audio & Video Input:** Upload meeting recordings in MP3, WAV, MP4, and M4A formats.
- **YouTube Transcript Retrieval:** Provide a YouTube URL to retrieve its available transcript.
- **English Transcription:** Uses Groq's hosted Whisper model (`whisper-large-v3-turbo`).
- **Hindi & Hinglish Support:** Uses Sarvam AI speech-to-text translation.
- **AI-Generated Meeting Summary:** Converts transcripts into concise, structured bullet points.
- **Action Item Extraction:** Identifies tasks, responsible owners, and deadlines when mentioned.
- **Key Decision Extraction:** Highlights important decisions made during meetings.
- **Open Questions:** Identifies unresolved questions and follow-up topics.
- **Chat with Your Meeting:** Ask questions about the transcript using retrieval-augmented generation (RAG).
- **Sample Meeting Mode:** Explore the application without uploading your own recording.

## 🖥️ Application Preview

Try the live application:

**[Launch AI Meeting Assistant](https://ai-meeting-assistant-aujzpfmjehn5q8wedoifyr.streamlit.app/)**

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| User Interface | Streamlit |
| LLM Integration | Groq API, GPT-OSS-120B |
| Speech Recognition | Groq Whisper API |
| Hindi/Hinglish Transcription | Sarvam AI |
| LLM Application Framework | LangChain |
| Retrieval & Text Processing | TF-IDF, Cosine Similarity |
| Text Chunking | RecursiveCharacterTextSplitter |
| Audio Processing | pydub, FFmpeg |
| Data Processing | NumPy, scikit-learn |
| Environment Management | python-dotenv |

## ⚙️ How It Works

The application follows a multi-stage processing workflow:

1. **Input Processing:** The user uploads an audio/video recording, provides a YouTube URL, or selects the sample meeting.
2. **Audio Processing:** Audio files are converted into mono, 16 kHz MP3 format and divided into smaller chunks for transcription.
3. **Speech-to-Text:** English recordings are transcribed using Groq's Whisper API, while Hindi/Hinglish recordings use Sarvam AI.
4. **Meeting Analysis:** LangChain pipelines and Groq's GPT-OSS-120B model generate the meeting title, summary, action items, decisions, and open questions.
5. **Transcript Retrieval:** The transcript is divided into smaller chunks. TF-IDF converts the chunks into numerical representations, and cosine similarity retrieves the most relevant content for a user query.
6. **Question Answering:** The retrieved transcript context is passed to the LLM to generate an answer grounded in the meeting content.

## 🧠 Retrieval Architecture

The project initially explored semantic retrieval using **Hugging Face embeddings and ChromaDB**.

For the deployed version, the retrieval layer was optimized to use **TF-IDF vectorization and cosine similarity**. This reduced deployment complexity and resource requirements while retaining transcript-based question answering.

The current implementation uses an in-memory TF-IDF retrieval store built separately for each meeting session.

## 🏗️ Project Structure

```text
ai-meeting-assistant/
│
├── core/
│   ├── extractor.py          # Extract action items, decisions and questions
│   ├── rag_engine.py         # Retrieval-based meeting Q&A
│   ├── summarizer.py         # Meeting title and summary generation
│   ├── transcriber.py        # Whisper and Sarvam transcription
│   └── vector_store.py       # TF-IDF retrieval implementation
│
├── utils/
│   └── audio_processor.py    # Audio conversion and chunking
│
├── app.py                    # Streamlit application
├── main.py                   # Main processing pipeline
├── requirements.txt          # Python dependencies
└── .env                      # Environment variables (create locally)
```

## 🚀 Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/AnujMishra-coder/ai-meeting-assistant.git

cd ai-meeting-assistant
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows**
```bash
venv\Scripts\activate
```

**Linux / macOS**
```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
SARVAM_API_KEY=your_sarvam_api_key
FETCHTRANSCRIPT_API_KEY=your_fetchtranscript_api_key
```

API credentials:

- **Groq:** https://console.groq.com/
- **Sarvam AI:** https://dashboard.sarvam.ai/
- **FetchTranscript:** https://fetchtranscript.com/

Keep your API keys private. Never commit your `.env` file or expose credentials in your source code.

### 5. Install FFmpeg

The application uses FFmpeg through pydub for audio/video processing.

Install FFmpeg and ensure it is available in your system PATH.

### 6. Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

## ☁️ Deployment

The application is deployed using Streamlit Community Cloud.

**[Open Live Application](https://ai-meeting-assistant-aujzpfmjehn5q8wedoifyr.streamlit.app/)**

For deployment, configure the required API keys through Streamlit Secrets rather than uploading your local `.env` file.

The deployed version uses a lightweight TF-IDF retrieval implementation instead of the original ChromaDB and embedding-based prototype to better accommodate free-tier hosting constraints.

## 🔮 Future Improvements

- Add speaker diarization and speaker-wise meeting summaries.
- Improve multilingual transcription and language selection.
- Add downloadable meeting reports in PDF and TXT formats.
- Explore persistent vector storage for longer meeting histories.
- Improve retrieval quality for long and complex conversations.
- Add meeting history and exportable action-item tracking.

## 👨‍💻 Author

**Anuj Mishra**

- **GitHub:** https://github.com/AnujMishra-coder
- **LinkedIn:** https://linkedin.com/in/anujmishra2027

---

If you find this project useful, consider giving the repository a ⭐ on GitHub.

*Built with Python, LangChain, Groq, Whisper, Sarvam AI, and Streamlit.*
