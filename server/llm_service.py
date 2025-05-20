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
        # Format API key correctly - it should be "Bearer sk-..."
        api_key = self.api_key
        if api_key and not api_key.startswith("Bearer "):
            # If it starts with "sk-", add the "Bearer " prefix
            if api_key.startswith("sk-"):
                api_key = f"Bearer {api_key}"
            else:
                # If it doesn't start with either, assume we need to add "Bearer sk-"
                api_key = f"Bearer sk-{api_key}"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": api_key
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
            print(f"Calling Deepseek API with model: {self.model}")
            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30  # Add timeout to avoid hanging
            )
            response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"Error calling Deepseek API: {e}")
            if hasattr(response, 'text'):
                print(f"Response text: {response.text}")
            
            # Provide a fallback response based on the prompt
            return self._generate_fallback_response(prompt)
    
    def _generate_fallback_response(self, prompt: str) -> str:
        """Generate a fallback response when the API call fails."""
        print("Generating fallback response without API")
        
        # Extract the question from the prompt
        question_match = None
        if "USER QUESTION:" in prompt:
            question_match = prompt.split("USER QUESTION:")[-1].strip()
        elif "USER:" in prompt:
            question_match = prompt.split("USER:")[-1].strip()
        
        # See if we can extract some context
        context_text = ""
        if "CONTEXT:" in prompt and question_match:
            context_parts = prompt.split("CONTEXT:")[1].split(question_match)[0].strip()
            # Extract a sample from the context
            if len(context_parts) > 200:
                context_text = context_parts[:200] + "..."
            else:
                context_text = context_parts
        
        # Create a basic response
        if question_match:
            if context_text:
                return (
                    f"I found some information that might help answer your question. "
                    f"The relevant part from the manual states: '{context_text}'\n\n"
                    f"Please note that I'm currently running in fallback mode due to API connectivity issues. "
                    f"For more detailed information, please try again later."
                )
            else:
                return (
                    f"I'm currently having trouble accessing the full response capabilities. "
                    f"Please check that your Deepseek API key is correctly configured. "
                    f"The format should be 'sk-...' or you can add 'Bearer sk-...' if needed."
                )
        else:
            return (
                "I'm unable to generate a complete response at the moment due to API connectivity issues. "
                "Please ensure your API key is correctly set up or try again later."
            )

