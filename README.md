# 📄 RAG PDF Chatbot

![Next.js](https://img.shields.io/badge/Next.js-black?style=for-the-badge&logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-FFFFFF?style=for-the-badge&logo=chainlink&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)

Uma aplicação full-stack que implementa a arquitetura **RAG (Retrieval-Augmented Generation)**. Este sistema permite que os usuários façam o upload de documentos PDF e interajam com o conteúdo por meio de um chat inteligente. A IA utiliza o documento como base de conhecimento para responder às perguntas com precisão.

## ✨ Funcionalidades

* **Upload de Documentos:** Processamento e extração de texto de arquivos PDF.
* **Embeddings & Vetorização:** Transformação de texto em vetores de alta dimensionalidade armazenados no banco de dados vetorial (Qdrant).
* **Chat Contextual (Memória):** O bot lembra do histórico da conversa para perguntas de acompanhamento.
* **Respostas em Tempo Real (Streaming):** Interface responsiva utilizando *Server-Sent Events (SSE)* para gerar respostas como no ChatGPT.
* **Renderização Markdown:** Suporte completo a formatação de texto e blocos de código na interface do usuário.

## 🛠️ Tecnologias Utilizadas

**Frontend:**
* [Next.js](https://nextjs.org/) / React (App Router ou Pages)
* [Tailwind CSS](https://tailwindcss.com/)
* `react-markdown` e `lucide-react` para UI

**Backend:**
* [FastAPI](https://fastapi.tiangolo.com/) (API REST e Streaming SSE)
* [LangChain](https://python.langchain.com/) (Orquestração de RAG e Prompts)
* [Qdrant](https://qdrant.tech/) (Banco de Dados Vetorial)
* LLM e Embeddings (Integração configurável via Groq/OpenAI)

## ⚙️ Como Funciona

1. **Ingestão:** O PDF é enviado, dividido em pequenos pedaços (*chunks*), convertido em vetores espaciais matemáticos (embeddings) e salvo no Qdrant.
2. **Busca (Retrieval):** Quando o usuário faz uma pergunta, a pergunta é transformada em vetor e o sistema busca os *chunks* do PDF que possuem maior Similaridade de Cosseno com a pergunta.
3. **Geração (Generation):** O LLM recebe a pergunta, o histórico da conversa e os trechos do PDF recuperados para formular uma resposta precisa baseada **apenas** no documento.

## 🎬 Demonstração

![MediaSense Demo](https://github.com/user-attachments/assets/4e70ea5d-ef04-45f8-880a-8952620fe9fb)

## 🚀 Como Executar o Projeto Localmente

### Pré-requisitos
* Node.js v18+
* Python 3.9+
* Qdrant rodando localmente (via Docker) ou Qdrant Cloud.

### 1. Configurando o Backend (FastAPI)

```bash
# Navegue até a pasta do backend
cd backend

# Crie um ambiente virtual
python -m venv venv
source venv/bin/activate  # No Windows: venv\Scripts\activate

# Instale as dependências
pip install -r requirements.txt
