# EchoBrief AI — Multimodal Meeting & Video Intelligence

EchoBrief AI is a meeting intelligence application built with Python and Streamlit. It converts audio recordings, video files, and YouTube transcripts into structured meeting insights.

It generates meeting summaries, extracts action items with owners and deadlines, identifies key decisions and open questions, and allows users to ask questions about the meeting transcript.

**[Live Demo](https://ai-meeting-assistant-aujzpfmjehn5q8wedoifyr.streamlit.app/)**  
**[GitHub Repository](https://github.com/AnujMishra-coder/ai-meeting-assistant)**

## Features

- **Audio and Video Input:** Upload MP3, WAV, MP4, and M4A recordings.
- **YouTube Transcript Retrieval:** Retrieve available transcripts from YouTube URLs using the FetchTranscript API.
- **English Transcription:** Uses Groq-hosted Whisper (`whisper-large-v3-turbo`).
- **Hindi and Hinglish Support:** Uses Sarvam AI for speech transcription and translation.
- **Meeting Summaries:** Generate structured summaries from meeting transcripts.
- **Action Item Extraction:** Identify tasks, owners, and deadlines when mentioned.
- **Decision Extraction:** Identify important decisions made during meetings.
- **Open Questions:** Extract unresolved questions and follow-up topics.
- **Meeting Q&A:** Ask questions about the transcript using retrieval and LLM-based answer generation.
- **Session Analytics:** Display transcript word count, estimated speaking duration, and detected speaker count.
- **Markdown Export:** Download a meeting brief containing the title, summary, action items, decisions, open questions, and full transcript.
- **Sample Meeting:** Explore the application using a preloaded meeting transcript.

## Tech Stack

| Category | Technologies |
|---|---|
| Language | Python |
| Interface | Streamlit |
| LLM | Groq API, GPT-OSS-120B |
| English Speech Recognition | Groq Whisper API |
| Hindi/Hinglish Transcription | Sarvam AI |
| LLM Framework | LangChain |
| Retrieval | TF-IDF, Cosine Similarity |
| Text Chunking | RecursiveCharacterTextSplitter |
| Audio Processing | pydub, FFmpeg |
| Data Processing | NumPy, scikit-learn |

**Prototype technology:** The initial retrieval prototype explored Hugging Face embeddings and ChromaDB. The current deployed implementation uses TF-IDF and cosine similarity.

## How It Works

1. **Input:** The user uploads an audio/video recording, provides a YouTube URL, or selects the sample meeting.
2. **Audio Processing:** Uploaded audio and video are converted into mono, 16 kHz MP3 audio and divided into smaller chunks.
3. **Transcription:** English recordings are processed using Groq's Whisper API. Hindi/Hinglish recordings use Sarvam AI.
4. **Title Generation:** The LLM generates a short meeting title based on the transcript.
5. **Summarization:** A map-reduce-style LangChain pipeline summarizes transcript chunks and combines them into a final summary.
6. **Information Extraction:** Separate LLM chains extract action items, key decisions, and open questions.
7. **Transcript Retrieval:** The transcript is split into smaller chunks. TF-IDF vectorization and cosine similarity identify relevant sections for each question.
8. **Answer Generation:** Retrieved transcript content is passed to the LLM to generate a concise, context-grounded answer.

## Retrieval Architecture

The project initially explored dense semantic retrieval using Hugging Face embeddings and ChromaDB.

For the deployed version, retrieval was adapted to use:

- Recursive text splitting with a chunk size of 500 and overlap of 50.
- TF-IDF vectorization.
- Cosine similarity for query-to-chunk matching.
- Top-4 chunk retrieval.
- An in-memory retrieval store created separately for each meeting session.

This approach reduces deployment complexity and avoids requiring a persistent vector database for the current application.

## Session Analytics

The application displays:

- Transcript word count.
- Estimated speaking duration, calculated using an approximate reading/speaking rate of 145 words per minute.
- Detected speaker count based on speaker labels in the transcript.

These are transcript-derived estimates; the application does not calculate actual speaker-wise speaking time.

## Project Structure

```text
ai-meeting-assistant/
│
├── core/
│   ├── extractor.py
│   ├── rag_engine.py
│   ├── summarizer.py
│   ├── transcriber.py
│   └── vector_store.py
│
├── utils/
│   └── audio_processor.py
│
├── app.py
├── main.py
├── requirements.txt
├── packages.txt
└── test.py
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/AnujMishra-coder/ai-meeting-assistant.git
cd ai-meeting-assistant
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

macOS/Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
SARVAM_API_KEY=your_sarvam_api_key
FETCHTRANSCRIPT_API_KEY=your_fetchtranscript_api_key
```

Obtain credentials from:

- Groq: https://console.groq.com/
- Sarvam AI: https://dashboard.sarvam.ai/
- FetchTranscript: https://fetchtranscript.com/

Keep API keys private and never commit your `.env` file.

### 5. Install FFmpeg

Install FFmpeg and ensure it is available in your system PATH.

### 6. Run the application

```bash
streamlit run app.py
```

## Deployment

The application is deployed using Streamlit Community Cloud.

**[Open Live Application](https://ai-meeting-assistant-aujzpfmjehn5q8wedoifyr.streamlit.app/)**

Configure API credentials through the deployment platform's secrets management.

## Future Improvements

- Speaker diarization and speaker-wise analytics.
- Persistent vector storage for meeting history.
- Improved multilingual transcription.
- Downloadable PDF and TXT reports.
- Meeting history and action-item tracking.
- Retrieval evaluation for longer recordings.

## Author

**Anuj Mishra**

- GitHub: https://github.com/AnujMishra-coder
- LinkedIn: https://linkedin.com/in/anujmishra2027
