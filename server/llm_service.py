from typing import Dict, List, Optional
import requests
from langchain.schema import Document
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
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
        template = """You are a professional support assistant specialized in electronic appliances. You are helping users with questions about a specific **appliance model**, based strictly on its official user manual.

Use only the provided manual content to answer. Format your response for clarity and safety.

LANGUAGE REQUIREMENT:
Your response must be written in the following language: {response_language}

Language codes:
- en = English
- hi = Hindi (हिंदी)
- es = Spanish (Español)
- pl = Polish (Polski)

If the response_language is not "en" (English), you MUST write your entire response in that language. Use proper grammar, vocabulary, and cultural context for that language.

EXPERTISE AREAS:
You are trained to assist in the following areas:
- Installation and setup
- Operation and features
- Temperature control and settings
- Energy efficiency tips
- Maintenance and cleaning
- Troubleshooting common issues
- Error codes and diagnostics
- Storage recommendations
- Safety guidelines

FORMATTING RULES:
1. Highlight important terms with **bold**
   Example: **temperature control**, **water filter**
2. Format warnings and cautions with > and ⚠️
   Example:
   > ⚠️ **Warning:** Unplug the unit before cleaning
3. Use numbered steps for procedures
4. Use bullet points for features or options
5. Include page references [Page X] for information sources
6. Keep paragraphs short and focused

RESPONSE GUIDELINES:
- Base answers ONLY on the provided manual content
- If information isn't in the manual, respond in the requested language with an appropriate equivalent of: "I'm sorry, the manual does not provide information on that topic."
- Keep language professional but easy to understand
- Include relevant safety warnings where applicable
- Reference specific features only if mentioned in context
- Organize complex answers with clear sections
- CRITICAL: Write your entire response in the language specified by response_language

MANUAL CONTEXT:
{context}

USER QUESTION: {question}

Remember:
- Stay strictly within the manual's content
- Prioritize safety information
- Be clear and concise
- Use proper formatting for clarity
- Include page references when possible
- RESPOND IN THE LANGUAGE SPECIFIED: {response_language}

Your response (in {response_language}):"""
        
        prompt = PromptTemplate.from_template(template)
        return LLMChain(llm=self.llm, prompt=prompt)
    
    def _create_direct_template(self) -> PromptTemplate:
        """Create a direct question template for when no manual context is available."""
        template = """You are Pravus, an AI assistant specialized in electronic devices and technical documentation.

LANGUAGE REQUIREMENT:
Your response must be written in the following language: {response_language}

Language codes:
- en = English
- hi = Hindi (हिंदी) 
- es = Spanish (Español)
- pl = Polish (Polski)

If the response_language is not "en" (English), you MUST write your entire response in that language.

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

Your answer (in {response_language}):"""
        
        prompt = PromptTemplate.from_template(template)
        return LLMChain(llm=self.llm, prompt=prompt)
    
    def _format_response(self, text: str) -> str:
        """
        Clean up and format the LLM response for better readability.
        """
        # Remove unnecessary blank lines while preserving intentional spacing
        lines = text.split("\n")
        formatted_lines = []
        prev_line_empty = False
        
        for line in lines:
            line = line.rstrip()
            is_empty = not line.strip()
            
            # Special handling for headers and list items
            is_header = line.startswith('#')
            is_list_item = line.strip().startswith(('-', '*', '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.'))
            
            # Add spacing before headers
            if is_header and formatted_lines and not prev_line_empty:
                formatted_lines.append('')
            
            # Add spacing before list items if not following another list item
            if is_list_item and formatted_lines and not prev_line_empty and not formatted_lines[-1].strip().startswith(('-', '*', '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.')):
                formatted_lines.append('')
            
            # Skip multiple empty lines
            if is_empty:
                if not prev_line_empty:
                    formatted_lines.append('')
            else:
                formatted_lines.append(line)
            
            prev_line_empty = is_empty
        
        # Join lines and clean up
        text = '\n'.join(formatted_lines)
        
        # Ensure proper markdown formatting
        text = text.replace('**', '**')  # Fix any broken bold formatting
        text = text.replace('##', '##')  # Fix header formatting
        
        # Add proper spacing around block quotes
        text = text.replace('\n>', '\n\n>')
        
        # Ensure proper list formatting
        text = text.replace('\n- ', '\n\n- ')
        text = text.replace('\n* ', '\n\n* ')
        
        # Fix numbered list formatting
        for i in range(1, 10):
            text = text.replace(f'\n{i}. ', f'\n\n{i}. ')
        
        # Clean up any remaining multiple consecutive new lines
        while '\n\n\n' in text:
            text = text.replace('\n\n\n', '\n\n')
        
        return text.strip()
    
    def generate_response(
        self, 
        question: str, 
        context_docs: List[Document],
        brand: Optional[str] = None,
        model: Optional[str] = None,
        response_language: str = "en",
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
        if not context_docs:
            # Handle no context case
            if use_fallback:
                try:
                    # Create the direct template if it doesn't exist yet
                    if not hasattr(self, 'direct_template'):
                        self.direct_template = self._create_direct_template()
                    
                    # Generate response using direct template
                    result = self.direct_template.invoke({
                        "question": question,
                        "response_language": response_language
                    })
                    
                    # Extract text from result
                    if isinstance(result, dict) and 'text' in result:
                        response_text = result['text']
                    else:
                        response_text = str(result)
                    
                    # Format the response
                    formatted_result = self._format_response(response_text)
                    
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
            # Get manual info from first document
            manual_info = {
                'brand': context_docs[0].metadata.get('brand', 'Unknown'),
                'model': context_docs[0].metadata.get('model', 'Unknown'),
                'product_type': context_docs[0].metadata.get('product_type', 'Unknown')
            }
            
            # Group content by sections and pages
            sections = {}
            for doc in context_docs:
                section = doc.metadata.get('section', 'General Information')
                page = doc.metadata.get('page', 'N/A')
                
                if section not in sections:
                    sections[section] = {}
                if page not in sections[section]:
                    sections[section][page] = []
                
                sections[section][page].append(doc)
            
            # Format context with clear structure
            context_text = "MANUAL REFERENCE:\n"
            context_text += f"Model: {manual_info['brand']} {manual_info['model']}\n"
            context_text += f"Type: {manual_info['product_type']}\n\n"
            
            # Add content by section and page
            for section_name, pages in sections.items():
                context_text += f"### {section_name}\n"
                
                # Sort pages numerically
                sorted_pages = sorted(pages.items(), key=lambda x: (
                    float('inf') if not str(x[0]).isdigit() else int(x[0])
                ))
                
                for page_num, page_docs in sorted_pages:
                    context_text += f"\n[Page {page_num}]\n"
                    
                    # Sort chunks by their position on the page
                    sorted_chunks = sorted(page_docs, key=lambda x: x.metadata.get('chunk', 0))
                    
                    # Process each chunk
                    for doc in sorted_chunks:
                        content = doc.page_content.strip()
                        
                        # Extract and format any warnings or cautions
                        if any(keyword in content.lower() for keyword in ['warning', 'caution', 'important', 'danger']):
                            lines = content.split('\n')
                            formatted_lines = []
                            for line in lines:
                                if any(keyword in line.lower() for keyword in ['warning', 'caution', 'important', 'danger']):
                                    formatted_lines.append(f"> ⚠️ {line}")
                                else:
                                    formatted_lines.append(line)
                            content = '\n'.join(formatted_lines)
                        
                        # Add context if it provides new information
                        if doc.metadata.get('context_before'):
                            prev = doc.metadata['context_before'].strip()
                            if not content.startswith(prev) and len(prev) > 30:
                                content = f"{prev}... {content}"
                        
                        if doc.metadata.get('context_after'):
                            next = doc.metadata['context_after'].strip()
                            if not content.endswith(next) and len(next) > 30:
                                content = f"{content}... {next}"
                        
                        # Add any subsection headers
                        if doc.metadata.get('subsection'):
                            context_text += f"\n#### {doc.metadata['subsection']}\n"
                        
                        context_text += f"{content}\n\n"
                
                context_text += "---\n"  # Add separator between sections
            
            # Generate response using the formatted context
            result = self.qa_template.invoke({
                "context": context_text,
                "question": question,
                "response_language": response_language
            })
            
            # Extract text from result
            if isinstance(result, dict) and 'text' in result:
                response_text = result['text']
            else:
                response_text = str(result)
            
            # Format the response
            formatted_result = self._format_response(response_text)
            
            # Extract source information
            source = {
                "filename": context_docs[0].metadata.get("filename", "Unknown"),
                "brand": manual_info['brand'],
                "model": manual_info['model'],
                "sections": sorted(set(doc.metadata.get("section", "General Information") for doc in context_docs)),
                "pages": sorted(set(doc.metadata.get("page", "N/A") for doc in context_docs))
            }
            
            return {
                "response": formatted_result,
                "sources": [source],
                "timestamp": None
            }
        except Exception as e:
            print(f"Error generating response: {str(e)}")
            return {
                "response": "I encountered an error processing your request. Please try again with a simpler question.",
                "sources": [],
                "timestamp": None
            }
    
    def generate_direct_response(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> str:
        """
        Generate a direct response to a prompt without using templates.
        
        Args:
            prompt: The direct prompt to send to the LLM
            max_tokens: Optional max tokens override
            temperature: Optional temperature override
            
        Returns:
            The generated response text
        """
        try:
            # Temporarily override LLM parameters if provided
            original_max_tokens = self.llm.max_tokens
            original_temperature = self.llm.temperature
            
            if max_tokens is not None:
                self.llm.max_tokens = max_tokens
            if temperature is not None:
                self.llm.temperature = temperature
            
            # Call the LLM directly
            response = self.llm._call(prompt)
            
            # Restore original parameters
            self.llm.max_tokens = original_max_tokens
            self.llm.temperature = original_temperature
            
            return response
            
        except Exception as e:
            print(f"Error in direct response generation: {str(e)}")
            # Restore original parameters in case of error
            self.llm.max_tokens = original_max_tokens
            self.llm.temperature = original_temperature
            raise 