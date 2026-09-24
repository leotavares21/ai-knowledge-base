"use client";

import { useState, useRef, FormEvent } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import { Upload, Send, Loader2 } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    const file = e.target.files[0];
    const formData = new FormData();
    formData.append("file", file);

    setFileName(file.name);
    setUploading(true);
    try {
      const res = await fetch("http://localhost:8000/api/upload", {
        method: "POST",
        body: formData,
        // Cabeçalho X-API-Key removido
      });

      if (!res.ok) throw new Error("Upload error");
      alert("Arquivo enviado e processado com sucesso!");
    } catch (error) {
      console.error("Upload failed:", error);
      alert("Falha ao enviar o arquivo.");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleSendMessage = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userQuery = input.trim();
    const userMessage: Message = { role: "user", content: userQuery };

    setMessages((prev) => [
      ...prev,
      userMessage,
      { role: "assistant", content: "" },
    ]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          // Cabeçalho X-API-Key removido
        },
        body: JSON.stringify({ message: userQuery, session_id: "default" }),
      });

      if (!response.body) throw new Error("ReadableStream não suportado.");

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");

      let assistantResponse = "";
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true }).replace(/\r/g, "");
        const lines = buffer.split("\n");

        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data:")) {
            const dataText = line.startsWith("data: ")
              ? line.slice(6)
              : line.slice(5);

            if (!dataText || dataText === "[END]") continue;

            assistantResponse += dataText;

            setMessages((prev) => {
              const newMessages = [...prev];
              newMessages[newMessages.length - 1].content = assistantResponse;
              return newMessages;
            });
          }
        }
      }

      const cleanBuffer = buffer.replace(/\r/g, "");
      if (cleanBuffer.startsWith("data:")) {
        const dataText = cleanBuffer.startsWith("data: ")
          ? cleanBuffer.slice(6)
          : cleanBuffer.slice(5);

        if (dataText && dataText !== "[END]") {
          assistantResponse += dataText;
          setMessages((prev) => {
            const newMessages = [...prev];
            newMessages[newMessages.length - 1].content = assistantResponse;
            return newMessages;
          });
        }
      }
    } catch (error) {
      console.error("Chat error:", error);
      setMessages((prev) => {
        const newMessages = [...prev];
        newMessages[newMessages.length - 1].content =
          "Ocorreu um erro ao gerar a resposta. Verifique a conexão com o backend.";
        return newMessages;
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-gray-900 text-gray-100">
      <aside className="w-64 bg-gray-800 p-4 flex flex-col gap-4 border-r border-gray-700">
        <h1 className="text-xl font-bold">RAG Chat</h1>
        <button
          onClick={() => fileInputRef.current?.click()}
          className="flex items-center justify-center gap-2 bg-blue-600 p-2.5 rounded hover:bg-blue-700 transition-colors font-medium"
          disabled={uploading}
        >
          {uploading ? (
            <Loader2 className="animate-spin h-5 w-5" />
          ) : (
            <Upload className="h-5 w-5" />
          )}
          {uploading ? "Enviando..." : "Upload PDF"}
        </button>
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileUpload}
          className="hidden"
          accept=".pdf"
        />
        <p className="text-sm line-clamp-2">{fileName}</p>
      </aside>

      <main className="flex-1 flex flex-col">
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.map((m, i) => (
            <div
              key={i}
              className={`p-4 rounded-lg max-w-3xl ${
                m.role === "user"
                  ? "bg-blue-600/20 border border-blue-500/30 ml-auto"
                  : "bg-gray-800 border border-gray-700"
              }`}
            >
              <div className="text-xs font-semibold text-gray-400 mb-1">
                {m.role === "user" ? "Você" : "Assistente"}
              </div>
              <div className="prose prose-invert max-w-none">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  rehypePlugins={[rehypeHighlight]}
                >
                  {m.content ||
                    (m.role === "assistant" && isLoading ? "..." : "")}
                </ReactMarkdown>
              </div>
            </div>
          ))}
        </div>

        <form
          onSubmit={handleSendMessage}
          className="p-4 border-t border-gray-700 flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            className="flex-1 bg-gray-800 p-2.5 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
            placeholder="Digite sua mensagem..."
            disabled={isLoading}
          />
          <button
            type="submit"
            className="bg-blue-600 px-4 py-2.5 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors flex items-center justify-center"
            disabled={isLoading || !input.trim()}
          >
            {isLoading ? (
              <Loader2 className="animate-spin h-5 w-5" />
            ) : (
              <Send className="h-5 w-5" />
            )}
          </button>
        </form>
      </main>
    </div>
  );
}