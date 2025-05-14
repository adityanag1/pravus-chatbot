from typing import Dict, List, Optional
import os
import requests
import json

from langchain.schema import Document
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.llms import BaseLLM
from langchain.callbacks.manager import CallbackManagerForLLMRun
from langchain.llms.base import LLM

from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_API_BASE,
    DEFAULT_LLM_MODEL,
    DEFAULT_LLM_TEMPERATURE,
    DEFAULT_LLM_MAX_TOKENS
)

class DeepseekLLM(LLM):
    """Custom LLM for Deepseek API."""
    
    api_key: str
    api_base: str
    model: str = DEFAULT_LLM_MODEL
    temperature: float = DEFAULT_LLM_TEMPERATURE
    max_tokens: int = DEFAULT_LLM_MAX_TOKENS
    
    @property
    def _llm_type(self) -> str:
        return "deepseek_api"
    
    def _call(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs,
    ) -> str:
        """Call the Deepseek API."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }
        
        if stop:
            payload["stop"] = stop
        
        try:
            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"Error calling Deepseek API: {e}")
            if hasattr(response, 'text'):
                print(f"Response text: {response.text}")
            return "I encountered an error processing your request. Please try again later."

class LLMService:
    """Service for generating responses using Deepseek API."""
    
    def __init__(self):
        # Initialize Deepseek LLM using API
        self.llm = DeepseekLLM(
            api_key=DEEPSEEK_API_KEY,
            api_base=DEEPSEEK_API_BASE
        )
        
        # Create prompt templates
        self.qa_template = self._create_qa_template()
    
    def _create_qa_template(self) -> PromptTemplate:
        """Create the Q&A prompt template for Deepseek."""
        template = """You are Pravus, an AI assistant specialized in electronic manuals and technical documentation.

Your task is to answer the user's question based on the provided context from technical manuals.
If the answer is not in the context, say that you don't have enough information on that topic and suggest what manual might have that information.
Be specific, concise, and only include information that is supported by the context.

CONTEXT:
{context}

USER QUESTION: {question}

Your answer:"""
        
        prompt = PromptTemplate.from_template(template)
        return LLMChain(llm=self.llm, prompt=prompt)
    
    def generate_response(
        self, 
        question: str, 
        context_docs: List[Document],
        brand: Optional[str] = None,
        model: Optional[str] = None
    ) -> Dict:
        """
        Generate a response to a question using context documents.
        
        Args:
            question: The user's question
            context_docs: List of context documents from vector search
            brand: Optional brand name to include in response
            model: Optional model name to include in response
            
        Returns:
            Dict containing the generated response and metadata
        """
        # Format context from documents
        context_text = "\n\n".join([
            f"From {doc.metadata.get('brand', 'Unknown')} {doc.metadata.get('model', 'Unknown')} manual, page {doc.metadata.get('page', 'N/A')}:\n{doc.page_content}"
            for doc in context_docs
        ])
        
        # If no context is available
        if not context_text:
            response = "I don't have enough information to answer that question. Please upload a relevant manual."
            if brand:
                response += f" I don't have any manuals for {brand}"
                if model:
                    response += f" {model}"
                response += "."
            
            return {
                "response": response,
                "sources": [],
                "timestamp": None
            }
        
        try:
            # Generate response
            result = self.qa_template.run(
                context=context_text,
                question=question
            )
            
            # Extract source information
            sources = []
            for doc in context_docs:
                source = {
                    "filename": doc.metadata.get("filename", "Unknown"),
                    "brand": doc.metadata.get("brand", "Unknown"),
                    "model": doc.metadata.get("model", "Unknown"),
                    "page": doc.metadata.get("page", "N/A")
                }
                if source not in sources:
                    sources.append(source)
            
            return {
                "response": result,
                "sources": sources,
                "timestamp": None
            }
        except Exception as e:
            print(f"Error generating response: {str(e)}")
            return {
                "response": "I encountered an error processing your request. Please try again with a simpler question.",
                "sources": [],
                "timestamp": None
            } 