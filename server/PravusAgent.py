from typing import List, Dict, Any, Optional, Tuple
import time

class PravusAgent:
    def __init__(self, retriever, llm, tools: Dict[str, Any]):
        self.retriever = retriever
        self.llm = llm
        self.tools = tools
        self.memory = []

    def monitor(self, user_input: str, context: Dict) -> Dict:
        # Extract facts, intent, missing info, etc.
        lower_msg = user_input.lower()
        intent = None
        if any(greet in lower_msg for greet in ['hello', 'hi ', 'hey', 'greetings']):
            intent = 'greet'
        elif any(help_query in lower_msg for help_query in ['what can you do', 'what can you help with', 'how can you help']):
            intent = 'help'
        else:
            intent = 'query'

        missing_info = []
        if not context.get('brand'):
            missing_info.append('brand')
        if not context.get('model'):
            missing_info.append('model')

        return {
            'intent': intent,
            'missing_info': missing_info,
            'user_input': user_input
        }

    def critic(self, monitor_state: Dict, context: Dict) -> Tuple[str, bool]:
        # Evaluate if info is missing or plan is valid
        if monitor_state['intent'] == 'query' and monitor_state['missing_info']:
         return f"Missing info: {', '.join(monitor_state['missing_info'])}", True
        if 'ambiguous' in monitor_state:  # e.g., detected by monitor
          return "Ambiguous query", True
         # Add more checks as needed
        return "All info present", False

    def plan(self, user_input: str, context: Dict) -> List[Dict]:
        """Simple planner: returns a list of tool actions to perform."""
        lower_msg = user_input.lower()
        steps = []

                # If waiting for clarification, proceed to answer
        if context.get('awaiting_clarification', False):
            steps.append({'tool': 'retrieve', 'args': {'query': user_input, 'context': context}})
            steps.append({'tool': 'generate', 'args': {'question': user_input, 'context': context}})
            context['awaiting_clarification'] = False  # Reset flag
        # Otherwise, ask for clarification first
        elif not any(greet in lower_msg for greet in ['hello', 'hi ', 'hey', 'greetings']) and \
             not any(help_query in lower_msg for help_query in ['what can you do', 'what can you help with', 'how can you help']):
            steps.append({'tool': 'clarify', 'args': {}})
            context['awaiting_clarification'] = True
        # Handle greetings/help as usual
        elif any(greet in lower_msg for greet in ['hello', 'hi ', 'hey', 'greetings']):
            steps.append({'tool': 'greet', 'args': {}})
        elif any(help_query in lower_msg for help_query in ['what can you do', 'what can you help with', 'how can you help']):
            steps.append({'tool': 'help', 'args': {}})
            context['awaiting_clarification'] = False

        
        return steps

    # def act(self, user_input: str, context: Optional[Dict] = None) -> Dict:
        
    #     # ...rest of your code...
       
    #     context = context or {}
    #     brand = context.get('brand')
    #     model = context.get('model')
    #     response_language = context.get('response_language', 'en')
    #     doc_processor = context.get('doc_processor')
    #     llm_service = context.get('llm_service')
    #     translator = context.get('translator')

    #     plan = self.plan(user_input, context)
    #     intermediate = {}
    #     response = None
    #     sources = []

    #     lower_msg = user_input.lower()
    #     response_text = None
    #     print(f"before Final response steps: {plan}")

    #     for step in plan:
    #         tool = step['tool']
    #         args = step['args']
    #         if tool == 'greet':
    #             response = self.tools['greet'](context)
    #         elif tool == 'help':
    #             response = self.tools['help'](context)
    #         elif tool == 'clarify':
    #              response = self.tools['clarify'](context)
    #             # As soon as we clarify, we stop further processing for this turn
    #              break
    #         elif tool == 'retrieve':
    #             docs, active_manuals,matching_manuals, brand, model = self.tools['retrieve'](args['query'], args['context'])
    #             intermediate['docs'] = docs
    #             intermediate['active_manuals'] = active_manuals
    #             intermediate['matching_manuals'] = matching_manuals
    #             intermediate['brand'] = brand
    #             intermediate['model'] = model
    #             sources = [getattr(doc, 'metadata', {}) for doc in docs]

    #             print(f"Generated response: {response}")
    #             # Handle no manuals or no docs found
    #             if not active_manuals:
    #                 return self.tools['no_manuals'](context)
    #             if (brand or model) and not matching_manuals:
    #                 return self.tools['no_matching_manuals'](context, active_manuals, brand, model)
    #             if not docs:
    #                 return self.tools['no_context'](context, active_manuals, brand, model)
    #         elif tool == 'generate':
    #             docs = intermediate.get('docs', [])
    #             print(f"Docs passed to generate: {docs}")
    #             response = self.tools['generate'](args['question'], docs, context)
    #             print(f"Generated response: {response}")
    #         elif tool == 'translate':
    #             response = self.tools['translate'](response, context)
    #         # Add more tools/actions as needed

    #     # Optionally translate at the end
    #     if context.get('response_language', 'en') != 'en' and 'translate' in self.tools:
    #         response = self.tools['translate'](response, context)

    #     if not response:
    #         response = "Sorry, I couldn't generate a response. Please try rephrasing your question."

    #         print(f"Final user_input: {user_input}")
    #         print(f"Final response: {response}")

    #     self.memory.append({'user': user_input, 'response': response, 'sources': sources})
    #     return {'response': response, 'sources': sources, 'timestamp': time.time(),'awaiting_clarification': context.get('awaiting_clarification', False)}

       

    def planner(self, monitor_state: Dict, critique: Tuple[str, bool], context: Dict) -> List[Dict]:
        steps = []
        if monitor_state['intent'] == 'greet':
            steps.append({'tool': 'greet', 'args': {}})
        elif monitor_state['intent'] == 'help':
            steps.append({'tool': 'help', 'args': {}})
        elif critique[1]:  # needs_revision
            steps.append({'tool': 'clarify', 'args': {}})
            context['awaiting_clarification'] = True
        else:
            steps.append({'tool': 'retrieve', 'args': {'query': monitor_state['user_input'], 'context': context}})
            steps.append({'tool': 'generate', 'args': {'question': monitor_state['user_input'], 'context': context}})
            context['awaiting_clarification'] = False
        return steps

    def act(self, user_input: str, context: Dict) -> Dict:
        # Add the last user input to memory before processing
        if 'conversation' not in context:
         context['conversation'] = self.memory.copy()
        else:
        # Optionally, keep only the last N turns for efficiency
         context['conversation'] = context['conversation'][-10:]

        monitor_state = self.monitor(user_input, context)
        critique = self.critic(monitor_state, context)
        steps = self.planner(monitor_state, critique, context)

        response = None
        sources = []
        intermediate = {}

        for step in steps:
            tool = step['tool']
            args = step['args']
            if tool == 'greet':
                response = self.tools['greet'](context)
            elif tool == 'help':
                response = self.tools['help'](context)
            elif tool == 'clarify':
                response = self.tools['clarify'](context)
                break
            elif tool == 'retrieve':
                docs, active_manuals, matching_manuals, brand, model = self.tools['retrieve'](args['query'], args['context'])
                intermediate['docs'] = docs
                sources = [getattr(doc, 'metadata', {}) for doc in docs]
            elif tool == 'generate':
                docs = intermediate.get('docs', [])
                response = self.tools['generate'](args['question'], docs, context)
            elif tool == 'translate':
                response = self.tools['translate'](response, context)

        if not response:
            response = "Sorry, I couldn't generate a response. Please try rephrasing your question."

        self.memory.append({'user': user_input, 'response': response, 'sources': sources})

        return {
            'response': response,
            'sources': sources,
            'timestamp': time.time(),
            'awaiting_clarification': context.get('awaiting_clarification', False),
            'monitor': monitor_state,
            'critique': critique[0],
            'conversation': self.memory[-10:]
        }

        # # 5. Search for relevant context
        # context_docs = doc_processor.similarity_search(
        #     query=user_input,
        #     brand=brand,
        #     model=model,
        #     k=4,
        #     include_deleted=False
        # )

        # # 6. No relevant context found
        # if not context_docs:
        #     if brand or model:
        #         return {
        #             'response': (
        #                 f"I couldn't find relevant information about that in the "
        #                 f"{brand or ''} {model or ''} manual. Could you rephrase your question?"
        #             ),
        #             'sources': [],
        #             'timestamp': time.time()
        #         }
        #     else:
        #         manuals_list = "\n".join([
        #             f"- {m.get('brand', 'Unknown')} {m.get('model', 'Unknown')}"
        #             for m in active_manuals
        #         ])
        #         return {
        #             'response': (
        #                 "I couldn't find relevant information about that. "
        #                 f"I have these manuals available:\n\n{manuals_list}\n\n"
        #                 "Please specify which manual you'd like to learn about."
        #             ),
        #             'sources': [],
        #             'timestamp': time.time()
        #         }

        # # 7. Organize context and generate LLM response
        # response_data = llm_service.generate_response(
        #     question=user_input,
        #     context_docs=context_docs,
        #     brand=brand,
        #     model=model,
        #     use_fallback=False
        # )

        # # 8. Translate response if needed
        # if response_language != 'en':
        #     try:
        #         response_data['response'] = translator.translate(
        #             response_data['response'],
        #             dest=response_language
        #         ).text
        #     except Exception as e:
        #         print(f"Translation error: {str(e)}")

        # response_data['timestamp'] = time.time()
        # return response_data