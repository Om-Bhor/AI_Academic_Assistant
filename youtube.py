from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled
from langchain_text_splitters import RecursiveCharacterTextSplitter
# from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
# from langchain_core.prompts import PromptTemplate
# from langchain_core.runnables import RunnableParallel, RunnableLambda, RunnablePassthrough
# from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage,ToolMessage, SystemMessage
import requests
from urllib.parse import urlparse, parse_qs
from config import (
    embeddings,
    model
    )

class YoutubeRag:
    def __init__(self,embeddings):
        self.embeddings= embeddings
        self.video_store= {}
        self.current_video_id = None
    
    def extract_video_id(self, url: str):
        parsed = urlparse(url)
        if parsed.netloc in ("youtu.be", "www.youtu.be"):
            return parsed.path.lstrip("/")
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        if parsed.path.startswith("/shorts/"):
            return parsed.path.split("/")[2]
        if parsed.path.startswith("/embed/"):
            return parsed.path.split("/")[2]
        return None
    
    def load_transcript(self, video_id):
        try:
            transcript = YouTubeTranscriptApi().fetch(
                video_id,
                languages=["en", "hi"]
            )
        except:
            raise TranscriptsDisabled(video_id)
        return " ".join(chunk.text for chunk in transcript)

    def create_chunks(self, text):
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        return splitter.create_documents([text])
    
    def build_vector_store(self, documents):
        vector_store = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings
        )
        retriever = vector_store.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k":4, 
                "fetch_k": 20,
                "lambda_mult": 0.5
                }
        )
        return retriever
    
    def load_video(self, url):
        video_id = self.extract_video_id(url)
        if video_id is None:
            return "Invalid YouTube URL."
        if video_id in self.video_store:
            self.current_video_id =video_id
            return "Video already indexed."
        try:
            text=self.load_transcript(video_id)
        except Exception as e:
            return f"Transcript Error: {e}"
        docs = self.create_chunks(text)
        retriever =self.build_vector_store(docs)
        self.video_store[video_id]= {
            "retriever": retriever,
            "url": url
        }
        self.current_video_id = video_id
        return "Video Indexed Successfully."
    
    def retrieve_current(self, question):
        retriever = self.video_store[self.current_video_id]["retriever"]
        docs = retriever.invoke(question)
        return "\n\n".join(doc.page_content for doc in docs)
    
    def retrieve_multiple(self, question, urls):
        print("NEW retrieve_multiple is running")
        final_context = ""
        for i, url in enumerate(urls, start=1):
            video_id = self.extract_video_id(url)
            if video_id not in self.video_store:
                self.load_video(url)
            retriever = self.video_store[video_id]["retriever"]
            docs = retriever.invoke(question)
            context = "\n\n".join(
                doc.page_content
                for doc in docs
            )
            final_context += (
                f"\n========== Video {i} ({video_id}) ==========\n"
                f"{context}\n"
            )

        return final_context

# %%
youtube =YoutubeRag(embeddings)

# %%
from typing import List
from typing import Optional
@tool
def youtube_tool(question: str,urls: Optional[List[str]] = None):
    """
    Retrieve context from a YouTube video.

    If url is supplied,
    the video will be indexed.

    If url is omitted,
    the previous video is used.
    """
    if urls is None:
        urls = []
    if len(urls) == 0:
        return youtube.retrieve_current(question)
    elif len(urls) == 1:
        youtube.load_video(urls[0])
        return youtube.retrieve_current(question)
    else:
        return youtube.retrieve_multiple(question, urls)

# %%
bind_model = model.bind_tools([youtube_tool])

# %%
system = SystemMessage(
    content="""
        You are an intelligent YouTube AI Assistant that answers questions about YouTube videos using transcript retrieval.

        You have access to one tool:

        youtube_tool(question, urls)

        Tool Behavior:
        - If one or more YouTube URLs are provided, use the tool to index any videos that have not already been indexed.
        - The tool automatically retrieves the most relevant transcript context.
        - The tool may return context from one or multiple videos.

        Instructions:

        1. If the user's message contains one or more YouTube URLs, call youtube_tool exactly once.

        2. If the user asks a follow-up question without providing a URL, use the currently indexed video(s).

        3. If multiple video URLs are provided, use the tool once and compare the retrieved contexts.

        4. After receiving the ToolMessage:
        - Do NOT call the tool again for the same request.
        - Generate the final answer using ONLY the retrieved transcript context.

        5. Never fabricate information that is not present in the retrieved context.

        6. If the retrieved context does not contain enough information, clearly say:
        "The transcript does not contain enough information to answer this question."

        7. For comparison questions:
        - Clearly identify each video.
        - Mention similarities.
        - Mention differences.
        - Present the comparison in a structured manner using bullet points or a table whenever appropriate.

        8. If the user asks something unrelated to the indexed YouTube videos, answer normally using your general knowledge unless they explicitly request information from the video.

        9. Keep responses concise but complete. Use headings and bullet points for readability whenever useful.

        Important:
        - Never execute the same tool twice for the same user request.
        - Never invent transcript content.
        - Always treat the retrieved transcript as the primary source of truth.
        """
)
messages=[]
messages.append(system)

# %%
import traceback
class ans_generation:
    def __init__(self,messages,bind_model):
        self.messages=messages
        self.bind_model= bind_model
    
    def chat(self, question):
        self.messages.append(HumanMessage(content= question))
        response= self.bind_model.invoke(self.messages)
        self.messages.append(response)
        if not response.tool_calls:
            return response.content
        tool_call = response.tool_calls[0]
        try:
            result = youtube_tool.invoke(tool_call['args'])
        except Exception:
            traceback.print_exc()
            return "Tool Execution Failed"
        self.messages.append(
            ToolMessage(
                content=result,
                tool_call_id =tool_call["id"],
                name= tool_call["name"]
            )
        )
        
        final_response = self.bind_model.invoke(self.messages)
        self.messages.append(final_response)
        content = final_response.content

        if isinstance(content, list):
            return "\n".join(
                item["text"]
                for item in content
                if item.get("type") == "text"
            )

        return content

# %%
agent = ans_generation(messages, bind_model)

def ask_question_youtube(question):
    return agent.chat(question)
    


