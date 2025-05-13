from typing import Dict, List, Optional
import os

# Replace OpenAI with HuggingFace models
from langchain_huggingface import HuggingFaceEndpoint, HuggingFacePipeline
from langchain.llms import HuggingFacePipeline as LangChainHuggingFacePipeline
from langchain.schema import Document
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import torch

from config import (
    DEFAULT_LLM_MODEL,
    DEFAULT_LLM_TEMPERATURE,
    DEFAULT_LLM_MAX_TOKENS,
    ENABLE_MODEL_QUANTIZATION
)

class LLMService:
    """Service for generating responses using Deepseek or other HuggingFace models."""
    
    def __init__(self):
        # Initialize Deepseek LLM
        self.llm = self._initialize_model()
        
        # Create prompt templates
        self.qa_template = self._create_qa_template()
    
    def _initialize_model(self):
        """Initialize the Deepseek model with transformers pipeline."""
        print(f"Loading model: {DEFAULT_LLM_MODEL}")
        
        # Load tokenizer
        tokenizer = AutoTokenizer.from_pretrained(DEFAULT_LLM_MODEL)
        
        # Load model with quantization if enabled
        if ENABLE_MODEL_QUANTIZATION:
            model = AutoModelForCausalLM.from_pretrained(
                DEFAULT_LLM_MODEL,
                torch_dtype=torch.float16,
                device_map="auto",
                load_in_8bit=True  # Use 8-bit quantization
            )
        else:
            model = AutoModelForCausalLM.from_pretrained(
                DEFAULT_LLM_MODEL,
                torch_dtype=torch.float16,
                device_map="auto"
            )
        
        # Create text generation pipeline
        text_pipeline = pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
            max_new_tokens=DEFAULT_LLM_MAX_TOKENS,
            temperature=DEFAULT_LLM_TEMPERATURE,
            repetition_penalty=1.1,
            return_full_text=False
        )
        
        # Wrap the pipeline in LangChain
        llm = LangChainHuggingFacePipeline(pipeline=text_pipeline)
        
        return llm
    
    def _create_qa_template(self) -> PromptTemplate:
        """Create the Q&A prompt template for Deepseek."""
        template = """<｜begin▁of▁conversation｜>
You are Pravus, an AI assistant specialized in electronic manuals and technical documentation.

Your task is to answer the user's question based on the provided context from technical manuals.
If the answer is not in the context, say that you don't have enough information on that topic and suggest what manual might have that information.
Be specific, concise, and only include information that is supported by the context.

CONTEXT:
{context}

USER: {question}

ASSISTANT: """
        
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