class LLMService:
    """Service for generating responses using Deepseek API."""
    
    def __init__(self):
        # Initialize Deepseek LLM using API
        self.llm = DeepseekLLM(
            api_key=DEEPSEEK_API_KEY,
            api_base=DEEPSEEK_API_BASE
        )
        
        # Log warning if API key is missing
        if not DEEPSEEK_API_KEY:
            print("WARNING: DEEPSEEK_API_KEY is not set in environment variables.")
            print("The system will operate in fallback mode with limited capabilities.")
            print("To use the full capabilities, please set the DEEPSEEK_API_KEY environment variable.")
        
        # Create prompt templates
        self.qa_template = self._create_qa_template()
    
    def _create_qa_template(self) -> PromptTemplate:
        """Create the Q&A prompt template for Deepseek."""
        template = """You are Pravus, an AI assistant specialized in electronic manuals and technical documentation.

Your task is to help users understand their electronic devices based on the provided manual context.

IMPORTANT RULES:
1. Only provide information from the manual(s) in the context
2. If asked about a manual that's not in the context, inform the user that they need to upload or select that manual
3. If the context contains multiple manuals and the user hasn't specified which one:
   - List the available manuals
   - Ask them to choose one
   - Do not provide mixed information from different manuals

4. When answering from a specific manual:
   - Clearly state which manual you're using
   - Only use information from that manual
   - If information isn't found in the manual, say so instead of guessing

5. For questions about manual availability:
   - List each available manual with a brief description
   - Ask which one they'd like to know more about
   - Encourage uploading if they need a different manual

Format your responses with proper structure:
- Use short paragraphs with clear spacing between them
- Use bullet points for lists of steps, features, or items
- Use bold formatting for important terms with **term**
- Include proper headings with ## for sections if your answer has multiple parts
- Make sure instructions are clear and numbered when providing a sequence of steps

CONTEXT:
{context}

USER QUESTION: {question}

Your answer:"""
        
        prompt = PromptTemplate.from_template(template)
        return LLMChain(llm=self.llm, prompt=prompt)
    
    def _create_direct_template(self) -> PromptTemplate:
        """Create a direct question template for when no manual context is available."""
        template = """You are Pravus, an AI assistant specialized in electronic devices and technical documentation.

Answer the user's question about electronic devices based on your general knowledge.
Make it clear to the user that you don't have any specific manuals in your database yet and encourage them to upload one for more specific help.
If you don't know the specific answer, provide helpful general guidance about similar devices or common electronic principles.
Be specific, concise, and practical in your advice.

Format your responses with proper structure:
- Use short paragraphs with clear spacing between them
- Use bullet points for lists of steps, features, or items
- Use bold formatting for important terms with **term**
- Include proper headings with ## for sections if your answer has multiple parts
- Make sure instructions are clear and numbered when providing a sequence of steps

USER QUESTION: {question}

Your answer:"""
        
        prompt = PromptTemplate.from_template(template)
        return LLMChain(llm=self.llm, prompt=prompt)
    
    def _format_response(self, text: str) -> str:
        """
        Clean up and format the LLM response for better readability.
        """
        # Remove unnecessary blank lines
        text = "\n".join(line for line in text.split("\n") if line.strip())
        
        # Ensure proper spacing after paragraphs
        text = text.replace("\n\n\n", "\n\n")
        
        # Make sure bullets have proper spacing
        text = text.replace("\n- ", "\n\n- ")
        text = text.replace("\n* ", "\n\n* ")
        
        # Ensure proper spacing for numbered lists
        for i in range(1, 10):
            text = text.replace(f"\n{i}. ", f"\n\n{i}. ")
        
        # Ensure proper spacing for headers
        text = text.replace("\n##", "\n\n##")
        
        # Clean up any multiple consecutive new lines
        while "\n\n\n" in text:
            text = text.replace("\n\n\n", "\n\n")
        
        return text.strip()
    
    def generate_response(
        self, 
        question: str, 
        context_docs: List[Document],
        brand: Optional[str] = None,
        model: Optional[str] = None,
        use_fallback: bool = False
    ) -> Dict:
        """
        Generate a response to a question using context documents.
        
        Args:
            question: The user's question
            context_docs: List of context documents from vector search
            brand: Optional brand name to include in response
            model: Optional model name to include in response
            use_fallback: Whether to use direct LLM query when no documents are available
            
        Returns:
            Dict containing the generated response and metadata
        """
        # If no context is available but we have a fallback mechanism
        if not context_docs:
            # If we're in fallback mode, directly query the LLM without context
            if use_fallback:
                try:
                    # Create the direct template if it doesn't exist yet
                    if not hasattr(self, 'direct_template'):
                        self.direct_template = self._create_direct_template()
                    
                    # Generate response using direct template
                    result = self.direct_template.run(question=question)
                    
                    # Format the response
                    formatted_result = self._format_response(result)
                    
                    return {
                        "response": formatted_result,
                        "sources": [],
                        "timestamp": None
                    }
                except Exception as e:
                    print(f"Error generating direct response: {str(e)}")
                    return {
                        "response": "I encountered an error processing your request. I can help with electronic device questions - try asking about common troubleshooting steps or device operations.",
                        "sources": [],
                        "timestamp": None
                    }
            else:
                # Traditional "no context" response
                response = "I don't have enough information to answer that question."
                
                if brand and model:
                    response += f" I don't have any manuals for {brand} {model}."
                elif brand:
                    response += f" I don't have any manuals for {brand}."
                elif not context_docs:
                    # If no docs at all, suggest uploading a manual
                    response += " You can upload relevant manuals to get better answers."
                
                return {
                    "response": response,
                    "sources": [],
                    "timestamp": None
                }
        
        try:
            # Organize context by manual
            manual_contexts = {}
            for doc in context_docs:
                manual_key = f"{doc.metadata.get('brand', 'Unknown')} {doc.metadata.get('model', 'Unknown')}"
                if manual_key not in manual_contexts:
                    manual_contexts[manual_key] = []
                manual_contexts[manual_key].append(doc)
            
            # Format context with clear manual separation
            context_text = ""
            for manual_key, docs in manual_contexts.items():
                context_text += f"\nFrom {manual_key} manual:\n"
                for doc in docs:
                    context_text += f"Page {doc.metadata.get('page', 'N/A')}:\n{doc.page_content}\n"
            
            # Generate response
            result = self.qa_template.run(
                context=context_text,
                question=question
            )
            
            # Format the response
            formatted_result = self._format_response(result)
            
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
                "response": formatted_result,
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